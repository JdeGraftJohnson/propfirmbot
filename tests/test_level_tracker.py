"""LevelTracker — Globex-aligned daily/weekly highs and lows."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from propfirmbot.indicators.levels import LevelTracker
from propfirmbot.strategy.base import Bar

ET = ZoneInfo("America/New_York")


def _bar(y, m, d, hh, mm, hi, lo, c=None, o=None) -> Bar:
    ts = datetime(y, m, d, hh, mm, tzinfo=ET)
    return Bar(timestamp=ts, open=o or lo, high=hi, low=lo, close=c or hi, volume=10)


def test_day_boundary_at_18_00_ny():
    """Bar at 17:59 ET belongs to today; 18:00 ET belongs to tomorrow's day bucket."""
    t = LevelTracker()
    t.on_bar(_bar(2026, 5, 12, 17, 59, hi=10, lo=5))   # belongs to 2026-05-12
    t.on_bar(_bar(2026, 5, 12, 18, 0,  hi=12, lo=8))   # belongs to 2026-05-13
    assert "2026-05-12" in t.days
    assert "2026-05-13" in t.days
    assert t.days["2026-05-12"].high == 10
    assert t.days["2026-05-13"].high == 12


def test_pdh_pdl_after_one_full_day_close():
    t = LevelTracker()
    # Day 1 (Tue): build a range
    for hh in range(18, 24):
        t.on_bar(_bar(2026, 5, 12, hh, 0, hi=100 + hh, lo=80))   # day = 2026-05-13
    for hh in (0, 6, 12, 16):
        t.on_bar(_bar(2026, 5, 13, hh, 0, hi=130, lo=70))         # still day = 2026-05-13
    # Day 2 (Wed) opens at 18:00 ET on May 13
    t.on_bar(_bar(2026, 5, 13, 18, 0, hi=140, lo=120))            # day = 2026-05-14
    # PDH should now be the prior day's tracked high (range hit during 2026-05-13)
    assert t.pdh == 130
    assert t.pdl == 70
    assert t.daily_high == 140
    assert t.daily_low  == 120


def test_week_boundary_isolates_friday_close_to_sunday_open():
    """Friday-close (16:00 ET) and Sunday-open (18:00 ET) belong to different
    trading weeks, even though they are only ~50 hours apart."""
    t = LevelTracker()
    # Friday May 8 2026 — bars before 18:00 ET → labeled day = 2026-05-08 → ISO week of Fri
    t.on_bar(_bar(2026, 5, 8, 15, 0, hi=200, lo=180))
    # Sunday May 10 2026 18:00 ET → labeled day = 2026-05-11 (Mon) → next ISO week
    t.on_bar(_bar(2026, 5, 10, 18, 0, hi=210, lo=190))
    assert len(t._week_order) == 2
    # Two distinct week buckets — Friday's high (200) is in the previous week.
    assert t.previous_week is not None
    assert t.previous_week.high == 200
    assert t.this_week.high == 210


def test_history_buffers_cap():
    t = LevelTracker(days_to_keep=3, weeks_to_keep=2)
    base = datetime(2026, 5, 1, 19, 0, tzinfo=ET)  # 19:00 → next-day label
    for i in range(10):
        ts = base + timedelta(days=i)
        t.on_bar(Bar(timestamp=ts, open=100, high=100 + i, low=90 - i, close=100, volume=1))
    assert len(t.days) == 3
    assert len(t.weeks) <= 2


def test_snapshot_returns_all_levels():
    t = LevelTracker()
    t.on_bar(_bar(2026, 5, 12, 19, 0, hi=100, lo=90))     # day 2026-05-13
    t.on_bar(_bar(2026, 5, 13, 19, 0, hi=110, lo=95))     # day 2026-05-14
    snap = t.snapshot()
    assert snap["pdh"] == 100
    assert snap["pdl"] == 90
    assert snap["today_h"] == 110
    assert snap["today_l"] == 95


def test_pmh_pml_after_full_month_close():
    t = LevelTracker()
    # April 2026 — a few bars during the month
    t.on_bar(_bar(2026, 4, 5, 19, 0, hi=100, lo=80))   # day = Apr 6, month = 2026-04
    t.on_bar(_bar(2026, 4, 15, 12, 0, hi=120, lo=85))  # month = 2026-04
    t.on_bar(_bar(2026, 4, 28, 12, 0, hi=110, lo=70))  # month = 2026-04
    # May bar — closes April; April becomes "previous_month"
    t.on_bar(_bar(2026, 5, 1, 12, 0, hi=130, lo=95))
    assert t.pmh == 120
    assert t.pml == 70
    assert t.this_month.high == 130
    assert t.this_month.low == 95


def test_swing_high_low_excludes_today_and_finds_extremes():
    t = LevelTracker()
    # Build 5 completed days + today (incomplete).
    # Days populated as: hi/lo per day, with day 3 having the lowest low.
    daily_hl = [(100, 90), (105, 92), (102, 75), (108, 88), (107, 89)]
    base_y, base_m, base_d = 2026, 5, 1
    from datetime import date, timedelta
    base = date(base_y, base_m, base_d)
    for i, (hi, lo) in enumerate(daily_hl):
        # 19:00 ET on day → trading_day_label = next day
        ts_day = base + timedelta(days=i)
        t.on_bar(_bar(ts_day.year, ts_day.month, ts_day.day, 19, 0, hi=hi, lo=lo))
    # Today (incomplete) — should NOT contribute to swing
    last_day = base + timedelta(days=len(daily_hl))
    t.on_bar(_bar(last_day.year, last_day.month, last_day.day, 19, 0, hi=999, lo=1))

    # 5 completed days exist; swing over last 5 should ignore today's hi=999/lo=1
    assert t.swing_high(5) == 108
    assert t.swing_low(5)  == 75
