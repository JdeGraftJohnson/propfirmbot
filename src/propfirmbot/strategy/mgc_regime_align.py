"""MGC Regime-Alignment Reversal Entry.

Two timeframes, two ribbons:
  - 5m EMA(9/21/50)  → "true" regime / context (slow trend)
  - 1m EMA(9/21/50)  → fast pulse

Entry trigger:
  When the 1m ribbon FLIPS into the same direction as the current 5m ribbon
  (i.e. the counter-trend pullback ends and 1m re-aligns with the higher-tf
  trend), enter in that shared direction.

  - 5m bull AND 1m transitions to bull       → BUY
  - 5m bear AND 1m transitions to bear       → SELL
  - 5m mixed                                 → no fire

  Entry = close of the 1m bar that completed the alignment.
  Stop  = `risk_pts` away from entry.
  TP    = rr × R.

  One entry per alignment event (until 1m falls out of alignment again).
"""

from __future__ import annotations

from datetime import datetime

from ..indicators.ema import EMATracker
from ..indicators.session import in_mgc_session
from .base import Bar, OrderIntent, Side, Strategy


class _Bar5m:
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
            self.open = bar.open; self.high = bar.high
            self.low = bar.low;   self.close = bar.close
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
            self.open = bar.open; self.high = bar.high
            self.low = bar.low;   self.close = bar.close
            self.volume = bar.volume
        return out


class MGCRegimeAlign(Strategy):
    name = "mgc_regime_align"

    def __init__(self, *, account_id: int, contract_id: str, qty: int = 1,
                 rr: float = 2.0, risk_pts: float = 5.0,
                 mgc_session_only: bool = True) -> None:
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.rr = rr
        self.risk_pts = risk_pts
        self.mgc_session_only = mgc_session_only
        self._agg = _Bar5m()
        self._ema5m = EMATracker()
        self._ema1m = EMATracker()
        self._regime5m: str = "mixed"
        self._regime1m: str = "mixed"
        self._aligned_for_event: bool = False  # latches once we fire; resets on misalignment

    def warmup_bars(self) -> int:
        return 0

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        # Update 5m ribbon (rolls only at 5-min bucket close)
        closed5m = self._agg.consume(bar)
        if closed5m is not None:
            self._ema5m.on_bar(closed5m)
            self._regime5m = self._ema5m.stack

        # Update 1m ribbon (every bar) and detect transition
        prev1m = self._regime1m
        self._ema1m.on_bar(bar)
        self._regime1m = self._ema1m.stack
        flipped_to = self._regime1m if self._regime1m != prev1m else None

        if self.mgc_session_only and not in_mgc_session(bar.timestamp):
            return None

        # Reset latch once 1m falls out of alignment
        if self._regime5m == "mixed" or self._regime1m != self._regime5m:
            self._aligned_for_event = False

        if flipped_to is None:
            return None
        if flipped_to not in ("bull", "bear"):
            return None
        if flipped_to != self._regime5m:
            return None
        if self._aligned_for_event:
            return None

        # Fire — 1m just aligned with the 5m regime
        entry = bar.close
        if flipped_to == "bull":
            stop = entry - self.risk_pts
            tp = entry + self.risk_pts * self.rr
            side = Side.BUY
        else:
            stop = entry + self.risk_pts
            tp = entry - self.risk_pts * self.rr
            side = Side.SELL
        self._aligned_for_event = True
        return OrderIntent(
            account_id=self.account_id, contract_id=self.contract_id,
            side=side, qty=self.qty, order_type="MARKET",
            stop_loss_price=stop, take_profit_price=tp,
            note=f"1m flip → align 5m {self._regime5m} ribbon @ {entry:.2f}",
        )
