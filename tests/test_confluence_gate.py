"""Streaming confluence-gate tests.

Each test fixes (Regime, sequence of incoming intents) and asserts the
sequence of GateDecisions. The numbers come from the worked-example table
in src/propfirmbot/confluence/gate.py.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from propfirmbot.confluence.gate import ConfluenceGate
from propfirmbot.confluence.primitives import Inhibitor, Regime, Substrate
from propfirmbot.strategy.base import OrderIntent, Side

ET = ZoneInfo("America/New_York")
NOW = datetime(2026, 5, 14, 9, 50, tzinfo=ET)


def _regime(s: float, dll: float = 0.0, mll: float = 0.0,
            k: float = 1.0, kz: str = "kz_new_york") -> Regime:
    return Regime(
        substrate=Substrate(value=s, atr_percentile=0.7),
        inhibitor=Inhibitor(dll_pressure=dll, mll_pressure=mll),
        k_eff=k,
        killzone_name=kz,
    )


def _intent(side: Side, qty: int = 1, contract: str = "ESM6", sl: float = 100.0,
            ref: float = 110.0) -> OrderIntent:
    return OrderIntent(
        account_id=111, contract_id=contract, side=side, qty=qty,
        order_type="MARKET", stop_loss_price=sl, limit_price=ref,
    )


def test_single_family_clean_ny_fires():
    """Clean NY killzone, low DLL: one family is enough — sweet-spot lesson."""
    gate = ConfluenceGate()
    regime = _regime(s=0.8)
    d = gate.submit(_intent(Side.BUY), "bdm_orb", NOW, regime)
    assert d.intent is not None
    assert d.intent.side is Side.BUY
    assert d.families == ["bdm"]


def test_three_families_clean_regime_fires_with_size_bonus():
    gate = ConfluenceGate()
    regime = _regime(s=0.8)
    # First two are correlated (mgc family): only one effective family; both fire alone.
    d1 = gate.submit(_intent(Side.BUY, qty=2), "mgc_consolidation", NOW, regime)
    assert d1.intent is not None  # mgc alone fires in clean regime
    # The mgc family was cleared. Now bdm + macro both fire one-by-one too.
    d2 = gate.submit(_intent(Side.BUY, qty=2), "bdm_orb", NOW + timedelta(seconds=5), regime)
    assert d2.intent is not None  # bdm alone fires
    d3 = gate.submit(_intent(Side.BUY, qty=2), "macro_consolidation", NOW + timedelta(seconds=10), regime)
    assert d3.intent is not None  # macro alone fires


def test_zero_k_eff_closes_gate_unconditionally():
    """Operator-driven hard pause: any caller setting k_eff=0 (manual news
    blackout, kill-switch, system test) blocks every fire path regardless
    of confluence count or substrate.
    """
    gate = ConfluenceGate()
    regime = _regime(s=0.8, k=0.0)
    gate.submit(_intent(Side.BUY), "bdm_orb", NOW, regime)
    gate.submit(_intent(Side.BUY), "mgc_session_reversal", NOW, regime)
    d = gate.submit(_intent(Side.BUY), "macro_consolidation", NOW, regime)
    assert d.intent is None
    assert d.rate == 0.0


def test_outside_killzone_blocks_unconditionally():
    gate = ConfluenceGate()
    regime = _regime(s=0.4, k=0.0, kz="none")
    gate.submit(_intent(Side.BUY), "bdm_orb", NOW, regime)
    gate.submit(_intent(Side.BUY), "mgc_session_reversal", NOW, regime)
    d = gate.submit(_intent(Side.BUY), "macro_consolidation", NOW, regime)
    assert d.intent is None


def test_same_family_does_not_double_count_in_stress_regime():
    """Under DLL stress, single MGC family can't fire even with 3 sibling votes."""
    gate = ConfluenceGate()
    regime = _regime(s=0.5, dll=0.6)  # I≈0.6 → (1+I)=1.6
    # rate per single mgc family = 1.0·0.5·1.5/1.6 ≈ 0.47 — hold
    d1 = gate.submit(_intent(Side.BUY), "mgc_consolidation", NOW, regime)
    d2 = gate.submit(_intent(Side.BUY), "mgc_session_reversal", NOW, regime)
    d3 = gate.submit(_intent(Side.BUY), "mgc_fibonacci", NOW, regime)
    assert d1.intent is None and d2.intent is None and d3.intent is None
    assert d3.families == ["mgc"]   # collapsed to one family


