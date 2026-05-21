"""DXY-confluence Opening-Range-Breakout on MGC (micro gold).

Trades MGC off opening ranges per Globex session, gated by a synthetic US
Dollar Index. See docs/runbooks/dxy_orb_live.md for the operating guide and
the docs/runbooks/*_plan.md files for the ORB3 / reversal / persist-levels
designs.

CORE LADDER — two 15m opening ranges (ORB1 18:00-18:15, ORB2 20:00-20:15 in
the evening session; 08:00 / 09:30 in the NY-morning session). After both
form, a 2-rung layered ladder is built (2:1 RR), direction commits on the
first 15m bar to freshly cross play-1, plays fire one per bar. An ORB1-only
bridge ladder trades the gap between orb1_end and orb2_start. Overlapping
ORBs collapse to a single play on the union range.

SYNTHETIC-DXY CONFLUENCE — DXY is structurally inverse to gold: a long is
only taken when DXY is breaking down, a short only when DXY is breaking up.
A missing/contrary DXY reading is a hard veto.

PD/PW/PM LEVELS — an internal LevelTracker extends a play's take-profit out
to a nearby previous-day/week/month level (never inward).

5m RETEST-AND-RECLAIM — a 15m rung the bot was offline for (warmup-fired,
`missed`) can still be entered on a 5m bar that retests-and-reclaims the
level, within `retest_window_min`.

ORB3 — an independent 21:00-21:10 ET breakout (10-min range from 5m bars),
PM session only (`orb3_enabled`). Standalone 1-rung-per-direction setup,
fires only when the account is flat, one entry per session.

LEVEL-RECLAIM REVERSAL — when a ladder/ORB3 play's take-profit was extended
to a PD/PW/PM level and that play exits there flat, a reversal is armed: a
5m bar closing back through the level fires the opposite direction. Flat-
gated, one-shot, structural stop with a 7pt minimum-risk floor, qty 2 +
$500 cap for a weekly/monthly level (qty 1 + $250 for a daily one).

FEED CONTRACT — the runner calls `on_reference_bar(dxy_bar)` for each
synthetic-DXY bar before the same-timestamp MGC bar reaches `on_bar`, and
feeds both 15m and 5m bars. `account_flat` is kept current by the runner.
"""

from __future__ import annotations

import logging
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import time

from ..audit import play_log
from ..indicators.levels import LevelTracker, _trading_day_label
from ..indicators.session import ET
from .base import Bar, OrderIntent, Side, Strategy

log = logging.getLogger(__name__)

_LONG, _SHORT, _FLAT = 1, -1, 0


@dataclass
class _Orb:
    """A recorded opening range."""
    high: float
    low: float

    @property
    def mid(self) -> float:
        return (self.high + self.low) / 2.0


@dataclass
class _Play:
    entry: float
    stop: float
    take_profit: float
    direction: int = 0
    qty: int = 1
    kind: str = "orb"               # orb | orb3 | reversal
    fired: bool = False
    fired_at: object = None         # datetime of the bar that triggered it
    missed: bool = False            # warmup-fired, no real order — 5m-retest eligible
    tp_level: float | None = None   # PD/PW/PM level the take-profit snapped to
    tp_tier: str | None = None      # "PD" | "PW" | "PM" | None
    max_loss_override: float | None = None
    exempt_trade_count: bool = False


