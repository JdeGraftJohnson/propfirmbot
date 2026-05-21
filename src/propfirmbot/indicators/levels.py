"""Price-level tracker — daily / weekly highs and lows.

The bread-and-butter ICT reference levels:
  - Today's running high/low
  - Previous Day High/Low (PDH / PDL) — last completed trading day
  - Previous Week High/Low (PWH / PWL) — last completed trading week
  - Recent N days' H/L history
  - Recent N weeks' H/L history

Boundaries are configurable but default to the futures Globex calendar:
  trading day  = 18:00 ET → 17:00 ET (next day)
  trading week = Sunday 18:00 ET → Friday 17:00 ET

Strategies and the bot dashboard consult these levels for liquidity targets,
stop placement, and confluence (e.g. "long setup invalidated if a candle
closes below PDL").
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import TYPE_CHECKING

from .session import ET

if TYPE_CHECKING:
    from ..strategy.base import Bar


@dataclass
class _RangeWindow:
    """A high/low window scoped to a date (day) or week-id ISO tuple."""
    label: str                    # "2026-05-14" or "2026-W20"
    start: datetime
    high: float
    low: float
    last_update: datetime
    completed: bool = False


def _trading_day_label(ts: datetime, day_start_hour: int = 18) -> str:
    """A Globex-day label. Bars after 18:00 ET belong to the *next* calendar day."""
    local = ts.astimezone(ET)
    d = local.date()
    if local.hour >= day_start_hour:
        d = d + timedelta(days=1)
    return d.isoformat()


def _trading_week_label(ts: datetime) -> str:
    """A Globex-week label using ISO year-week of the trading day's calendar date.

    Trading week starts Sunday 18:00 ET (Sunday's bars labelled with Monday's date,
    via _trading_day_label). So Sunday-evening through Friday-close map to the
    same ISO week if we use the Globex day label as input.
    """
    day_lbl = _trading_day_label(ts)
    # parse YYYY-MM-DD
    d = date.fromisoformat(day_lbl)
    iso_year, iso_week, _ = d.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def _trading_month_label(ts: datetime) -> str:
    """Calendar-month label for the bar's trading day. Matches the day label's date."""
    day_lbl = _trading_day_label(ts)
    d = date.fromisoformat(day_lbl)
    return f"{d.year}-{d.month:02d}"


@dataclass
class LevelTracker:
    """Maintains daily, weekly, and monthly H/L for one instrument."""

    days_to_keep: int = 30
    weeks_to_keep: int = 8
    months_to_keep: int = 6
    day_start_hour: int = 18      # Globex re-open

    days: dict[str, _RangeWindow] = field(default_factory=dict)
    weeks: dict[str, _RangeWindow] = field(default_factory=dict)
    months: dict[str, _RangeWindow] = field(default_factory=dict)
    # RTH = regular trading hours, the 08:00-17:00 ET cash-session range,
    # distinct from the 18:00->17:00 Globex day. Keyed by trading-day label.
    rth: dict[str, _RangeWindow] = field(default_factory=dict)
    _day_order: deque[str] = field(default_factory=deque)
    _week_order: deque[str] = field(default_factory=deque)
    _month_order: deque[str] = field(default_factory=deque)
    _rth_order: deque[str] = field(default_factory=deque)

    def seed_completed(
        self,
        *,
        day: tuple[str, float, float] | None = None,
        week: tuple[str, float, float] | None = None,
        month: tuple[str, float, float] | None = None,
        rth: tuple[str, float, float] | None = None,
    ) -> None:
        """Inject previous-period (label, high, low) windows from a persisted
        snapshot so previous_day/week/month/rth resolve without replaying
        weeks of bars. Call BEFORE replaying any live bars — the seeded
        windows then sit at index -2 once today's window is appended."""
        for arg, store, order in (
            (day, self.days, self._day_order),
            (week, self.weeks, self._week_order),
            (month, self.months, self._month_order),
            (rth, self.rth, self._rth_order),
        ):
            if arg is None:
                continue
            label, high, low = arg
            if label in store:
                continue
            ts = datetime.now(tz=ET)   # metadata only; not used for resolution
            store[label] = _RangeWindow(label=label, start=ts, high=high,
                                        low=low, last_update=ts, completed=True)
            order.append(label)

    def on_bar(self, bar: "Bar") -> None:
        d_lbl = _trading_day_label(bar.timestamp, self.day_start_hour)
        w_lbl = _trading_week_label(bar.timestamp)

        # Day bucket
        if d_lbl not in self.days:
            # New trading day — mark previous day completed.
            if self._day_order:
                prev = self.days[self._day_order[-1]]
                prev.completed = True
            self.days[d_lbl] = _RangeWindow(label=d_lbl, start=bar.timestamp,
                                             high=bar.high, low=bar.low,
                                             last_update=bar.timestamp)
            self._day_order.append(d_lbl)
            while len(self._day_order) > self.days_to_keep:
                drop = self._day_order.popleft()
                self.days.pop(drop, None)
        else:
            w = self.days[d_lbl]
            w.high = max(w.high, bar.high)
            w.low  = min(w.low,  bar.low)
            w.last_update = bar.timestamp

        m_lbl = _trading_month_label(bar.timestamp)
        # Month bucket
        if m_lbl not in self.months:
            if self._month_order:
                prev = self.months[self._month_order[-1]]
                prev.completed = True
            self.months[m_lbl] = _RangeWindow(label=m_lbl, start=bar.timestamp,
                                                high=bar.high, low=bar.low,
                                                last_update=bar.timestamp)
            self._month_order.append(m_lbl)
            while len(self._month_order) > self.months_to_keep:
                drop = self._month_order.popleft()
                self.months.pop(drop, None)
        else:
            mo = self.months[m_lbl]
            mo.high = max(mo.high, bar.high)
            mo.low  = min(mo.low,  bar.low)
            mo.last_update = bar.timestamp

        # Week bucket
        if w_lbl not in self.weeks:
            if self._week_order:
                prev = self.weeks[self._week_order[-1]]
                prev.completed = True
            self.weeks[w_lbl] = _RangeWindow(label=w_lbl, start=bar.timestamp,
                                              high=bar.high, low=bar.low,
                                              last_update=bar.timestamp)
            self._week_order.append(w_lbl)
            while len(self._week_order) > self.weeks_to_keep:
                drop = self._week_order.popleft()
                self.weeks.pop(drop, None)
        else:
            wk = self.weeks[w_lbl]
            wk.high = max(wk.high, bar.high)
            wk.low  = min(wk.low,  bar.low)
            wk.last_update = bar.timestamp

        # RTH bucket — only bars inside the 08:00-17:00 ET cash session.
        if time(8, 0) <= bar.timestamp.astimezone(ET).time() < time(17, 0):
            if d_lbl not in self.rth:
                if self._rth_order:
                    self.rth[self._rth_order[-1]].completed = True
                self.rth[d_lbl] = _RangeWindow(label=d_lbl, start=bar.timestamp,
                                               high=bar.high, low=bar.low,
                                               last_update=bar.timestamp)
                self._rth_order.append(d_lbl)
                while len(self._rth_order) > self.days_to_keep:
                    self.rth.pop(self._rth_order.popleft(), None)
            else:
                r = self.rth[d_lbl]
                r.high = max(r.high, bar.high)
                r.low  = min(r.low,  bar.low)
                r.last_update = bar.timestamp

    # ---- Convenience accessors ------------------------------------------
    @property
    def today(self) -> _RangeWindow | None:
        return self.days.get(self._day_order[-1]) if self._day_order else None

    @property
    def daily_high(self) -> float | None:
        return self.today.high if self.today else None

    @property
    def daily_low(self) -> float | None:
        return self.today.low if self.today else None

    @property
    def previous_day(self) -> _RangeWindow | None:
        if len(self._day_order) < 2:
            return None
        return self.days.get(self._day_order[-2])

    @property
    def pdh(self) -> float | None:
        p = self.previous_day
        return p.high if p else None

    @property
    def pdl(self) -> float | None:
        p = self.previous_day
        return p.low if p else None

    @property
    def this_week(self) -> _RangeWindow | None:
        return self.weeks.get(self._week_order[-1]) if self._week_order else None

    @property
    def previous_week(self) -> _RangeWindow | None:
        if len(self._week_order) < 2:
            return None
        return self.weeks.get(self._week_order[-2])

    @property
    def pwh(self) -> float | None:
        p = self.previous_week
        return p.high if p else None

    @property
    def pwl(self) -> float | None:
        p = self.previous_week
        return p.low if p else None

    @property
    def this_month(self) -> _RangeWindow | None:
        return self.months.get(self._month_order[-1]) if self._month_order else None

    @property
    def previous_month(self) -> _RangeWindow | None:
        if len(self._month_order) < 2:
            return None
        return self.months.get(self._month_order[-2])

    @property
    def pmh(self) -> float | None:
        p = self.previous_month
        return p.high if p else None

    @property
    def pml(self) -> float | None:
        p = self.previous_month
        return p.low if p else None

    # ---- RTH session (08:00-17:00 ET) -----------------------------------
    @property
    def rth_today(self) -> _RangeWindow | None:
        """The current (possibly still-forming) 08:00-17:00 ET range."""
        return self.rth.get(self._rth_order[-1]) if self._rth_order else None

    @property
    def previous_rth(self) -> _RangeWindow | None:
        """The last completed 08:00-17:00 ET range."""
        if len(self._rth_order) < 2:
            return None
        return self.rth.get(self._rth_order[-2])

    @property
    def prth_high(self) -> float | None:
        p = self.previous_rth
        return p.high if p else None

    @property
    def prth_low(self) -> float | None:
        p = self.previous_rth
        return p.low if p else None

    def recent_days(self, n: int = 5) -> list[_RangeWindow]:
        labels = list(self._day_order)[-n:]
        return [self.days[l] for l in labels]

    def recent_weeks(self, n: int = 4) -> list[_RangeWindow]:
        labels = list(self._week_order)[-n:]
        return [self.weeks[l] for l in labels]

    # ---- Swing levels (rolling extremes excluding today/this-week) -----
    def swing_high(self, lookback_days: int = 5) -> float | None:
        """Max high across the last `lookback_days` *completed* trading days
        (excludes today). Captures meaningful structural highs (ICT swing-high)."""
        completed = [self.days[l] for l in self._day_order if self.days[l].completed]
        recent = completed[-lookback_days:]
        return max((w.high for w in recent), default=None)

    def swing_low(self, lookback_days: int = 5) -> float | None:
        completed = [self.days[l] for l in self._day_order if self.days[l].completed]
        recent = completed[-lookback_days:]
        return min((w.low for w in recent), default=None)

    def weekly_swing_high(self, lookback_weeks: int = 4) -> float | None:
        completed = [self.weeks[l] for l in self._week_order if self.weeks[l].completed]
        recent = completed[-lookback_weeks:]
        return max((w.high for w in recent), default=None)

    def weekly_swing_low(self, lookback_weeks: int = 4) -> float | None:
        completed = [self.weeks[l] for l in self._week_order if self.weeks[l].completed]
        recent = completed[-lookback_weeks:]
        return min((w.low for w in recent), default=None)

    def snapshot(self, *, swing_days: int = 5, swing_weeks: int = 4) -> dict:
        return {
            "today_h":  self.daily_high,
            "today_l":  self.daily_low,
            "pdh":      self.pdh,
            "pdl":      self.pdl,
            "pwh":      self.pwh,
            "pwl":      self.pwl,
            "pmh":      self.pmh,
            "pml":      self.pml,
            "this_week_h":  self.this_week.high if self.this_week else None,
            "this_week_l":  self.this_week.low  if self.this_week else None,
            "this_month_h":  self.this_month.high if self.this_month else None,
            "this_month_l":  self.this_month.low  if self.this_month else None,
            "swing_high":  self.swing_high(swing_days),
            "swing_low":   self.swing_low(swing_days),
            "wk_swing_high": self.weekly_swing_high(swing_weeks),
            "wk_swing_low":  self.weekly_swing_low(swing_weeks),
            "_swing_days":  swing_days,
            "_swing_weeks": swing_weeks,
        }
