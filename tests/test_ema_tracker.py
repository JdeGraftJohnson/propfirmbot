"""EMATracker — incremental 9/21/50 EMA + bias logic."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from propfirmbot.indicators.ema import EMATracker
from propfirmbot.strategy.base import Bar

ET = ZoneInfo("America/New_York")


def _bars(closes: list[float]) -> list[Bar]:
    base = datetime(2026, 5, 14, 9, 30, tzinfo=ET)
    return [Bar(timestamp=base + timedelta(minutes=i),
                open=c, high=c, low=c, close=c, volume=1)
            for i, c in enumerate(closes)]


def test_ema_seeds_with_first_close():
    t = EMATracker()
    t.on_bar(_bars([100.0])[0])
    assert t.ema9 == 100.0
    assert t.ema21 == 100.0
    assert t.ema50 == 100.0


def test_ema_converges_to_constant_input():
    t = EMATracker()
    for b in _bars([100.0] * 200):
        t.on_bar(b)
    assert abs(t.ema9 - 100.0) < 1e-9
    assert abs(t.ema21 - 100.0) < 1e-9
    assert abs(t.ema50 - 100.0) < 1e-9


def test_ema_short_responds_faster_than_long():
    """After a step change, the 9-period EMA should move further than the 50."""
    t = EMATracker()
    for b in _bars([100.0] * 100):
        t.on_bar(b)
    # Now step up
    for b in _bars([200.0] * 5):
        t.on_bar(b)
    # 9-period EMA has more weight on recent prices
    assert t.ema9 > t.ema21 > t.ema50
    # 9-period catches up faster than 50-period — gap should be substantial
    assert (t.ema9 - t.ema50) > 30


def test_stack_label_bull_then_bear():
    t = EMATracker()
    # Strong uptrend: rising closes for 80 bars
    for b in _bars(list(range(100, 180))):
        t.on_bar(b)
    assert t.stack == "bull"
    # Now flip with strong downtrend
    for b in _bars(list(range(180, 80, -1))):
        t.on_bar(b)
    assert t.stack == "bear"


def test_stack_unknown_during_warmup():
    t = EMATracker()
    for b in _bars([100.0] * 30):  # < period_long (50)
        t.on_bar(b)
    assert t.stack == "unknown"


def test_short_bias_does_not_require_warmup():
    """short_bias only needs ema9 + ema21 — useful early in the session."""
    t = EMATracker()
    for b in _bars([100.0, 101.0, 102.0]):  # only 3 bars
        t.on_bar(b)
    # Increasing closes → ema9 > ema21 (fastest catches up)
    assert t.short_bias in ("bull", "mixed", "bear")  # not 'unknown'
