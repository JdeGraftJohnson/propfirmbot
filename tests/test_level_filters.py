"""LevelConfluenceFilter — bucket-based gate."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from propfirmbot.confluence.level_filters import (
    DEFAULT_LEVEL_REGISTRY, LevelFilter, classify, passes,
)
from propfirmbot.indicators.levels import LevelTracker
from propfirmbot.strategy.base import Bar, OrderIntent, Side

ET = ZoneInfo("America/New_York")


def _intent(entry: float, side: Side = Side.BUY) -> OrderIntent:
    return OrderIntent(
        account_id=111, contract_id="MGCM26", side=side, qty=1,
        order_type="MARKET", limit_price=entry,
        stop_loss_price=entry - 5, take_profit_price=entry + 15,
    )


def _seed_tracker(pdh: float, pdl: float, pwh: float, pwl: float) -> LevelTracker:
    """Build a tracker with two completed days/weeks at the requested H/L."""
    t = LevelTracker()
    # Prior week: anchor on Tuesday May 5 (W19)
    t.on_bar(Bar(timestamp=datetime(2026, 5, 5, 19, 0, tzinfo=ET),
                 open=pwl, high=pwh, low=pwl, close=pwh, volume=1))
    # Prior day: Wednesday May 13 (W20)
    t.on_bar(Bar(timestamp=datetime(2026, 5, 13, 19, 0, tzinfo=ET),
                 open=pdl, high=pdh, low=pdl, close=pdh, volume=1))
    # Today: Thursday May 14 (current)
    t.on_bar(Bar(timestamp=datetime(2026, 5, 14, 19, 0, tzinfo=ET),
                 open=pdh, high=pdh + 1, low=pdh - 1, close=pdh, volume=1))
    return t


# ---- classify() bucket logic ----
def test_classify_buckets():
    # Wide-enough spread so 5pt 'near' bands don't overlap
    snap = {"pdh": 100, "pdl": 80, "pwh": 130, "pwl": 50}
    assert classify(130.0, snap, near_pts=5) == "near_pwh"
    assert classify(50.0,  snap, near_pts=5) == "near_pwl"
    assert classify(100.0, snap, near_pts=5) == "near_pdh"
    assert classify(80.0,  snap, near_pts=5) == "near_pdl"
    assert classify(140.0, snap, near_pts=5) == "above_pwh"
    assert classify(40.0,  snap, near_pts=5) == "below_pwl"
    assert classify(110.0, snap, near_pts=5) == "above_pdh"
    assert classify(70.0,  snap, near_pts=5) == "below_pdl"
    assert classify(90.0,  snap, near_pts=5) == "mid_range"


def test_classify_no_levels_when_history_empty():
    assert classify(100.0, {"pdh": None, "pdl": None}) == "no_levels"


def test_classify_swing_buckets_take_precedence_after_pdh_pdl_pwh_pwl():
    # Make daily swing != weekly swing so the bucketing is unambiguous.
    snap = {
        "pdh": 100, "pdl": 80, "pwh": 130, "pwl": 50,
        "swing_high": 145, "swing_low": 35,
        "wk_swing_high": 200, "wk_swing_low": 0,
    }
    # Right at the daily-swing high → near_swing_high (checked before extensions)
    assert classify(145.0, snap, near_pts=5) == "near_swing_high"
    assert classify(35.0,  snap, near_pts=5) == "near_swing_low"
    # At the weekly-swing high (only weekly matches, not daily)
    assert classify(200.0, snap, near_pts=5) == "near_wk_swing_high"
    assert classify(0.0,   snap, near_pts=5) == "near_wk_swing_low"
    # Above pwh but not near any swing → above_pwh
    assert classify(160.0, snap, near_pts=5) == "above_pwh"


def test_swing_buckets_block_or_allow_per_registry():
    """liquidity_sweep allows near_swing_low; vcp does not."""
    from propfirmbot.confluence.level_filters import DEFAULT_LEVEL_REGISTRY
    # Verify defaults
    assert "near_swing_low" in DEFAULT_LEVEL_REGISTRY["mgc_liquidity_sweep"].allowed_buckets
    assert "near_wk_swing_low" not in DEFAULT_LEVEL_REGISTRY["mgc_vcp"].allowed_buckets


# ---- passes() — registry-based ----
def test_session_reversal_only_allows_mid_range():
    t = _seed_tracker(pdh=100, pdl=80, pwh=130, pwl=50)
    # Mid-range entry at 90 → allowed
    ok, _ = passes(_intent(90.0), "mgc_session_reversal", t)
    assert ok
    # Near PDH at 99 → blocked (not in allowed buckets)
    ok, reason = passes(_intent(99.0), "mgc_session_reversal", t)
    assert not ok
    assert "near_pdh" in reason


def test_liquidity_sweep_long_bias_blocks_below_pdl():
    t = _seed_tracker(pdh=100, pdl=80, pwh=130, pwl=50)
    # below_pdl (70) — should block (long-bias filter)
    ok, _ = passes(_intent(70.0, Side.BUY), "mgc_liquidity_sweep", t)
    assert not ok
    # above_pdh (110) — allowed
    ok, _ = passes(_intent(110.0, Side.BUY), "mgc_liquidity_sweep", t)
    assert ok


def test_consolidation_bypasses_filter():
    """Backtest found no positive bucket → filter is a no-op."""
    t = _seed_tracker(pdh=100, pdl=80, pwh=130, pwl=50)
    for entry in (60.0, 80.0, 95.0, 99.0, 110.0, 130.0):
        ok, reason = passes(_intent(entry), "mgc_consolidation", t)
        assert ok and "bypass" in reason


def test_unknown_strategy_passes_unconditionally():
    t = _seed_tracker(pdh=100, pdl=80, pwh=130, pwl=50)
    ok, reason = passes(_intent(95.0), "totally_unknown_strat", t)
    assert ok and "no-level-filter" in reason


def test_cold_start_when_tracker_empty():
    """Cold-start: tracker has no completed history → allow_cold_start kicks in."""
    fresh = LevelTracker()
    ok, reason = passes(_intent(95.0), "mgc_session_reversal", fresh)
    assert ok and "cold" in reason


# ---- EMA alignment integration ----
def test_ema_alignment_blocks_long_against_bear_stack():
    from propfirmbot.confluence.level_filters import LevelFilter
    from propfirmbot.indicators.ema import EMATracker
    from datetime import timedelta as _td
    t = _seed_tracker(pdh=100, pdl=80, pwh=130, pwl=50)
    # Build a bear stack: 80 bars of declining closes
    ema = EMATracker()
    for i in range(80):
        ts = datetime(2026, 5, 14, 9, 0, tzinfo=ET) + _td(minutes=i)
        ema.on_bar(Bar(timestamp=ts, open=200-i, high=200-i, low=200-i, close=200-i, volume=1))
    assert ema.stack == "bear"

    reg = {"mgc_vcp": LevelFilter(frozenset({"mid_range"}), ema_alignment="full_stack")}
    # BUY at 90 (mid_range) — bucket allowed BUT bear stack blocks longs
    ok, reason = passes(_intent(90.0, Side.BUY), "mgc_vcp", t, registry=reg, ema=ema)
    assert not ok
    assert "bear" in reason
    # SELL at 90 (mid_range) — bucket allowed AND bear stack supports shorts
    ok, reason = passes(_intent(90.0, Side.SELL), "mgc_vcp", t, registry=reg, ema=ema)
    assert ok
    assert "bear-stack" in reason


def test_ema_alignment_warmup_passes_when_allow_ema_warmup_true():
    from propfirmbot.confluence.level_filters import LevelFilter
    from propfirmbot.indicators.ema import EMATracker
    t = _seed_tracker(pdh=100, pdl=80, pwh=130, pwl=50)
    ema = EMATracker()  # no bars seen
    reg = {"mgc_vcp": LevelFilter(frozenset({"mid_range"}), ema_alignment="full_stack",
                                allow_ema_warmup=True)}
    ok, reason = passes(_intent(90.0, Side.BUY), "mgc_vcp", t, registry=reg, ema=ema)
    assert ok and "warmup" in reason