@dataclass
class _DayState:
    """Per-Globex-day state, keyed by the trading-day label (rolls 18:00 ET)."""
    day_label: str
    orb1: _Orb | None = None
    orb2: _Orb | None = None
    dxy_orb1: _Orb | None = None
    dxy_orb2: _Orb | None = None
    ladder_built: bool = False
    single_orb_mode: bool = False        # overlap-collapse (rare)
    single_orb_phase: bool = False       # ORB1-only transitional ladder
    direction: int = _FLAT               # currently-active ladder direction
    long_plays: list[_Play] = field(default_factory=list)
    short_plays: list[_Play] = field(default_factory=list)
    prev_close: float | None = None
    # Counter-direction / ORB1-locked-fallback (see
    # docs/runbooks/counter_direction_orb1_lock_plan.md)
    locked_direction: int = _FLAT        # the first ORB1-break direction (fallback)
    counter_play: _Play | None = None    # the live counter-direction play
    counter_locked_out: bool = False     # a counter play was stopped out
    # ORB3 — independent 21:00-21:10 breakout (PM session only)
    orb3: _Orb | None = None
    orb3_built: bool = False
    orb3_direction: int = _FLAT
    orb3_long: _Play | None = None
    orb3_short: _Play | None = None
    orb3_fired: bool = False
    orb3_prev_close: float | None = None
    # Level-reclaim reversal
    rev_pending: bool = False        # a level-TP play fired; watching for the tag
    rev_touched: bool = False        # price has reached the level
    rev_armed: bool = False          # account went flat after the tag — armed
    rev_fired: bool = False          # one-shot consumed
    rev_dir: int = _FLAT             # reversal direction (opposite the original)
    rev_level: float | None = None
    rev_tier: str | None = None
    rev_extreme: float | None = None  # running test extreme since the tag


def _accum(orb: _Orb | None, bar: Bar) -> _Orb:
    if orb is None:
        return _Orb(high=bar.high, low=bar.low)
    orb.high = max(orb.high, bar.high)
    orb.low = min(orb.low, bar.low)
    return orb


