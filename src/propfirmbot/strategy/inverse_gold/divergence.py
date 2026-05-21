"""Inverse-Gold Divergence — a separate, cross-asset mean-reversion strategy.

Standalone from the MGC scalp strategies. Thesis: a currency future (6E/6B/6J)
and gold are both priced against the US dollar, so their returns are tightly
correlated. The strategy regresses currency returns on gold returns and tracks
the *spread* (the cumulative regression residual); when the spread's z-score
blows out, it fades the divergence and waits for reversion.

CROSS-ASSET FEED — unlike the MGC strategies this consumes two contracts:
    * feed gold (reference) bars via `on_reference_bar`
    * feed the traded currency bars via the standard `on_bar`
A pair is formed when both contracts have printed the same-timestamp bar; the
coordinator must feed the reference bar before the traded bar for that stamp.

COINTEGRATION GATE — `backtest_inverse_gold` + `sweep_inverse_gold` found the
returns correlate strongly (r≈0.4–0.6) but the spread is ADF-stationary only
~13% of the time: correlated, not cointegrated. So an ADF gate is ON by
default — a divergence is faded only when the rolling spread tests stationary.
With the gate on the strategy fires rarely, by design.

STATUS — research / disabled by default (`enabled=False`). The backtest shows
no robust out-of-sample edge yet; see
docs/strategies/backtests/INVERSE_GOLD_SWEEP.md and SPEC.md in this folder.
Enable only after the longer historic dataset confirms cross-regime
cointegration.

EXIT MECHANICS — exits are z-score driven (reversion / blow-out / time stop),
not a static bracket, so the strategy emits an explicit opposite-side MARKET
order to flatten. `stop_loss_price` on the entry is a wide *catastrophe*
backstop only. The strategy tracks its own position optimistically on emit.
"""

from __future__ import annotations

from collections import OrderedDict
from datetime import datetime

from ...indicators.cointegration import adf_stationary
from ...indicators.correlation import InverseTracker
from ..base import Bar, OrderIntent, Side, Strategy

_ADF_MIN_OBS = 40   # spread samples required before the ADF gate can pass


class InverseGoldDivergence(Strategy):
    """Cross-asset spread-reversion strategy: fade a currency's divergence
    from its gold-implied path. See module docstring for the feed contract.
    """

    name = "inverse_gold_divergence"

    def __init__(self, *, account_id: int, contract_id: str, gold_contract_id: str,
                 qty: int = 1, window: int = 96, entry_z: float = 2.0,
                 exit_z: float = 0.5, stop_z: float = 4.0, max_hold: int = 96,
                 require_stationary: bool = True, adf_level: str = "5%",
                 catastrophe_stop_frac: float = 0.01, enabled: bool = False) -> None:
        if not 0.0 <= exit_z < entry_z < stop_z:
            raise ValueError("require 0 <= exit_z < entry_z < stop_z")
        self.account_id = account_id
        self.contract_id = contract_id
        self.gold_contract_id = gold_contract_id
        self.qty = qty
        self.window = window
        self.entry_z = entry_z
        self.exit_z = exit_z
        self.stop_z = stop_z
        self.max_hold = max_hold
        self.require_stationary = require_stationary
        self.adf_level = adf_level
        self.catastrophe_stop_frac = catastrophe_stop_frac
        self.enabled = enabled

        self.tracker = InverseTracker(window=window)
        self._gold: OrderedDict[datetime, float] = OrderedDict()
        self._pos: dict | None = None
        self._bar_idx = 0   # count of paired bars seen

    def warmup_bars(self) -> int:
        # tracker must be primed and the spread window long enough for ADF.
        return self.window + _ADF_MIN_OBS

    # ---- reference (gold) feed -------------------------------------------
    def on_reference_bar(self, bar: Bar) -> None:
        """Feed a gold bar. Call this before the same-timestamp currency bar."""
        self._gold[bar.timestamp] = bar.close
        # keep a bounded buffer — only same-stamp lookups are ever needed.
        while len(self._gold) > self.window * 2:
            self._gold.popitem(last=False)

    # ---- traded (currency) feed ------------------------------------------
    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:  # noqa: ARG002
        gold_close = self._gold.get(bar.timestamp)
        if gold_close is None:
            return None  # no synchronized gold bar yet — wait for the pair

        self.tracker.on_pair(bar.close, gold_close)
        self._bar_idx += 1
        if not self.enabled:
            return None

        z = self.tracker.divergence_z
        if z is None:
            return None

        if self._pos is None:
            return self.maybe_emit(self._try_enter(bar, z), bar.timestamp)
        return self._try_exit(bar, z)

    # ---- entry / exit logic ----------------------------------------------
    def _spread_stationary(self) -> bool:
        spread = self.tracker.spread_window()
        if len(spread) < _ADF_MIN_OBS:
            return False
        return adf_stationary(spread, level=self.adf_level)

    def _try_enter(self, bar: Bar, z: float) -> OrderIntent | None:
        if abs(z) < self.entry_z:
            return None
        if self.require_stationary and not self._spread_stationary():
            return None
        # z > 0 → currency rich vs gold-implied → fade by SELLING.
        side = Side.SELL if z > 0 else Side.BUY
        frac = self.catastrophe_stop_frac
        catastrophe = bar.close * (1 - frac) if side is Side.BUY else bar.close * (1 + frac)
        self._pos = {"side": side, "entry_idx": self._bar_idx, "entry_price": bar.close}
        return OrderIntent(
            account_id=self.account_id, contract_id=self.contract_id,
            side=side, qty=self.qty, order_type="MARKET",
            stop_loss_price=catastrophe,
            note=f"inverse-gold divergence fade z={z:+.2f}",
        )

    def _try_exit(self, bar: Bar, z: float) -> OrderIntent | None:
        assert self._pos is not None
        held = self._bar_idx - self._pos["entry_idx"]
        reverted = abs(z) <= self.exit_z
        blew_out = abs(z) >= self.stop_z
        if not (reverted or blew_out or held >= self.max_hold):
            return None
        reason = "revert" if reverted else "blow-out" if blew_out else "time-stop"
        # flatten with an opposite-side MARKET order; coordinator nets it.
        close_side = Side.SELL if self._pos["side"] is Side.BUY else Side.BUY
        self._pos = None
        return OrderIntent(
            account_id=self.account_id, contract_id=self.contract_id,
            side=close_side, qty=self.qty, order_type="MARKET",
            note=f"inverse-gold exit ({reason}) z={z:+.2f}",
        )
