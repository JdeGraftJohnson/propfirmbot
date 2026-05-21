"""MGC Volume Consolidation Probability — wired entry policy.

Source: Strategy Scripts (Pine Editor)/MGC_Volume_Consolidation_Probability.pine

Inside an active consolidation zone, sum bull-bar volume vs bear-bar volume.
On zone breakout, if the dominant volume side matches the breakout direction,
enter in that direction. Logic: heavy bull volume during chop predicts
upward escape, heavy bear volume predicts breakdown.

  stop = opposite side of the broken zone
  tp   = 1R from entry

Cooldown: one entry per zone (the tracker resets on breakout).
"""

from __future__ import annotations

from ..indicators.zones import ConsolidationTracker, Tier
from .base import Bar, OrderIntent, Side, Strategy


class MGCVCP(Strategy):
    name = "mgc_vcp"

    def __init__(self, *, account_id: int, contract_id: str, qty: int = 1,
                 rr: float = 3.0, range_pts: float = 10.0, min_bars: int = 15) -> None:
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.rr = rr
        self.min_bars = min_bars
        self.tracker = ConsolidationTracker(range_pts=range_pts)
        self._bull_vol = 0
        self._bear_vol = 0

    def warmup_bars(self) -> int:
        return 0

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        active_before = self.tracker.zone is not None
        prior = (self.tracker.zone.high, self.tracker.zone.low,
                 self.tracker.zone.tier, self.tracker.zone.bars) if active_before else None
        # Tally volume INSIDE the zone before the on_bar potentially resets it
        if active_before:
            if bar.close >= bar.open:
                self._bull_vol += bar.volume
            else:
                self._bear_vol += bar.volume

        self.tracker.on_bar(bar)
        broke = active_before and (
            self.tracker.zone is None or self.tracker.zone.started_at == bar.timestamp
        )
        if not broke or prior is None:
            self._bull_vol = self._bear_vol = 0  # reset for next zone
            return None
        hi, lo, tier_at_break, bars_held = prior
        bull_dom = self._bull_vol >= self._bear_vol
        # Reset volume tally for next zone
        self._bull_vol = self._bear_vol = 0
        # Filter: zone must have held at least min_bars and broke in the
        # direction matching dominant volume
        if bars_held < self.min_bars:
            return None
        broke_up = bar.close > (hi + lo) / 2
        if broke_up and not bull_dom:
            return None
        if (not broke_up) and bull_dom:
            return None

        entry = bar.close
        if broke_up:
            stop = lo
            risk = entry - stop
            if risk <= 0:
                return None
            return OrderIntent(
                account_id=self.account_id, contract_id=self.contract_id,
                side=Side.BUY, qty=self.qty, order_type="MARKET",
                stop_loss_price=stop, take_profit_price=entry + risk * self.rr,
                note=f"VCP bull-vol breakout (held {bars_held}b, {tier_at_break.name})",
            )
        stop = hi
        risk = stop - entry
        if risk <= 0:
            return None
        return OrderIntent(
            account_id=self.account_id, contract_id=self.contract_id,
            side=Side.SELL, qty=self.qty, order_type="MARKET",
            stop_loss_price=stop, take_profit_price=entry - risk * self.rr,
            note=f"VCP bear-vol breakdown (held {bars_held}b, {tier_at_break.name})",
        )
