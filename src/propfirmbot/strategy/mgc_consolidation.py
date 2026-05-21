"""MGC Consolidation Detector — wired entry policy.

Source: Strategy Scripts (Pine Editor)/MGC_Consolidation_Detector.pine

Entry: on S-tier zone *breakout*, enter in the breakout direction.
  side  = BUY if break-bar close > zone_mid, else SELL
  stop  = zone midpoint  (puts stop in dead-zone of the consolidation)
  tp    = 1R from entry  (= same distance as the stop in the trade direction)

Cooldown: one entry per zone (state resets when the tracker forms a new zone).
"""

from __future__ import annotations

from ..indicators.session import in_mgc_session
from ..indicators.zones import ConsolidationTracker, Tier
from .base import Bar, OrderIntent, Side, Strategy


class MGCConsolidation(Strategy):
    name = "mgc_consolidation"

    def __init__(self, *, account_id: int, contract_id: str, qty: int = 1, rr: float = 3.0,
                 min_tier: Tier = Tier.A) -> None:
        """min_tier — minimum tier-at-break required to emit. Tier.A (default)
        catches A and S tier breakouts; Tier.S restricts to S only (legacy).
        Lowering to A produces ~2× more signals and ~2× more cross-asset
        cache entries for downstream ContextFilters.
        """
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.rr = rr
        self.min_tier = min_tier
        # 7pt tracker is the only one with a real edge per backtest; use it solo.
        self.tracker = ConsolidationTracker(range_pts=7.0)
        self._last_zone_started_at = None

    def warmup_bars(self) -> int:
        return 0

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        if not in_mgc_session(bar.timestamp):
            self.tracker.reset()
            return None

        active_before = self.tracker.zone is not None
        prior = (self.tracker.zone.high, self.tracker.zone.low, self.tracker.zone.tier) if active_before else None
        self.tracker.on_bar(bar)

        # A breakout = was active, now either gone or replaced by a new zone
        broke_out = active_before and (
            self.tracker.zone is None
            or self.tracker.zone.started_at == bar.timestamp
        )
        if not broke_out:
            return None
        hi, lo, tier_at_break = prior
        if tier_at_break < self.min_tier:
            return None

        mid = (hi + lo) / 2.0
        if bar.close > mid:
            stop = mid
            entry = bar.close
            tp = entry + (entry - stop) * self.rr
            side = Side.BUY
        else:
            stop = mid
            entry = bar.close
            tp = entry - (stop - entry) * self.rr
            side = Side.SELL
        if abs(entry - stop) <= 0:
            return None
        return OrderIntent(
            account_id=self.account_id, contract_id=self.contract_id,
            side=side, qty=self.qty, order_type="MARKET",
            stop_loss_price=stop, take_profit_price=tp,
            note=f"{tier_at_break.name}-tier consol breakout",
        )
