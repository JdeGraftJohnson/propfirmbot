"""MGC Regime-Formation Pullback.

Entry rule:
  1. 5m EMA(9/21/50) ribbon establishes a regime.
     - Stack transitions to BULL  → anchor = close of the 5m bar where transition completed.
     - Stack transitions to BEAR  → same.
  2. Wait for price to pull back (revisit) the anchor price while the regime
     still holds.
  3. Enter in the regime direction at the pullback:
       - bull regime + 1m low ≤ anchor + touch → BUY at anchor
       - bear regime + 1m high ≥ anchor − touch → SELL at anchor
  4. Stop = `risk_pts` away from anchor; TP = rr × R.
  5. One entry per regime episode (until the next stack transition resets state).

Idea: the price where the trend was *born* tends to act as a re-test level —
entering on the first re-test gives the trend room to continue with a tight,
well-defined stop.
"""

from __future__ import annotations

from datetime import datetime

from ..indicators.ema import EMATracker
from ..indicators.session import in_mgc_session
from .base import Bar, OrderIntent, Side, Strategy


class _Bar5m:
    """Minute → 5-minute bar aggregator on UTC clock buckets."""

    __slots__ = ("bucket_start", "open", "high", "low", "close", "volume")

    def __init__(self) -> None:
        self.bucket_start: datetime | None = None
        self.open = self.high = self.low = self.close = 0.0
        self.volume = 0

    def bucket_for(self, ts: datetime) -> datetime:
        epoch_min = int(ts.timestamp() // 60)
        floored = (epoch_min // 5) * 5 * 60
        return datetime.fromtimestamp(floored, tz=ts.tzinfo)

    def consume(self, bar: Bar) -> Bar | None:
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
            out = Bar(timestamp=self.bucket_start, open=self.open, high=self.high,
                       low=self.low, close=self.close, volume=self.volume)
            self.bucket_start = b
            self.open = bar.open
            self.high = bar.high
            self.low = bar.low
            self.close = bar.close
            self.volume = bar.volume
        return out


class MGCRegimePullback(Strategy):
    name = "mgc_regime_pullback"

    def __init__(self, *, account_id: int, contract_id: str, qty: int = 1,
                 rr: float = 1.5, risk_pts: float = 5.0, touch_pts: float = 1.0,
                 mgc_session_only: bool = True,
                 regime_timeframe: str = "5m") -> None:
        if regime_timeframe not in ("1m", "5m"):
            raise ValueError(f"regime_timeframe must be '1m' or '5m', got {regime_timeframe!r}")
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.rr = rr
        self.risk_pts = risk_pts
        self.touch_pts = touch_pts
        self.mgc_session_only = mgc_session_only
        self.regime_timeframe = regime_timeframe
        self._agg = _Bar5m() if regime_timeframe == "5m" else None
        self._ema5m = EMATracker()
        self._regime: str = "mixed"
        self._anchor: float | None = None
        self._fired_for_anchor: bool = False

    def warmup_bars(self) -> int:
        return 0

    def _maybe_transition(self, anchor_price: float) -> None:
        new_regime = self._ema5m.stack
        if new_regime != self._regime:
            self._regime = new_regime
            if new_regime in ("bull", "bear"):
                self._anchor = anchor_price
                self._fired_for_anchor = False
            else:
                self._anchor = None
                self._fired_for_anchor = False

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        # 1) Update ribbon (5m aggregated or 1m direct) and detect regime transitions
        if self.regime_timeframe == "5m":
            closed = self._agg.consume(bar)
            if closed is not None:
                self._ema5m.on_bar(closed)
                self._maybe_transition(closed.close)
        else:  # 1m direct
            self._ema5m.on_bar(bar)
            self._maybe_transition(bar.close)

        if self.mgc_session_only and not in_mgc_session(bar.timestamp):
            return None
        if self._anchor is None or self._fired_for_anchor:
            return None
        if self._regime not in ("bull", "bear"):
            return None

        # 2) Pullback test on the 1m bar
        if self._regime == "bull" and bar.low <= self._anchor + self.touch_pts:
            entry = max(bar.low, self._anchor)   # fill at the anchor (or worse)
            entry = min(entry, bar.close)
            stop = self._anchor - self.risk_pts
            risk = entry - stop
            if risk <= 0:
                return None
            tp = entry + risk * self.rr
            self._fired_for_anchor = True
            return OrderIntent(
                account_id=self.account_id, contract_id=self.contract_id,
                side=Side.BUY, qty=self.qty, order_type="MARKET",
                stop_loss_price=stop, take_profit_price=tp,
                note=f"5m bull-regime pullback to anchor {self._anchor:.2f}",
            )

        if self._regime == "bear" and bar.high >= self._anchor - self.touch_pts:
            entry = min(bar.high, self._anchor)
            entry = max(entry, bar.close)
            stop = self._anchor + self.risk_pts
            risk = stop - entry
            if risk <= 0:
                return None
            tp = entry - risk * self.rr
            self._fired_for_anchor = True
            return OrderIntent(
                account_id=self.account_id, contract_id=self.contract_id,
                side=Side.SELL, qty=self.qty, order_type="MARKET",
                stop_loss_price=stop, take_profit_price=tp,
                note=f"5m bear-regime pullback to anchor {self._anchor:.2f}",
            )

        return None
