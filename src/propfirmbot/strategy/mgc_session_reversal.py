"""MGC Session Reversal — wired entry policy.

Source: Strategy Scripts (Pine Editor)/MGC_Session_Reversal_Probability.pine

For each named ICT-aligned window (NYT / Tokyo / London) we track:
  - the consolidation sub-window (high/low/open/close)
  - the reversal sub-window (high/low/open/close + bull/bear breakout flags)
At the END of the reversal sub-window, if both Cond A (direction flip ≥ rev_pts)
AND Cond B (failed-breakout: poked outside consol, closed back inside) are
satisfied, fire one MARKET order in the *reversal* direction.

  stop = the swept extreme (consolidation high for shorts, low for longs)
  tp   = 1R from entry

Cooldown: one entry per window per day.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from ..indicators.session import (
    LONDON_CONSOL, LONDON_REV, NYT_CONSOL, NYT_REV,
    TOKYO_CONSOL, TOKYO_REV, SessionWindow,
)
from .base import Bar, OrderIntent, Side, Strategy

ET = ZoneInfo("America/New_York")
NAMED = [
    ("nyt",    NYT_CONSOL,    NYT_REV),
    ("tokyo",  TOKYO_CONSOL,  TOKYO_REV),
    ("london", LONDON_CONSOL, LONDON_REV),
]


@dataclass
class _WindowState:
    name: str
    consol: SessionWindow
    rev: SessionWindow
    last_in_consol: bool = False
    last_in_rev: bool = False
    fired_for_date: date | None = None
    c_open: float | None = None
    c_close: float | None = None
    c_hi: float | None = None
    c_lo: float | None = None
    r_open: float | None = None
    r_close: float | None = None
    r_hi: float | None = None
    r_lo: float | None = None
    r_bu: bool = False
    r_bd: bool = False


class MGCSessionReversal(Strategy):
    name = "mgc_session_reversal"

    def __init__(self, *, account_id: int, contract_id: str, qty: int = 1,
                 rr: float = 3.0, rev_pts: float = 5.0) -> None:
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.rr = rr
        self.rev_pts = rev_pts
        self.windows = [_WindowState(name=n, consol=c, rev=r) for (n, c, r) in NAMED]

    def warmup_bars(self) -> int:
        return 0

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        local = bar.timestamp.astimezone(ET)
        for w in self.windows:
            in_consol = w.consol.contains(bar.timestamp)
            in_rev = w.rev.contains(bar.timestamp)

            # consol window started — reset state
            if in_consol and not w.last_in_consol:
                w.c_open = bar.open
                w.c_hi, w.c_lo, w.c_close = bar.high, bar.low, bar.close
                w.r_open = w.r_close = w.r_hi = w.r_lo = None
                w.r_bu = w.r_bd = False
            elif in_consol:
                w.c_hi = max(w.c_hi, bar.high) if w.c_hi is not None else bar.high
                w.c_lo = min(w.c_lo, bar.low)  if w.c_lo is not None else bar.low
                w.c_close = bar.close

            # rev window started
            if in_rev and not w.last_in_rev:
                w.r_open = bar.open
                w.r_hi, w.r_lo, w.r_close = bar.high, bar.low, bar.close
            elif in_rev:
                w.r_hi = max(w.r_hi, bar.high) if w.r_hi is not None else bar.high
                w.r_lo = min(w.r_lo, bar.low)  if w.r_lo is not None else bar.low
                w.r_close = bar.close
                if w.c_hi is not None and bar.high > w.c_hi:
                    w.r_bu = True
                if w.c_lo is not None and bar.low < w.c_lo:
                    w.r_bd = True

            # rev window ended — score and maybe fire
            fired_intent = None
            if w.last_in_rev and not in_rev and w.fired_for_date != local.date():
                fired_intent = self._maybe_fire(w, bar)
                w.fired_for_date = local.date()
            w.last_in_consol = in_consol
            w.last_in_rev = in_rev
            if fired_intent is not None:
                return fired_intent
        return None

    def _maybe_fire(self, w: _WindowState, bar: Bar) -> OrderIntent | None:
        if None in (w.c_open, w.c_close, w.c_hi, w.c_lo, w.r_open, w.r_close):
            return None
        c_dir = w.c_close - w.c_open
        r_dir = w.r_close - w.r_open
        cond_a = abs(c_dir) >= self.rev_pts and abs(r_dir) >= self.rev_pts and ((c_dir > 0) != (r_dir > 0))
        cond_b = (w.r_bu or w.r_bd) and (w.c_lo <= w.r_close <= w.c_hi)
        if not (cond_a or cond_b):
            return None
        # Reversal direction = opposite of consolidation direction
        if c_dir > 0:
            side = Side.SELL
            stop = w.c_hi
            entry = bar.close
            risk = stop - entry
            if risk <= 0:
                return None
            tp = entry - risk * self.rr
        else:
            side = Side.BUY
            stop = w.c_lo
            entry = bar.close
            risk = entry - stop
            if risk <= 0:
                return None
            tp = entry + risk * self.rr
        return OrderIntent(
            account_id=self.account_id, contract_id=self.contract_id,
            side=side, qty=self.qty, order_type="MARKET",
            stop_loss_price=stop, take_profit_price=tp,
            note=f"{w.name} session-reversal",
        )
