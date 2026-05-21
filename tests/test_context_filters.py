"""Per-strategy ContextFilter behaviour."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from propfirmbot.confluence.context_filters import (
    ContextFilter, FilterMode, SignalCache, SignalRecord, passes,
)
from propfirmbot.strategy.base import Bar, OrderIntent, Side

ET = ZoneInfo("America/New_York")
NOW = datetime(2026, 5, 14, 9, 50, tzinfo=ET)


def _intent(side: Side, contract: str = "MGCM26") -> OrderIntent:
    return OrderIntent(
        account_id=111, contract_id=contract, side=side, qty=1,
        order_type="MARKET", stop_loss_price=100.0,
        take_profit_price=110.0 if side is Side.BUY else 90.0,
    )


def _bar(ts: datetime, close: float, open_: float | None = None) -> Bar:
    op = open_ if open_ is not None else close
    return Bar(timestamp=ts, open=op, high=close, low=close, close=close, volume=10)


# ---- same_strategy_confluence ---------------------------------------
def test_no_filter_configured_lets_everything_through():
    reg = {"vcp": None}
    ok, reason = passes(_intent(Side.BUY), "vcp", NOW, registry=reg,
                        multi_symbol_bars={}, recent_signals=[])
    assert ok and "no-filter" in reason


def test_same_strategy_confluence_confirmed():
    reg = {"vcp": ContextFilter(frozenset({"MES"}), FilterMode.SAME_STRATEGY_CONFLUENCE, window_min=30)}
    cache = [SignalRecord("vcp", "MES", Side.BUY, NOW - timedelta(minutes=5))]
    ok, reason = passes(_intent(Side.BUY), "vcp", NOW, registry=reg,
                        multi_symbol_bars={}, recent_signals=cache)
    assert ok and "confirmed by MES" in reason


def test_same_strategy_confluence_silent_blocks():
    reg = {"vcp": ContextFilter(frozenset({"MES"}), FilterMode.SAME_STRATEGY_CONFLUENCE, window_min=30)}
    ok, reason = passes(_intent(Side.BUY), "vcp", NOW, registry=reg,
                        multi_symbol_bars={}, recent_signals=[])
    assert not ok and "silent" in reason


def test_same_strategy_confluence_conflicted_blocks():
    reg = {"vcp": ContextFilter(frozenset({"MES"}), FilterMode.SAME_STRATEGY_CONFLUENCE, window_min=30)}
    cache = [SignalRecord("vcp", "MES", Side.SELL, NOW - timedelta(minutes=2))]
    ok, reason = passes(_intent(Side.BUY), "vcp", NOW, registry=reg,
                        multi_symbol_bars={}, recent_signals=cache)
    assert not ok and "conflicted" in reason


def test_outside_window_treated_as_silent():
    reg = {"vcp": ContextFilter(frozenset({"MES"}), FilterMode.SAME_STRATEGY_CONFLUENCE, window_min=30)}
    cache = [SignalRecord("vcp", "MES", Side.BUY, NOW - timedelta(hours=2))]  # too old
    ok, reason = passes(_intent(Side.BUY), "vcp", NOW, registry=reg,
                        multi_symbol_bars={}, recent_signals=cache)
    assert not ok and "silent" in reason


def test_partner_signal_for_different_strategy_ignored():
    reg = {"vcp": ContextFilter(frozenset({"MES"}), FilterMode.SAME_STRATEGY_CONFLUENCE, window_min=30)}
    cache = [SignalRecord("liquidity_sweep", "MES", Side.BUY, NOW)]   # wrong strategy
    ok, _ = passes(_intent(Side.BUY), "vcp", NOW, registry=reg,
                   multi_symbol_bars={}, recent_signals=cache)
    assert not ok


def test_or_semantics_any_partner_can_confirm():
    """{MES, MNQ} as partners — MNQ confirming alone is enough."""
    reg = {"vcp": ContextFilter(frozenset({"MES", "MNQ"}),
                                  FilterMode.SAME_STRATEGY_CONFLUENCE, window_min=30)}
    # Only MNQ has a signal — should still pass (OR semantics)
    cache = [SignalRecord("vcp", "MNQ", Side.BUY, NOW - timedelta(minutes=10))]
    ok, reason = passes(_intent(Side.BUY), "vcp", NOW, registry=reg,
                        multi_symbol_bars={}, recent_signals=cache)
    assert ok
    assert "MNQ" in reason


def test_or_semantics_silent_when_neither_partner_confirms():
    reg = {"vcp": ContextFilter(frozenset({"MES", "MNQ"}),
                                  FilterMode.SAME_STRATEGY_CONFLUENCE, window_min=30)}
    cache = [SignalRecord("vcp", "MCL", Side.BUY, NOW)]   # MCL not in partner set
    ok, reason = passes(_intent(Side.BUY), "vcp", NOW, registry=reg,
                        multi_symbol_bars={}, recent_signals=cache)
    assert not ok
    assert "MES" in reason and "MNQ" in reason   # both partners listed in silent reason


# ---- lead_direction --------------------------------------------------
def test_lead_direction_pass_when_partner_trending_with_intent():
    reg = {"fibonacci": ContextFilter(frozenset({"SIL"}), FilterMode.LEAD_DIRECTION,
                                       lookback_min=15, min_pct_move=0.001)}
    bars = [_bar(NOW - timedelta(minutes=20), 30.0),
            _bar(NOW - timedelta(minutes=15), 30.0),
            _bar(NOW - timedelta(minutes=1),  30.10)]   # +0.33% over 14m
    ok, reason = passes(_intent(Side.BUY), "fibonacci", NOW, registry=reg,
                        multi_symbol_bars={"SIL": bars}, recent_signals=[])
    assert ok and "trending up" in reason


def test_lead_direction_blocks_when_partner_trending_opposite():
    reg = {"fibonacci": ContextFilter(frozenset({"SIL"}), FilterMode.LEAD_DIRECTION,
                                       lookback_min=15, min_pct_move=0.001)}
    bars = [_bar(NOW - timedelta(minutes=20), 30.10),
            _bar(NOW - timedelta(minutes=15), 30.10),
            _bar(NOW - timedelta(minutes=1),  29.90)]   # ~-0.66% — down
    ok, reason = passes(_intent(Side.BUY), "fibonacci", NOW, registry=reg,
                        multi_symbol_bars={"SIL": bars}, recent_signals=[])
    assert not ok
    # Reason should indicate SIL isn't trending up (the wanted direction).
    assert "SIL" in reason and "up" in reason


def test_lead_direction_blocks_when_partner_flat():
    reg = {"fibonacci": ContextFilter(frozenset({"SIL"}), FilterMode.LEAD_DIRECTION,
                                       lookback_min=15, min_pct_move=0.001)}
    bars = [_bar(NOW - timedelta(minutes=20), 30.0),
            _bar(NOW - timedelta(minutes=15), 30.0),
            _bar(NOW - timedelta(minutes=1),  30.0)]
    ok, _ = passes(_intent(Side.BUY), "fibonacci", NOW, registry=reg,
                   multi_symbol_bars={"SIL": bars}, recent_signals=[])
    assert not ok


# ---- SignalCache --------------------------------------------------
def test_signal_cache_expires_old_entries():
    cache = SignalCache(ttl_minutes=10)
    cache.add("vcp", "MES", _intent(Side.BUY), NOW - timedelta(minutes=20))
    cache.add("vcp", "MES", _intent(Side.SELL), NOW - timedelta(minutes=2))
    cache.expire(NOW)
    records = list(cache)
    assert len(records) == 1
    assert records[0].side is Side.SELL
