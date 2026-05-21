"""MGC Fib 88% → Golden Zone reversal — NYT regime-gated.

Pattern (ICT premium-to-discount continuation):
  1. Lock prior NY-session range (09:30-17:00 ET).
  2. At NY close, determine the day's regime:
       bearish if close < midpoint of NY range, else bullish.
  3. Only fire when regime is BEARISH.
  4. Across the next NYT, Tokyo, and London sessions (until next NY close),
     anchor fibs on that locked NY range.
  5. In any of those sessions: when price tags the 88.6% level (premium sweep),
     arm. Then fire SELL on the first bar that closes back inside the
     50.0%–61.8% golden zone with a bearish body.
  6. Stop above the swept extreme; TP = rr × R.

One fire per session window, three windows per regime cycle.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time
from zoneinfo import ZoneInfo

from .base import Bar, OrderIntent, Side, Strategy

ET = ZoneInfo("America/New_York")

# Session windows (ET local times)
NY_START     = time(9, 30)
NY_END       = time(17, 0)
# Tokyo: evening + overnight (use 19:00 → 04:00 ET, crosses midnight)
TOKYO_START  = time(19, 0)
TOKYO_END    = time(4, 0)
# London: pre-NY morning
LONDON_START = time(3, 0)
LONDON_END   = time(9, 30)


def _in_window(t: time, start: time, end: time) -> bool:
    if start <= end:
        return start <= t < end
    # crosses midnight
    return t >= start or t < end


@dataclass
class _SessRange:
    session_date: date
    high: float = 0.0
    low: float = 0.0
    open_: float = 0.0
    close_: float = 0.0
    closed: bool = False


@dataclass
class _State:
    prev_ny: _SessRange | None = None        # locked NY range used as fib anchor
    today_ny: _SessRange | None = None
    regime: str | None = None                # "bear" | "bull" | None
    armed_in: dict[str, bool] = field(default_factory=dict)
    armed_extreme: dict[str, float] = field(default_factory=dict)
    fired_in: dict[str, date] = field(default_factory=dict)


class MGCFibGoldenZone(Strategy):
    name = "mgc_fib_golden_zone"

    def __init__(self, *, account_id: int, contract_id: str, qty: int = 1,
                 rr: float = 3.0, touch_pts: float = 1.0,
                 bias: str = "bear") -> None:
        """bias: 'bear' → fire SELL on premium 88% sweep + close into 50-61.8% GZ.
                 'bull' → fire BUY  on discount 11.4% sweep + close into 38.2-50% GZ.
        Regime gate stays the same: only fire when NYT close-vs-midpoint matches bias.
        """
        if bias not in ("bear", "bull"):
            raise ValueError(f"bias must be 'bear' or 'bull', got {bias!r}")
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.rr = rr
        self.touch_pts = touch_pts
        self.bias = bias
        self.s = _State()

    @property
    def name(self) -> str:  # type: ignore[override]
        return f"mgc_fib_golden_zone_{self.bias}"

    def warmup_bars(self) -> int:
        return 5

    def _which_window(self, t: time) -> str | None:
        if _in_window(t, NY_START,     NY_END):     return "ny"
        if _in_window(t, LONDON_START, LONDON_END): return "london"
        if _in_window(t, TOKYO_START,  TOKYO_END):  return "tokyo"
        return None

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        local = bar.timestamp.astimezone(ET)
        in_ny = _in_window(local.time(), NY_START, NY_END)

        # Roll today's NY range; lock + set regime at NY close
        if in_ny:
            if self.s.today_ny is None or self.s.today_ny.session_date != local.date():
                self.s.today_ny = _SessRange(session_date=local.date(),
                                              high=bar.high, low=bar.low,
                                              open_=bar.open, close_=bar.close)
            else:
                self.s.today_ny.high  = max(self.s.today_ny.high, bar.high)
                self.s.today_ny.low   = min(self.s.today_ny.low,  bar.low)
                self.s.today_ny.close_ = bar.close
        elif self.s.today_ny is not None and not self.s.today_ny.closed:
            self.s.today_ny.closed = True
            mid = (self.s.today_ny.high + self.s.today_ny.low) / 2.0
            self.s.regime = "bear" if self.s.today_ny.close_ < mid else "bull"
            self.s.prev_ny = self.s.today_ny
            self.s.today_ny = None
            # Reset arm state for the new regime cycle
            self.s.armed_in.clear()
            self.s.armed_extreme.clear()
            self.s.fired_in.clear()

        if self.s.prev_ny is None or self.s.regime != self.bias:
            return None

        win = self._which_window(local.time())
        if win is None:
            return None
        # one fire per (window, day-cycle)
        if self.s.fired_in.get(win) == self.s.prev_ny.session_date:
            return None

        hi, lo = self.s.prev_ny.high, self.s.prev_ny.low
        rng = hi - lo
        if rng <= 0:
            return None

        if self.bias == "bear":
            arm_lvl = lo + 0.886 * rng         # premium sweep
            gz_lo, gz_hi = lo + 0.500 * rng, lo + 0.618 * rng
        else:  # bull
            arm_lvl = lo + 0.114 * rng         # discount sweep (mirror of 0.886)
            gz_lo, gz_hi = lo + 0.382 * rng, lo + 0.500 * rng

        # Arm on extreme tag
        if not self.s.armed_in.get(win, False):
            if self.bias == "bear" and bar.high >= (arm_lvl - self.touch_pts):
                self.s.armed_in[win] = True
                self.s.armed_extreme[win] = bar.high
            elif self.bias == "bull" and bar.low <= (arm_lvl + self.touch_pts):
                self.s.armed_in[win] = True
                self.s.armed_extreme[win] = bar.low
            return None

        # Fire on continuation close into golden zone
        in_gz = gz_lo <= bar.close <= gz_hi
        if not in_gz:
            return None

        if self.bias == "bear" and bar.close < bar.open:
            stop = max(self.s.armed_extreme.get(win, arm_lvl), bar.high)
            entry = bar.close
            risk = stop - entry
            if risk <= 0:
                return None
            tp = entry - risk * self.rr
            self.s.fired_in[win] = self.s.prev_ny.session_date
            return OrderIntent(
                account_id=self.account_id, contract_id=self.contract_id,
                side=Side.SELL, qty=self.qty, order_type="MARKET",
                stop_loss_price=stop, take_profit_price=tp,
                note=f"fib 88→GZ short [{win}] entry {entry:.2f} in [{gz_lo:.2f},{gz_hi:.2f}]",
            )
        if self.bias == "bull" and bar.close > bar.open:
            stop = min(self.s.armed_extreme.get(win, arm_lvl), bar.low)
            entry = bar.close
            risk = entry - stop
            if risk <= 0:
                return None
            tp = entry + risk * self.rr
            self.s.fired_in[win] = self.s.prev_ny.session_date
            return OrderIntent(
                account_id=self.account_id, contract_id=self.contract_id,
                side=Side.BUY, qty=self.qty, order_type="MARKET",
                stop_loss_price=stop, take_profit_price=tp,
                note=f"fib 11.4→GZ long [{win}] entry {entry:.2f} in [{gz_lo:.2f},{gz_hi:.2f}]",
            )
        return None
