"""side_stack_whitelist mode for the LevelFilter EMA layer."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from propfirmbot.confluence.level_filters import LevelFilter, passes
from propfirmbot.indicators.ema import EMATracker
from propfirmbot.indicators.levels import LevelTracker
from propfirmbot.strategy.base import Bar, OrderIntent, Side

ET = ZoneInfo("America/New_York")


def _build_ema_with_stack(stack: str) -> EMATracker:
    """Return a warmed EMATracker whose stack property == requested label."""
    t = EMATracker()
    base = datetime(2026, 5, 14, 9, 30, tzinfo=ET)
    if stack == "bull":
        closes = list(range(100, 250))   # 150 bars rising
    elif stack == "bear":
        closes = list(range(250, 100, -1))
    else:  # mixed: rise to 200, then 5 bars at 180 → e9 < e21 but e21 > e50
        closes = list(range(100, 200)) + [180] * 5
    for i, c in enumerate(closes):
        t.on_bar(Bar(timestamp=base + timedelta(minutes=i),
                      open=c, high=c, low=c, close=c, volume=1))
    assert t.stack == stack, f"setup mismatch: got {t.stack}"
    return t


def _seed_levels() -> LevelTracker:
    t = LevelTracker()
    t.on_bar(Bar(timestamp=datetime(2026, 5, 5, 19, 0, tzinfo=ET),
                  open=80, high=130, low=50, close=100, volume=1))
    t.on_bar(Bar(timestamp=datetime(2026, 5, 13, 19, 0, tzinfo=ET),
                  open=80, high=100, low=80, close=90, volume=1))
    t.on_bar(Bar(timestamp=datetime(2026, 5, 14, 19, 0, tzinfo=ET),
                  open=90, high=95, low=85, close=92, volume=1))
    return t


def _intent(entry: float, side: Side = Side.BUY) -> OrderIntent:
    return OrderIntent(
        account_id=111, contract_id="MGCM26", side=side, qty=1,
        order_type="MARKET", limit_price=entry,
        stop_loss_price=entry - 5, take_profit_price=entry + 15,
    )


def test_whitelist_passes_when_tag_matches():
    levels = _seed_levels()
    ema = _build_ema_with_stack("bull")
    reg = {"vcp": LevelFilter(
        frozenset({"mid_range"}),
        ema_alignment="side_stack_whitelist",
        ema_whitelist=frozenset({"BUY+bull"}),
    )}
    ok, reason = passes(_intent(91.0, Side.BUY), "vcp", levels, registry=reg, ema=ema)
    assert ok, reason
    assert "BUY+bull" in reason


def test_whitelist_blocks_when_tag_missing():
    levels = _seed_levels()
    ema = _build_ema_with_stack("bear")
    reg = {"vcp": LevelFilter(
        frozenset({"mid_range"}),
        ema_alignment="side_stack_whitelist",
        ema_whitelist=frozenset({"BUY+bull"}),
    )}
    # BUY into bear stack — tag would be "BUY+bear", not in whitelist
    ok, reason = passes(_intent(91.0, Side.BUY), "vcp", levels, registry=reg, ema=ema)
    assert not ok
    assert "BUY+bear" in reason and "not in" in reason


def test_whitelist_with_multiple_tags_allows_each():
    levels = _seed_levels()
    reg = {"bdm_orb": LevelFilter(
        frozenset({"mid_range"}),
        ema_alignment="side_stack_whitelist",
        ema_whitelist=frozenset({"BUY+bear", "SELL+mixed"}),
    )}
    # BUY+bear is in whitelist
    ema_bear = _build_ema_with_stack("bear")
    ok, _ = passes(_intent(91.0, Side.BUY), "bdm_orb", levels, registry=reg, ema=ema_bear)
    assert ok
    # SELL+mixed is in whitelist
    ema_mixed = _build_ema_with_stack("mixed")
    ok, _ = passes(_intent(91.0, Side.SELL), "bdm_orb", levels, registry=reg, ema=ema_mixed)
    assert ok
    # BUY+mixed is NOT in whitelist
    ok, reason = passes(_intent(91.0, Side.BUY), "bdm_orb", levels, registry=reg, ema=ema_mixed)
    assert not ok
    assert "BUY+mixed" in reason


def test_empty_whitelist_is_no_op():
    """An ema_alignment of side_stack_whitelist with empty whitelist allows all."""
    levels = _seed_levels()
    ema = _build_ema_with_stack("bear")
    reg = {"vcp": LevelFilter(
        frozenset({"mid_range"}),
        ema_alignment="side_stack_whitelist",
        # empty whitelist — should be no-op
    )}
    ok, reason = passes(_intent(91.0, Side.BUY), "vcp", levels, registry=reg, ema=ema)
    assert ok
    assert "no-op" in reason


def _stub_unused_test_marker():
    pass


def test_default_registry_does_not_use_whitelist():
    """Verify defaults stay empty until explicitly promoted from live data."""
    from propfirmbot.confluence.level_filters import DEFAULT_LEVEL_REGISTRY
    for sname, f in DEFAULT_LEVEL_REGISTRY.items():
        assert f.ema_alignment is None or f.ema_alignment != "side_stack_whitelist", (
            f"{sname} has whitelist set in defaults — should be empty until live-data backed"
        )
        assert len(f.ema_whitelist) == 0
