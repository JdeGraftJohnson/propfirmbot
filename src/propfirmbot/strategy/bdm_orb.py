"""Big Daddy Max ORB — multi-session ORB strategy.

Source: Strategy Scripts (Pine Editor)/ORB.txt.rtf

Each ORB session has its own opening range, breakout window, and
state — so the strategy can run BOTH the NY cash-open ORB
(09:30–09:45 NY, trade window → 16:00) and the futures Globex
re-open ORB (18:00–18:15 NY, trade window → 22:00) within a single
24-hour cycle.

Per session day:
  1. ORB window: record session high + low.
  2. Trade window: wait for the *first* bar that closes outside the ORB.
  3. **Continuation**: that close-outside-ORB direction enters with stop
     at the ORB midpoint (or opposite ORB side, configurable) and TP at
     `rr × R` from entry.
  4. **Reversal**: if after the first breakout a later bar closes back
     inside the ORB, exit the continuation and enter the opposite
     direction. Stop at the failed-breakout swing extreme; TP at rr × R.
  5. **EOD flat** (per session): at the end of the trade window, close
     any remaining position.

Each session's day-state is keyed by (session_name, session_date), so the
NY-open and futures-open trades never share state and never interfere.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time
from enum import Enum

from ..indicators.session import ET
from .base import Bar, OrderIntent, Side, Strategy


class StopMode(str, Enum):
    ORB_MIDPOINT = "ORB Midpoint"
    OPPOSITE_ORB = "Opposite ORB Side"


@dataclass(frozen=True)
class OrbSession:
    name: str
    orb_start: time          # NY local
    orb_end: time
    trade_window_end: time


# Default sessions — both fire within a 24-hour cycle:
#   ny_open      : 09:30–09:45 ORB, trade until 16:00 (NYSE cash close)
#   futures_open : 18:00–18:15 ORB, trade until 22:00 (Asian KZ end)
DEFAULT_SESSIONS: tuple[OrbSession, ...] = (
    OrbSession("ny_open",      time(9, 30),  time(9, 45),  time(16, 0)),
    OrbSession("futures_open", time(18, 0),  time(18, 15), time(22, 0)),
)


@dataclass
class _DayState:
    session_name: str
    session_date: date
    orb_high: float | None = None
    orb_low: float | None = None
    orb_ready: bool = False
    first_breakout_dir: int = 0       # +1 long, -1 short, 0 none
    first_breakout_seen: bool = False
    continuation_taken: bool = False
    reversal_taken: bool = False
    failed_breakout_swing_high: float | None = None
    failed_breakout_swing_low: float | None = None
    position_side: int = 0            # +1 long, -1 short, 0 flat (bot-side belief)


class BigDaddyMaxORB(Strategy):
    """ORB on configurable opening windows. Defaults run BOTH NY-open and
    futures-open ORBs in one 24h cycle."""

    name = "bdm_orb"
    # No killzone_filter: each session manages its own time window.
    killzone_filter = None

    def __init__(
        self,
        *,
        account_id: int,
        contract_id: str,
        qty: int = 1,
        sessions: tuple[OrbSession, ...] = DEFAULT_SESSIONS,
        rr: float = 3.0,
        stop_mode: StopMode = StopMode.ORB_MIDPOINT,
        enable_continuation: bool = True,
        enable_reversal: bool = True,
        allow_reversal_after_continuation_closed: bool = False,
        close_at_session_end: bool = True,
    ) -> None:
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.sessions = tuple(sessions)
        self.rr = rr
        self.stop_mode = stop_mode
        self.enable_continuation = enable_continuation
        self.enable_reversal = enable_reversal
        self.allow_reversal_after_continuation_closed = (
            allow_reversal_after_continuation_closed
        )
        self.close_at_session_end = close_at_session_end
        # State keyed by (session_name, session_date).
        self._states: dict[tuple[str, date], _DayState] = {}

    def warmup_bars(self) -> int:
        return 0

    def on_fill(self, fill: dict) -> None:
        # Approximate: apply to most-recently-active state. (Live, you'd want
        # OCO-aware accounting; this is the legacy code path's behaviour.)
        if not self._states:
            return
        recent = max(self._states.values(), key=lambda s: s.session_date)
        side = fill.get("side", "").upper()
        size = int(fill.get("size", 0))
        if side == "BUY":
            recent.position_side += 0 if size == 0 else (1 if size > 0 else -1)
        elif side == "SELL":
            recent.position_side -= 0 if size == 0 else (1 if size > 0 else -1)

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        local = bar.timestamp.astimezone(ET)
        local_t = local.time()

        for sess in self.sessions:
            if not (sess.orb_start <= local_t < sess.trade_window_end):
                continue
            key = (sess.name, local.date())
            d = self._states.get(key)
            if d is None:
                d = _DayState(session_name=sess.name, session_date=local.date())
                self._states[key] = d

            in_orb = sess.orb_start <= local_t < sess.orb_end
            in_trade = sess.orb_end <= local_t < sess.trade_window_end

            # 1. Build ORB
            if in_orb:
                d.orb_high = bar.high if d.orb_high is None else max(d.orb_high, bar.high)
                d.orb_low = bar.low if d.orb_low is None else min(d.orb_low, bar.low)
                continue

            # 2. Mark ORB ready immediately after window closes
            if not d.orb_ready and d.orb_high is not None and d.orb_low is not None:
                d.orb_ready = True

            # 3. EOD flat for this session
            if (d.position_side != 0 and self.close_at_session_end
                    and local_t >= sess.trade_window_end):
                side = Side.SELL if d.position_side > 0 else Side.BUY
                qty = self.qty * abs(d.position_side)
                d.position_side = 0
                return OrderIntent(
                    account_id=self.account_id, contract_id=self.contract_id,
                    side=side, qty=qty, order_type="MARKET",
                    note=f"{sess.name} EOD flat",
                )

            if not (d.orb_ready and in_trade):
                continue

            # 4. Continuation
            if (self.enable_continuation
                    and not d.first_breakout_seen
                    and d.position_side == 0):
                intent = self._maybe_continuation(bar, d, sess.name)
                if intent is not None:
                    return self.maybe_emit(intent, bar.timestamp)

            # 5. Track failed-breakout swing extremes for the reversal stop
            if d.first_breakout_seen and not d.reversal_taken:
                if d.first_breakout_dir == 1:
                    d.failed_breakout_swing_high = (
                        bar.high if d.failed_breakout_swing_high is None
                        else max(d.failed_breakout_swing_high, bar.high)
                    )
                elif d.first_breakout_dir == -1:
                    d.failed_breakout_swing_low = (
                        bar.low if d.failed_breakout_swing_low is None
                        else min(d.failed_breakout_swing_low, bar.low)
                    )

            # 6. Reversal
            if self.enable_reversal and d.first_breakout_seen and not d.reversal_taken:
                intent = self._maybe_reversal(bar, d, sess.name)
                if intent is not None:
                    return self.maybe_emit(intent, bar.timestamp)

        return None

    # ---- Internals -------------------------------------------------------
    def _maybe_continuation(self, bar: Bar, d: _DayState, sess_name: str) -> OrderIntent | None:
        assert d.orb_high is not None and d.orb_low is not None
        orb_mid = (d.orb_high + d.orb_low) / 2.0

        if bar.close > d.orb_high:
            stop = orb_mid if self.stop_mode is StopMode.ORB_MIDPOINT else d.orb_low
            risk = bar.close - stop
            if risk <= 0:
                return None
            d.first_breakout_seen = True
            d.first_breakout_dir = 1
            d.failed_breakout_swing_high = bar.high
            d.continuation_taken = True
            d.position_side = 1
            return OrderIntent(
                account_id=self.account_id, contract_id=self.contract_id,
                side=Side.BUY, qty=self.qty, order_type="MARKET",
                stop_loss_price=stop,
                take_profit_price=bar.close + risk * self.rr,
                note=f"{sess_name} continuation long",
            )

        if bar.close < d.orb_low:
            stop = orb_mid if self.stop_mode is StopMode.ORB_MIDPOINT else d.orb_high
            risk = stop - bar.close
            if risk <= 0:
                return None
            d.first_breakout_seen = True
            d.first_breakout_dir = -1
            d.failed_breakout_swing_low = bar.low
            d.continuation_taken = True
            d.position_side = -1
            return OrderIntent(
                account_id=self.account_id, contract_id=self.contract_id,
                side=Side.SELL, qty=self.qty, order_type="MARKET",
                stop_loss_price=stop,
                take_profit_price=bar.close - risk * self.rr,
                note=f"{sess_name} continuation short",
            )
        return None

    def _maybe_reversal(self, bar: Bar, d: _DayState, sess_name: str) -> OrderIntent | None:
        assert d.orb_high is not None and d.orb_low is not None
        close_back_inside = d.orb_low < bar.close < d.orb_high
        if not close_back_inside:
            return None
        position_open = d.position_side != 0
        gate_open = (
            not self.enable_continuation
            or self.allow_reversal_after_continuation_closed
            or position_open
        )
        if not gate_open:
            return None
        flatten_qty = self.qty * abs(d.position_side)

        if d.first_breakout_dir == 1 and d.failed_breakout_swing_high is not None:
            stop = d.failed_breakout_swing_high
            risk = stop - bar.close
            if risk <= 0:
                return None
            d.reversal_taken = True
            d.position_side = -1
            return OrderIntent(
                account_id=self.account_id, contract_id=self.contract_id,
                side=Side.SELL, qty=self.qty + flatten_qty, order_type="MARKET",
                stop_loss_price=stop,
                take_profit_price=bar.close - risk * self.rr,
                note=f"{sess_name} failed-long reversal short",
            )
        if d.first_breakout_dir == -1 and d.failed_breakout_swing_low is not None:
            stop = d.failed_breakout_swing_low
            risk = bar.close - stop
            if risk <= 0:
                return None
            d.reversal_taken = True
            d.position_side = 1
            return OrderIntent(
                account_id=self.account_id, contract_id=self.contract_id,
                side=Side.BUY, qty=self.qty + flatten_qty, order_type="MARKET",
                stop_loss_price=stop,
                take_profit_price=bar.close + risk * self.rr,
                note=f"{sess_name} failed-short reversal long",
            )
        return None