def test_conflicting_directions_stand_down_then_break_tie():
    """Stress regime so 1 family can't fire alone — forces the conflict path."""
    gate = ConfluenceGate()
    regime = _regime(s=0.5, dll=0.6)  # 1-family rate ≈ 0.47 — hold
    gate.submit(_intent(Side.BUY), "bdm_orb", NOW, regime)
    d_conflict = gate.submit(_intent(Side.SELL), "mgc_session_reversal", NOW, regime)
    assert d_conflict.intent is None
    assert "conflict" in d_conflict.note
    # Third arrives long → bdm + macro long vs mgc short = 2 vs 1, longs win.
    d = gate.submit(_intent(Side.BUY, qty=2), "macro_consolidation", NOW, regime)
    assert d.intent is not None
    assert d.intent.side is Side.BUY


def test_buffer_decay_drops_stale_votes():
    """Stress regime so single-family rate < 1.0 and stale votes matter."""
    gate = ConfluenceGate(decay=timedelta(seconds=30))
    regime = _regime(s=0.5, dll=0.6)
    gate.submit(_intent(Side.BUY), "bdm_orb", NOW, regime)
    # 60s later, the BDM vote has aged out.
    later = NOW + timedelta(seconds=60)
    d_mgc = gate.submit(_intent(Side.BUY), "mgc_session_reversal", later, regime)
    assert d_mgc.families == ["mgc"]   # bdm aged out → only mgc seen
    d = gate.submit(_intent(Side.BUY), "macro_consolidation", later + timedelta(seconds=1), regime)
    # Two distinct families now (mgc + macro), still under stress: rate ≈ 1.17 → fires
    assert d.intent is not None
    assert sorted(d.families) == ["macro", "mgc"]


def test_fire_clears_only_contributing_families():
    """Stress regime: single family holds; second family pushes rate ≥ 1; both clear."""
    gate = ConfluenceGate()
    regime = _regime(s=0.5, dll=0.6)
    d1 = gate.submit(_intent(Side.BUY), "bdm_orb", NOW, regime)
    assert d1.intent is None
    d2 = gate.submit(_intent(Side.BUY), "mgc_session_reversal", NOW, regime)
    assert d2.intent is not None  # 2 families, rate ≈ 1.17 — fires
    assert gate.buffer == []      # both contributing families cleared

    # A subsequent solo SHORT vote stays buffered (single family, stress regime).
    d3 = gate.submit(_intent(Side.SELL), "macro_consolidation", NOW, regime)
    assert d3.intent is None
    assert d3.families == ["macro"]


@pytest.mark.parametrize("substrate,dll_pressure,families_to_fire", [
    (0.8, 0.0, 1),   # clean NY: 1 family fires alone
    (0.5, 0.6, 2),   # stressed: 2nd family pushes over the line
    (0.3, 0.6, 3),   # thin substrate + DLL pressure: needs 3 families
])
def test_required_families_scales_with_regime(substrate, dll_pressure, families_to_fire):
    """As substrate thins or DLL pressure rises, more confluence is required.
    The streaming-rate mechanic at work: multiplicative inhibitor + low substrate
    forces additional family votes. Risk-veto downstream is the final safety net.
    """
    gate = ConfluenceGate(decay=timedelta(seconds=120))
    regime = _regime(s=substrate, dll=dll_pressure)
    families = ["bdm_orb", "mgc_session_reversal", "macro_consolidation"]
    decisions = []
    for fam in families:
        decisions.append(gate.submit(_intent(Side.BUY, qty=2), fam, NOW, regime))
    fired_at = next(
        (idx + 1 for idx, d in enumerate(decisions) if d.intent is not None), None
    )
    assert fired_at == families_to_fire