class DxyConfluenceORB(Strategy):
    """Multi-session ORB on MGC, gated by a synthetic-DXY ORB. See module docstring."""

    name = "dxy_orb"
    killzone_filter = None  # the ORB sessions manage their own windows

    def __init__(
        self,
        *,
        account_id: int,
        contract_id: str,
        qty: int = 1,
        rr: float = 2.0,
        tick: float = 0.1,                       # MGC minimum tick
        timeframe: str = "15m",
        orb1_start: time = time(18, 0),
        orb1_end: time = time(18, 15),
        orb2_start: time = time(20, 0),
        orb2_end: time = time(20, 15),
        trade_start: time = time(20, 15),
        trade_end: time = time(2, 0),            # next-morning cutoff (same day-label)
        stop_buffer_ticks: int = 1,
        dxy_filter: bool = True,                 # hard veto on contrary/absent DXY
        dxy_tolerance_pct: float = 0.0,          # acceptance band around the DXY ORB level
        level_pt_extend: bool = True,
        pt_extend_factor: float = 1.5,           # reach up to 1.5x the 2:1 distance
        point_value: float = 10.0,               # USD per 1.0 point (MGC = $10)
        max_loss_per_trade: float = 200.0,       # skip a play whose risk exceeds this
        fixed_risk_pt: float = 10.0,             # ORB-ladder stop distance from entry
        allow_single_orb_phase: bool = True,     # trade ORB1 alone before ORB2 forms
        retest_enabled: bool = True,             # 5m retest-and-reclaim on a missed entry
        retest_window_min: int = 90,             # retest valid this many min after the miss
        orb3_enabled: bool = False,              # independent 21:00-21:10 breakout (PM only)
        orb3_start: time = time(21, 0),
        orb3_end: time = time(21, 10),
        reversal_enabled: bool = True,           # level-reclaim reversal
        reversal_min_risk_pt: float = 7.0,       # minimum-risk floor on a reversal
        reversal_base_cap: float = 250.0,        # per-trade cap = base * qty
        warmup: int = 1500,
    ) -> None:
        if rr <= 0:
            raise ValueError("rr must be positive")
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.rr = rr
        self.tick = tick
        self.timeframe = timeframe
        self.orb1_start, self.orb1_end = orb1_start, orb1_end
        self.orb2_start, self.orb2_end = orb2_start, orb2_end
        self.trade_start, self.trade_end = trade_start, trade_end
        self.stop_buffer_ticks = stop_buffer_ticks
        self.dxy_filter = dxy_filter
        self.dxy_tolerance_pct = dxy_tolerance_pct
        self.level_pt_extend = level_pt_extend
        self.pt_extend_factor = pt_extend_factor
        self.point_value = point_value
        self.max_loss_per_trade = max_loss_per_trade
        self.fixed_risk_pt = fixed_risk_pt
        self.allow_single_orb_phase = allow_single_orb_phase
        self.retest_enabled = retest_enabled
        self.retest_window_min = retest_window_min
        self.orb3_enabled = orb3_enabled
        self.orb3_start, self.orb3_end = orb3_start, orb3_end
        self.reversal_enabled = reversal_enabled
        self.reversal_min_risk_pt = reversal_min_risk_pt
        self.reversal_base_cap = reversal_base_cap
        self.warmup = warmup

        # Kept current by the runner from the UserHub position tracker. The
        # ORB3 and level-reclaim reversal entries fire only when this is True.
        self.account_flat: bool = True
        # Set True by the runner during warmup replay. While True the
        # level-reclaim reversal does not arm — a reversal off a level the
        # bot was offline for is stale (consistent with the no-chase rule).
        self._in_warmup: bool = False

        self.levels = LevelTracker()
        self._states: dict[str, _DayState] = {}
        self._dxy_by_ts: OrderedDict = OrderedDict()  # ts -> DXY Bar

    def warmup_bars(self) -> int:
        return self.warmup

    # ---- helpers ---------------------------------------------------------
    def _round(self, px: float) -> float:
        return round(round(px / self.tick) * self.tick, 6)

    def _state_for(self, ts) -> _DayState:
        label = _trading_day_label(ts)
        st = self._states.get(label)
        if st is None:
            st = _DayState(day_label=label)
            self._states[label] = st
            while len(self._states) > 40:
                self._states.pop(min(self._states), None)
        return st

    def _in_trade_window(self, lt: time) -> bool:
        """True inside [trade_start, trade_end). Handles a same-day window and
        one that straddles midnight (both edges share one Globex day-label)."""
        if self.trade_start <= self.trade_end:
            return self.trade_start <= lt < self.trade_end
        return lt >= self.trade_start or lt < self.trade_end

    def _collect(self, state: _DayState, bar: Bar, *, is_dxy: bool) -> None:
        """Accumulate a 15m bar into the ORB1/ORB2 windows."""
        lt = bar.timestamp.astimezone(ET).time()
        if self.orb1_start <= lt < self.orb1_end:
            if is_dxy:
                state.dxy_orb1 = _accum(state.dxy_orb1, bar)
            else:
                state.orb1 = _accum(state.orb1, bar)
        elif self.orb2_start <= lt < self.orb2_end:
            if is_dxy:
                state.dxy_orb2 = _accum(state.dxy_orb2, bar)
            else:
                state.orb2 = _accum(state.orb2, bar)

    # ---- DXY reference feed ---------------------------------------------
    def on_reference_bar(self, bar: Bar) -> None:
        """Feed a synthetic-DXY bar. Call this BEFORE the same-stamp MGC bar.
        Both 15m and 5m DXY bars arrive here; only 15m ones land in an ORB
        window, so `_collect` naturally ignores the 5m ones."""
        self._dxy_by_ts[bar.timestamp] = bar
        while len(self._dxy_by_ts) > 600:
            self._dxy_by_ts.popitem(last=False)
        self._collect(self._state_for(bar.timestamp), bar, is_dxy=True)

    # ---- broker round-trip close ----------------------------------------
    def on_position_closed(self, realized_pnl: float) -> None:
        """Called by the runner when a round-trip closes (net position → 0),
        with the broker-realized P&L. If a counter-direction play was live,
        a LOSING close locks the counter out for the session and reverts the
        active direction to the ORB1-locked one; a winning/flat close just
        clears the counter play (the counter direction stays active).

        This replaces price-vs-stop guessing — the broker bracket fills at a
        slipped price, so only the realized P&L is authoritative."""
        for state in self._states.values():
            if state.counter_play is None or state.counter_locked_out:
                continue
            state.counter_play = None
            if realized_pnl < 0:
                state.counter_locked_out = True
                state.direction = state.locked_direction
                log.info("dxy_orb: counter play closed at a LOSS ($%.2f) — "
                         "reverting to ORB1-locked dir=%d, counter locked out "
                         "for the session", realized_pnl, state.locked_direction)
            else:
                log.info("dxy_orb: counter play closed flat/profit ($%.2f) — "
                         "counter direction stays active", realized_pnl)
            return

    # ---- play / ladder construction -------------------------------------
    def _make_play(self, entry: float, direction: int,
                   *, kind: str = "orb", qty: int | None = None,
                   cap: float | None = None) -> "_Play | None":
        """Build one ORB-ladder play. The ORB level is the ENTRY trigger; the
        stop is a FIXED distance (`fixed_risk_pt`) from the entry, not the ORB
        extreme — so risk is bounded and a wide ORB no longer blows the cap.
        Take-profit is 2:1 off that fixed risk."""
        entry = self._round(entry)
        qty = self.qty if qty is None else qty
        cap = self.max_loss_per_trade if cap is None else cap
        risk = self.fixed_risk_pt
        if risk <= 0:
            return None
        if direction == _LONG:
            stop = entry - risk
            raw_pt = entry + self.rr * risk
        else:
            stop = entry + risk
            raw_pt = entry - self.rr * risk
        risk_usd = risk * qty * self.point_value
        if risk_usd > cap:
            log.info("dxy_orb: %s play skipped — risk $%.0f > cap $%.0f "
                     "(entry=%.1f stop=%.1f)", kind, risk_usd, cap, entry, stop)
            play_log.log_event(
                "skipped", strategy=self.name, kind=kind, reason="over_cap",
                direction=("long" if direction == _LONG else "short"),
                entry=entry, stop=stop, risk_usd=round(risk_usd, 2), cap=cap)
            return None
        pt, tier = self._extend_pt(entry, raw_pt, direction)
        return _Play(entry=entry, stop=self._round(stop),
                     take_profit=self._round(pt), direction=direction,
                     qty=qty, kind=kind, tp_level=(pt if tier else None),
                     tp_tier=tier)

    def _extend_pt(self, entry: float, raw_pt: float, direction: int):
        """Reach the take-profit out to a nearby PD/PW/PM level (never inward).
        Returns (take_profit, tier) — tier is 'PD'/'PW'/'PM' or None."""
        if not self.level_pt_extend:
            return raw_pt, None
        reach = entry + (raw_pt - entry) * self.pt_extend_factor
        if direction == _LONG:
            cands = [(lv, t) for lv, t in ((self.levels.pdh, "PD"),
                                           (self.levels.pwh, "PW"),
                                           (self.levels.pmh, "PM"))
                     if lv is not None and raw_pt < lv <= reach]
            if not cands:
                return raw_pt, None
            lv, tier = min(cands, key=lambda c: c[0])
            return lv - self.tick, tier
        cands = [(lv, t) for lv, t in ((self.levels.pdl, "PD"),
                                       (self.levels.pwl, "PW"),
                                       (self.levels.pml, "PM"))
                 if lv is not None and reach <= lv < raw_pt]
        if not cands:
            return raw_pt, None
        lv, tier = max(cands, key=lambda c: c[0])
        return lv + self.tick, tier

    def _build_ladder(self, state: _DayState) -> None:
        a, b = state.orb1, state.orb2
        assert a is not None and b is not None
        prior_long = {p.entry for p in state.long_plays if p.fired}
        prior_short = {p.entry for p in state.short_plays if p.fired}
        lower, upper = (a, b) if a.mid <= b.mid else (b, a)
        # ORB extremes are ENTRY triggers only; the stop is the fixed-risk
        # distance applied inside _make_play.
        if lower.high >= upper.low:
            state.single_orb_mode = True
            hi = max(lower.high, upper.high)
            lo = min(lower.low, upper.low)
            longs = [self._make_play(hi, _LONG)]
            shorts = [self._make_play(lo, _SHORT)]
        else:
            longs = [self._make_play(lower.high, _LONG),
                     self._make_play(upper.low, _LONG)]
            shorts = [self._make_play(upper.low, _SHORT),
                      self._make_play(lower.high, _SHORT)]
        state.long_plays = [p for p in longs if p is not None]
        state.short_plays = [p for p in shorts if p is not None]
        for p in state.long_plays:
            if p.entry in prior_long:
                p.fired = True
        for p in state.short_plays:
            if p.entry in prior_short:
                p.fired = True
        state.ladder_built = True
        state.single_orb_phase = False

    def _build_single_orb_ladder(self, state: _DayState) -> None:
        """ORB1-only transitional ladder, active between orb1_end and orb2_end."""
        a = state.orb1
        assert a is not None
        longs = [self._make_play(a.high, _LONG)]
        shorts = [self._make_play(a.low, _SHORT)]
        state.long_plays = [p for p in longs if p is not None]
        state.short_plays = [p for p in shorts if p is not None]
        state.ladder_built = True
        state.single_orb_phase = True
        state.single_orb_mode = False

    # ---- DXY confluence --------------------------------------------------
    def _dxy_confirms(self, state: _DayState, direction: int, ts) -> bool:
        if not self.dxy_filter:
            return True
        dxy = self._dxy_by_ts.get(ts)
        if dxy is None:
            return False
        tol = self.dxy_tolerance_pct
        if state.single_orb_phase:
            if state.dxy_orb1 is None:
                return False
            if direction == _LONG:
                return dxy.close < state.dxy_orb1.low * (1.0 + tol)
            return dxy.close > state.dxy_orb1.high * (1.0 - tol)
        if state.dxy_orb1 is None or state.dxy_orb2 is None:
            return False
        d1, d2 = state.dxy_orb1, state.dxy_orb2
        lower, upper = (d1, d2) if d1.mid <= d2.mid else (d2, d1)
        if direction == _LONG:
            return dxy.close < lower.low * (1.0 + tol)
        return dxy.close > upper.high * (1.0 - tol)

    # ---- reversal arming -------------------------------------------------
    def _arm_pending_reversal(self, state: _DayState, play: _Play) -> None:
        """A play whose take-profit was extended to a PD/PW/PM level just
        fired — record a pending reversal in the OPPOSITE direction."""
        if not self.reversal_enabled or play.tp_level is None:
            return
        if self._in_warmup or state.rev_fired:
            return
        state.rev_pending = True
        state.rev_touched = False
        state.rev_armed = False
        state.rev_dir = _SHORT if play.direction == _LONG else _LONG
        state.rev_level = play.tp_level
        state.rev_tier = play.tp_tier
        state.rev_extreme = None

    def _update_reversal_tracking(self, state: _DayState, bar: Bar) -> None:
        """Each bar: detect price reaching the level, accumulate the test
        extreme, and arm once the account is flat after the tag."""
        if state.rev_fired or not state.rev_pending or state.rev_level is None:
            return
        lvl = state.rev_level
        if not state.rev_touched:
            # rev_dir LONG → original was a short targeting a low → tagged
            # when price trades down to the level. Mirror for a short.
            reached = (bar.low <= lvl if state.rev_dir == _LONG
                       else bar.high >= lvl)
            if not reached:
                return
            state.rev_touched = True
            state.rev_extreme = bar.low if state.rev_dir == _LONG else bar.high
        else:
            if state.rev_dir == _LONG:
                state.rev_extreme = min(state.rev_extreme, bar.low)
            else:
                state.rev_extreme = max(state.rev_extreme, bar.high)
        if state.rev_touched and not state.rev_armed and self.account_flat:
            state.rev_armed = True

    # ---- 5m entry path (arbiter: reversal > ORB3 > retest) --------------
    def _on_5m_bar(self, bar: Bar) -> OrderIntent | None:
        state = self._state_for(bar.timestamp)
        if self.orb3_enabled:
            self._collect_orb3(state, bar)
            self._maybe_build_orb3(state, bar)
        self._update_reversal_tracking(state, bar)
        intent = self._try_reversal(state, bar)
        if intent is None and self.orb3_enabled:
            intent = self._try_orb3(state, bar)
        if intent is None:
            intent = self._on_retest_bar(state, bar)
        state.orb3_prev_close = bar.close
        return intent

    # ---- ORB3 ------------------------------------------------------------
    def _collect_orb3(self, state: _DayState, bar: Bar) -> None:
        lt = bar.timestamp.astimezone(ET).time()
        if self.orb3_start <= lt < self.orb3_end:
            state.orb3 = _accum(state.orb3, bar)

    def _maybe_build_orb3(self, state: _DayState, bar: Bar) -> None:
        lt = bar.timestamp.astimezone(ET).time()
        if state.orb3_built or state.orb3 is None or lt < self.orb3_end:
            return
        state.orb3_long = self._make_play(state.orb3.high, _LONG, kind="orb3")
        state.orb3_short = self._make_play(state.orb3.low, _SHORT, kind="orb3")
        state.orb3_built = True

    def _try_orb3(self, state: _DayState, bar: Bar) -> OrderIntent | None:
        if not state.orb3_built or state.orb3_fired:
            return None
        if not self.account_flat:
            return None  # flat-gated — never pyramid
        lt = bar.timestamp.astimezone(ET).time()
        if not self._in_trade_window(lt):
            return None
        close, pc = bar.close, state.orb3_prev_close
        if state.orb3_direction == _FLAT:
            if pc is None:
                return None
            lt_e = state.orb3_long.entry if state.orb3_long else None
            st_e = state.orb3_short.entry if state.orb3_short else None
            if lt_e is not None and pc <= lt_e < close:
                state.orb3_direction = _LONG
            elif st_e is not None and pc >= st_e > close:
                state.orb3_direction = _SHORT
            else:
                return None
        play = (state.orb3_long if state.orb3_direction == _LONG
                else state.orb3_short)
        if play is None or play.fired:
            return None
        breached = (close >= play.entry if state.orb3_direction == _LONG
                    else close <= play.entry)
        if not breached:
            return None
        if not self._dxy_confirms(state, state.orb3_direction, bar.timestamp):
            return None
        play.fired = True
        play.fired_at = bar.timestamp
        state.orb3_fired = True
        self._arm_pending_reversal(state, play)
        return self._intent(state, play, mode="ORB3")

    # ---- level-reclaim reversal -----------------------------------------
    def _try_reversal(self, state: _DayState, bar: Bar) -> OrderIntent | None:
        if not self.reversal_enabled or state.rev_fired:
            return None
        if not state.rev_armed or state.rev_level is None:
            return None
        if not self.account_flat:
            return None  # flat-gated
        lt = bar.timestamp.astimezone(ET).time()
        if not self._in_trade_window(lt):
            return None
        lvl = state.rev_level
        # Reclaim: a 5m bar closing back THROUGH the level in the reversal dir.
        if state.rev_dir == _LONG:
            if bar.close <= lvl:
                return None
        else:
            if bar.close >= lvl:
                return None
        if not self._dxy_confirms(state, state.rev_dir, bar.timestamp):
            return None
        play = self._build_reversal_play(state, bar)
        if play is None:
            return None
        play.fired = True
        play.fired_at = bar.timestamp
        state.rev_fired = True
        return self._intent(state, play, mode="reversal")

    def _build_reversal_play(self, state: _DayState, bar: Bar) -> "_Play | None":
        """Structural stop at the test extreme ± buffer, widened to a 7pt
        minimum-risk floor; qty 2 + $500 cap for a weekly/monthly level."""
        entry = self._round(bar.close)
        buf = self.stop_buffer_ticks * self.tick
        ext = state.rev_extreme
        if ext is None:
            ext = bar.low if state.rev_dir == _LONG else bar.high
        if state.rev_dir == _LONG:
            struct_stop = ext - buf
            risk = entry - struct_stop
        else:
            struct_stop = ext + buf
            risk = struct_stop - entry
        if risk <= 0:
            risk = self.reversal_min_risk_pt
        # Minimum-risk floor — widen (never tighten) the stop.
        risk = max(risk, self.reversal_min_risk_pt)
        qty = 2 if state.rev_tier in ("PW", "PM") else 1
        cap = self.reversal_base_cap * qty
        risk_usd = risk * qty * self.point_value
        if risk_usd > cap:
            log.info("dxy_orb: reversal skipped — risk $%.0f > cap $%.0f "
                     "(tier=%s qty=%d)", risk_usd, cap, state.rev_tier, qty)
            play_log.log_event("skipped", strategy=self.name, kind="reversal",
                               reason="over_cap", risk_usd=round(risk_usd, 2),
                               cap=cap, tier=state.rev_tier, qty=qty)
            return None
        if state.rev_dir == _LONG:
            stop = entry - risk
            raw_pt = entry + self.rr * risk
        else:
            stop = entry + risk
            raw_pt = entry - self.rr * risk
        pt, tier = self._extend_pt(entry, raw_pt, state.rev_dir)
        return _Play(entry=entry, stop=self._round(stop),
                     take_profit=self._round(pt), direction=state.rev_dir,
                     qty=qty, kind="reversal", tp_level=(pt if tier else None),
                     tp_tier=tier, max_loss_override=cap,
                     exempt_trade_count=True)

    # ---- 5m retest-and-reclaim ------------------------------------------
    def _on_retest_bar(self, state: _DayState, bar: Bar) -> OrderIntent | None:
        """A 5m retest-and-reclaim of a warmup-missed 15m rung."""
        if not self.retest_enabled:
            return None
        if not state.ladder_built or state.direction == _FLAT:
            return None
        if not self.account_flat:
            return None  # flat-gated for consistency with ORB3 / reversal
        lt = bar.timestamp.astimezone(ET).time()
        in_bridge = (state.single_orb_phase
                     and self.orb1_end <= lt < self.orb2_start)
        if not (self._in_trade_window(lt) or in_bridge):
            return None
        plays = state.long_plays if state.direction == _LONG else state.short_plays
        for play in plays:
            if not play.missed:
                continue
            if play.fired_at is not None:
                age_min = (bar.timestamp - play.fired_at).total_seconds() / 60.0
                if age_min > self.retest_window_min:
                    continue
            if state.direction == _LONG:
                reclaim = bar.low <= play.entry and bar.close > play.entry
            else:
                reclaim = bar.high >= play.entry and bar.close < play.entry
            if not reclaim:
                continue
            if not self._dxy_confirms(state, state.direction, bar.timestamp):
                return None
            play.missed = False
            play.fired = True
            return self._intent(state, play, mode="5m-retest")
        return None

    # ---- main bar hook ---------------------------------------------------
    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        if timeframe == "5m":
            return self._on_5m_bar(bar)
        if timeframe and self.timeframe and timeframe != self.timeframe:
            return None
        self.levels.on_bar(bar)
        state = self._state_for(bar.timestamp)
        self._collect(state, bar, is_dxy=False)
        self._update_reversal_tracking(state, bar)

        lt = bar.timestamp.astimezone(ET).time()
        if state.orb1 and state.orb2 and lt >= self.orb2_end and (
            not state.ladder_built or state.single_orb_phase
        ):
            self._build_ladder(state)
        elif (
            self.allow_single_orb_phase
            and not state.ladder_built
            and state.orb1
            and lt >= self.orb1_end
            and not (state.orb2 and lt >= self.orb2_end)
        ):
            self._build_single_orb_ladder(state)

        intent: OrderIntent | None = None
        in_bridge = (state.single_orb_phase
                     and self.orb1_end <= lt < self.orb2_start)
        if state.ladder_built and (self._in_trade_window(lt) or in_bridge):
            intent = self._step(state, bar)
        state.prev_close = bar.close
        return intent

    def _step(self, state: _DayState, bar: Bar) -> OrderIntent | None:
        close = bar.close
        pc = state.prev_close

        # Counter-direction play resolution is NOT done here — a price-based
        # stop guess is wrong when the entry slips off the trigger. The runner
        # calls on_position_closed() with the broker-realized P&L instead.

        # --- initial commit: first ORB break sets the locked direction ---
        if state.direction == _FLAT:
            if pc is None:
                return None
            long_trig = state.long_plays[0].entry if state.long_plays else None
            short_trig = state.short_plays[0].entry if state.short_plays else None
            if long_trig is not None and pc <= long_trig < close:
                state.direction = _LONG
            elif short_trig is not None and pc >= short_trig > close:
                state.direction = _SHORT
            else:
                return None
            state.locked_direction = state.direction
        else:
            # --- counter-direction flip --------------------------------
            # Once, while still on the locked direction, flat, and not
            # locked out: a fresh cross of the COUNTER play-1 trigger flips
            # the active direction. Flat-gated — never holds opposite legs.
            if (state.direction == state.locked_direction
                    and state.counter_play is None
                    and not state.counter_locked_out
                    and self.account_flat):
                counter = _SHORT if state.locked_direction == _LONG else _LONG
                cplays = (state.long_plays if counter == _LONG
                          else state.short_plays)
                ctrig = cplays[0].entry if cplays else None
                if ctrig is not None and (
                    (counter == _LONG and pc <= ctrig < close)
                    or (counter == _SHORT and pc >= ctrig > close)
                ):
                    state.direction = counter

        plays = state.long_plays if state.direction == _LONG else state.short_plays
        is_counter = (state.locked_direction != _FLAT
                      and state.direction != state.locked_direction)
        for idx, play in enumerate(plays):
            if play.fired:
                continue
            breached = (close >= play.entry if state.direction == _LONG
                        else close <= play.entry)
            if not breached:
                break  # ladder is ordered — later rungs are further away
            # A counter-direction entry is flat-gated (no opposite legs).
            if is_counter and not self.account_flat:
                return None
            if not self._dxy_confirms(state, state.direction, bar.timestamp):
                return None  # DXY veto — leave unfired, retry next bar
            play.fired = True
            play.fired_at = bar.timestamp
            self._arm_pending_reversal(state, play)
            if is_counter and state.counter_play is None:
                state.counter_play = play
            mode = ("ORB1-only" if state.single_orb_phase
                    else "single-ORB" if state.single_orb_mode else "layered")
            if is_counter:
                mode = f"{mode}+counter"
            return self._intent(state, play, mode=mode,
                                rung=f"{idx + 1}/{len(plays)}")
        return None

    # ---- intent builder --------------------------------------------------
    def _intent(self, state: _DayState, play: _Play, *, mode: str,
                rung: str = "1/1") -> OrderIntent:
        side = Side.BUY if play.direction == _LONG else Side.SELL
        label = "long" if play.direction == _LONG else "short"
        stop_ticks = round(abs(play.entry - play.stop) / self.tick)
        tp_ticks = round(abs(play.entry - play.take_profit) / self.tick)
        note = (f"dxy_orb {label} {play.kind} play{rung} [{mode}] "
                f"entry={play.entry} stop={play.stop} pt={play.take_profit} "
                f"qty={play.qty}")
        play_log.log_event(
            "emitted", strategy=self.name, kind=play.kind, side=side,
            qty=play.qty, direction=label, mode=mode, rung=rung,
            entry=play.entry, stop=play.stop, take_profit=play.take_profit,
            stop_ticks=stop_ticks, tp_ticks=tp_ticks, tp_tier=play.tp_tier,
            max_loss_override=play.max_loss_override,
            exempt_trade_count=play.exempt_trade_count,
            day_label=state.day_label, note=note)
        return OrderIntent(
            account_id=self.account_id, contract_id=self.contract_id,
            side=side, qty=play.qty, order_type="MARKET",
            stop_loss_price=play.stop, take_profit_price=play.take_profit,
            stop_loss_ticks=stop_ticks, take_profit_ticks=tp_ticks,
            max_loss_override=play.max_loss_override,
            exempt_trade_count=play.exempt_trade_count, note=note)
