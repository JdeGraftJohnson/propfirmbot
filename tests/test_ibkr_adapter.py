"""Unit tests for the IBKR reference adapter.

These tests exercise the *translation layer* only — they never open a
socket to TWS / IB Gateway. The whole module is skipped if `ib_insync`
is not installed, since none of the public API can be constructed
without it.

Integration tests against a live TWS belong in `tests/integration/` and
are out of scope for CI.
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone

import pytest

ib_insync = pytest.importorskip("ib_insync")

from propfirmbot.broker import base as broker_base  # noqa: E402
from propfirmbot.broker import ibkr_adapter as ibkr_mod  # noqa: E402
from propfirmbot.broker.base import (  # noqa: E402
    BrokerClient,
    Order,
    OrderStatus,
    OrderType,
    SideRequest,
)
from propfirmbot.broker.ibkr_adapter import (  # noqa: E402
    IBKRAdapter,
    _bar_size_string,
    _duration_string,
    _hash_account_str,
    _map_status,
    _side_to_action,
)


# ---------------------------------------------------------------------------
# Pure helper tests — no IBKRAdapter instance required.
# ---------------------------------------------------------------------------


def test_hash_account_str_deterministic():
    a = _hash_account_str("DU1234567")
    b = _hash_account_str("DU1234567")
    c = _hash_account_str("DU9999999")
    assert a == b
    assert a != c
    assert 0 <= a < 2**32


def test_bar_size_mapping_basic():
    assert _bar_size_string(1) == "1 min"
    assert _bar_size_string(5) == "5 mins"
    assert _bar_size_string(15) == "15 mins"
    assert _bar_size_string(60) == "1 hour"
    assert _bar_size_string(1440) == "1 day"


def test_bar_size_mapping_unsupported_raises():
    with pytest.raises(ValueError):
        _bar_size_string(7)


def test_duration_string_seconds_range():
    start = datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc)
    end = start + timedelta(seconds=3600)
    assert _duration_string(start, end) == "3600 S"


def test_duration_string_days_range():
    start = datetime(2026, 5, 1, tzinfo=timezone.utc)
    end = start + timedelta(days=7)
    assert _duration_string(start, end) == "7 D"


def test_duration_string_weeks_range():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    end = start + timedelta(days=60)  # > 30 days
    s = _duration_string(start, end)
    assert s.endswith(" W")


def test_duration_string_year_range():
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    end = start + timedelta(days=400)
    s = _duration_string(start, end)
    assert s.endswith(" Y")


def test_status_mapping():
    assert _map_status("Filled") == OrderStatus.FILLED
    assert _map_status("Submitted") == OrderStatus.WORKING
    assert _map_status("Cancelled") == OrderStatus.CANCELLED
    assert _map_status("Inactive") == OrderStatus.REJECTED
    assert _map_status("totally-unknown-status") == OrderStatus.NEW


def test_side_to_action():
    assert _side_to_action(SideRequest.BUY) == "BUY"
    assert _side_to_action(SideRequest.SELL) == "SELL"


# ---------------------------------------------------------------------------
# Adapter construction + account-id translation (no socket).
# ---------------------------------------------------------------------------


def _make_adapter() -> IBKRAdapter:
    """Build an adapter without connecting (no live TWS required)."""
    return IBKRAdapter(host="127.0.0.1", port=7497, client_id=99,
                       account_id="DU1234567", paper=True, connect=False)


def test_adapter_satisfies_broker_protocol():
    a = _make_adapter()
    # @runtime_checkable Protocol: structural check.
    assert isinstance(a, BrokerClient)


def test_adapter_account_translation_roundtrip():
    a = _make_adapter()
    aid = a._register_account("DU1234567")
    assert a._int_to_ib[aid] == "DU1234567"
    assert a._ib_to_int["DU1234567"] == aid
    # Re-registering returns the same id.
    assert a._register_account("DU1234567") == aid
    # And the reverse lookup is the inverse.
    assert a._int_to_ib_account(aid) == "DU1234567"


def test_adapter_account_translation_unknown_raises():
    a = _make_adapter()
    with pytest.raises(ValueError):
        a._int_to_ib_account(123456)


def test_adapter_to_ib_order_market():
    a = _make_adapter()
    order = Order(
        account_id=1, contract_id="123", side=SideRequest.BUY,
        qty=2, order_type=OrderType.MARKET,
    )
    ib_order = a._to_ib_order(order)
    assert isinstance(ib_order, ib_insync.MarketOrder)
    assert ib_order.action == "BUY"
    assert ib_order.totalQuantity == 2


def test_adapter_to_ib_order_limit():
    a = _make_adapter()
    order = Order(
        account_id=1, contract_id="123", side=SideRequest.SELL,
        qty=3, order_type=OrderType.LIMIT, limit_price=2050.5,
    )
    ib_order = a._to_ib_order(order)
    assert isinstance(ib_order, ib_insync.LimitOrder)
    assert ib_order.action == "SELL"
    assert ib_order.totalQuantity == 3
    assert ib_order.lmtPrice == 2050.5


def test_adapter_to_ib_order_stop():
    a = _make_adapter()
    order = Order(
        account_id=1, contract_id="123", side=SideRequest.SELL,
        qty=1, order_type=OrderType.STOP, stop_price=1999.0,
    )
    ib_order = a._to_ib_order(order)
    assert isinstance(ib_order, ib_insync.StopOrder)
    assert ib_order.auxPrice == 1999.0


def test_adapter_to_ib_order_limit_requires_price():
    a = _make_adapter()
    order = Order(
        account_id=1, contract_id="123", side=SideRequest.BUY,
        qty=1, order_type=OrderType.LIMIT, limit_price=None,
    )
    with pytest.raises(ValueError):
        a._to_ib_order(order)


def test_adapter_validate_session_when_disconnected():
    a = _make_adapter()
    assert a.validate_session() is False


# ---------------------------------------------------------------------------
# Import-error path: simulate ib_insync being absent.
# ---------------------------------------------------------------------------


def test_missing_ib_insync_raises_friendly_import_error(monkeypatch):
    """If `import ib_insync` fails, IBKRAdapter() raises a helpful ImportError."""

    real_import = __builtins__["__import__"] if isinstance(__builtins__, dict) \
        else __builtins__.__import__

    def fake_import(name, *args, **kwargs):
        if name == "ib_insync" or name.startswith("ib_insync."):
            raise ImportError(f"No module named {name!r}")
        return real_import(name, *args, **kwargs)

    # Force `_require_ib_insync` to re-import (we drop any cached module).
    monkeypatch.delitem(sys.modules, "ib_insync", raising=False)
    monkeypatch.setattr("builtins.__import__", fake_import)

    with pytest.raises(ImportError) as excinfo:
        ibkr_mod._require_ib_insync()

    msg = str(excinfo.value)
    assert "ib_insync" in msg
    assert "propfirmbot[ibkr]" in msg
