"""MGC Fibonacci Probability — wired entry policy.

Source: Strategy Scripts (Pine Editor)/MGC_Fibonacci_Probability.pine

Each NY session day (09:30–17:00 ET previous trading day) defines a range.
We anchor fibs at 50% / 61.8% / 88.6% of that range. On the first bar that
*touches* a fib level AND closes with a wick-rejection ≥ wick_min, fire one
trade against the touch direction (mean-revert towards mid).

  side  = BUY if touch came from above (bullish wick rejection at fib)
  stop  = swept extreme (bar's wick low for buys, wick high for sells)
  tp    = 1R from entry

Cooldown: one entry per fib level per session.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from .base import Bar, OrderIntent, Side, Strategy

ET = ZoneInfo("America/New_York")
SESS_START = time(9, 30)   # NY day session start (anchor)
SESS_END   = time(17, 0)   # NY day session end (anchor)


@dataclass
class _SessRange:
    session_date: date
    high: float = 0.0
    low: float  = 0.0
    closed: bool = False


@dataclass
class _State:
    prev_range: _SessRange | None = None     # yesterday's locked range
    today: _SessRange | None = None
    fired_levels: set[float] = field(default_factory=set)


class MGCFibonacci(Strategy):
    name = "mgc_fibonacci"

    def __init__(self, *, account_id: int, contract_id: str, qty: int = 1,
                 rr: float = 3.0, touch_pts: float = 1.0, wick_min: float = 0.55) -> None:
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.rr = rr
        self.touch_pts = touch_pts
        self.wick_min = wick_min
        self.s = _State()

    def warmup_bars(self) -> int:
        return 5

    def _fib_levels(self, hi: float, lo: float) -> list[tuple[str, float]]:
        rng = hi - lo
        return [
            ("50.0%",  lo + 0.500 * rng),
            ("61.8%",  lo + 0.618 * rng),
            ("88.6%",  lo + 0.886 * rng),
        ]

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        local = bar.timestamp.astimezone(ET)
        in_sess = SESS_START <= local.time() < SESS_END

        # Build today's range from session bars; lock at session end.
        if in_sess:
            if self.s.today is None or self.s.today.session_date != local.date():
                self.s.today = _SessRange(session_date=local.date(), high=bar.high, low=bar.low)
                self.s.fired_levels.clear()
            else:
                self.s.today.high = max(self.s.today.high, bar.high)
                self.s.today.low  = min(self.s.today.low,  bar.low)
        elif self.s.today is not None and not self.s.today.closed:
            # Day session just ended → promote to prev_range
            self.s.today.closed = True
            self.s.prev_range = self.s.today
            self.s.today = None

        if self.s.prev_range is None:
            return None

        # Trade off prior session's fibs during current session bars
        if not in_sess:
            return None
        levels = self._fib_levels(self.s.prev_range.high, self.s.prev_range.low)
        c_range = bar.high - bar.low
        if c_range <= 0:
            return None
        for label, lvl in levels:
            if lvl in self.s.fired_levels:
                continue
            touched = (bar.low - self.touch_pts) <= lvl <= (bar.high + self.touch_pts)
            if not touched:
                continue
            # Bullish wick-rejection at level (close > open, lower wick big)
            lower_wick = (min(bar.open, bar.close) - bar.low) / c_range
            upper_wick = (bar.high - max(bar.open, bar.close)) / c_range
            if bar.close > bar.open and lower_wick >= self.wick_min:
                stop = bar.low
                entry = bar.close
                risk = entry - stop
                if risk <= 0:
                    continue
                self.s.fired_levels.add(lvl)
                return OrderIntent(
                    account_id=self.account_id, contract_id=self.contract_id,
                    side=Side.BUY, qty=self.qty, order_type="MARKET",
                    stop_loss_price=stop,
                    take_profit_price=entry + risk * self.rr,
                    note=f"fib bull pin @ {label} ({lvl:.2f})",
                )
            if bar.close < bar.open and upper_wick >= self.wick_min:
                stop = bar.high
                entry = bar.close
                risk = stop - entry
                if risk <= 0:
                    continue
                self.s.fired_levels.add(lvl)
                return OrderIntent(
                    account_id=self.account_id, contract_id=self.contract_id,
                    side=Side.SELL, qty=self.qty, order_type="MARKET",
                    stop_loss_price=stop,
                    take_profit_price=entry - risk * self.rr,
                    note=f"fib bear pin @ {label} ({lvl:.2f})",
                )
        return None
