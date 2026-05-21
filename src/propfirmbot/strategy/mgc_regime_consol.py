"""MGC Regime-Gated Consolidation Breakout.

Two layers in one strategy:

  Layer 1 — REGIME (5m EMA ribbon)
    Aggregate the incoming 1m bars into rolling 5m bars and feed an EMA(9/21/50)
    tracker. Regime is the ribbon `stack`:
        bull  = ema9 > ema21 > ema50
        bear  = ema9 < ema21 < ema50
        mixed = anything else (no fire)

  Layer 2 — CONSOLIDATION BREAK (A and S tier)
    Use the ConsolidationTracker (range_pts=7) to detect MGC consolidation
    zones promoted to A (≥30 min) or S (≥60 min) tier. On the breakout bar:
        upward break + bull regime  → BUY
        downward break + bear regime → SELL
        anything else → no fire (regime/break mismatch)

  Stop = zone midpoint, TP = rr × R (default 1.5R).
  One entry per zone.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from ..indicators.ema import EMATracker
from ..indicators.session import in_mgc_session
from ..indicators.zones import ConsolidationTracker, Tier
from .base import Bar, OrderIntent, Side, Strategy


class _Bar5m:
    """Mutable 5m aggregator. Bar boundaries align to 5-minute clock buckets
    in UTC (e.g. 14:00, 14:05, 14:10 ...)."""

    __slots__ = ("bucket_start", "open", "high", "low", "close", "volume")

    def __init__(self) -> None:
        self.bucket_start: datetime | None = None
        self.open = self.high = self.low = self.close = 0.0
        self.volume = 0

    def bucket_for(self, ts: datetime) -> datetime:
        # Floor to 5min bucket
        epoch_min = int(ts.timestamp() // 60)
        floored = (epoch_min // 5) * 5 * 60
        return datetime.fromtimestamp(floored, tz=ts.tzinfo)

    def consume(self, bar: Bar) -> Bar | None:
        """Returns a *closed* 5m Bar when the bucket rolls; otherwise None."""
        b = self.bucket_for(bar.timestamp)
        out: Bar | None = None
        if self.bucket_start is None:
            self.bucket_start = b
            self.open = bar.open
            self.high = bar.high
            self.low = bar.low
            self.close = bar.close
            self.volume = bar.volume
        elif b == self.bucket_start:
            self.high = max(self.high, bar.high)
            self.low  = min(self.low,  bar.low)
            self.close = bar.close
            self.volume += bar.volume
        else:
            # Roll: emit the closed bucket, start a new one
            out = Bar(timestamp=self.bucket_start, open=self.open, high=self.high,
                       low=self.low, close=self.close, volume=self.volume)
            self.bucket_start = b
            self.open = bar.open
            self.high = bar.high
            self.low = bar.low
            self.close = bar.close
            self.volume = bar.volume
        return out


class MGCRegimeConsol(Strategy):
    name = "mgc_regime_consol"

    def __init__(self, *, account_id: int, contract_id: str, qty: int = 1,
                 rr: float = 1.5, min_tier: Tier = Tier.A,
                 range_pts: float = 7.0) -> None:
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.rr = rr
        self.min_tier = min_tier
        self.tracker = ConsolidationTracker(range_pts=range_pts)
        self._agg = _Bar5m()
        self._ema5m = EMATracker()

    def warmup_bars(self) -> int:
        return 0

    @property
    def regime(self) -> str:
        return self._ema5m.stack  # "bull" | "bear" | "mixed"

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        # 1) Update 5m EMA ribbon (regime)
        closed5m = self._agg.consume(bar)
        if closed5m is not None:
            self._ema5m.on_bar(closed5m)

        if not in_mgc_session(bar.timestamp):
            self.tracker.reset()
            return None

        # 2) Track 1m consolidation
        active_before = self.tracker.zone is not None
        prior = (self.tracker.zone.high, self.tracker.zone.low, self.tracker.zone.tier) if active_before else None
        self.tracker.on_bar(bar)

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
        upward = bar.close > mid
        regime = self.regime
        # Regime/break direction must agree
        if upward and regime != "bull":
            return None
        if not upward and regime != "bear":
            return None

        if upward:
            stop = mid
            entry = bar.close
            risk = entry - stop
            if risk <= 0:
                return None
            tp = entry + risk * self.rr
            side = Side.BUY
        else:
            stop = mid
            entry = bar.close
            risk = stop - entry
            if risk <= 0:
                return None
            tp = entry - risk * self.rr
            side = Side.SELL

        return OrderIntent(
            account_id=self.account_id, contract_id=self.contract_id,
            side=side, qty=self.qty, order_type="MARKET",
            stop_loss_price=stop, take_profit_price=tp,
            note=f"{tier_at_break.name}-tier consol break {('up' if upward else 'dn')} + 5m {regime} ribbon",
        )
