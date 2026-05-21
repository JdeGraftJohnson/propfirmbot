"""Verify the ported BDM ORB matches the Pine spec on a hand-crafted day."""

from __future__ import annotations

from datetime import datetime, time
from zoneinfo import ZoneInfo

from propfirmbot.strategy.base import Bar, Side
from propfirmbot.strategy.bdm_orb import BigDaddyMaxORB

ET = ZoneInfo("America/New_York")


def _bar(h: int, m: int, o: float, hi: float, lo: float, c: float) -> Bar:
    ts = datetime(2026, 5, 14, h, m, tzinfo=ET)
    return Bar(timestamp=ts, open=o, high=hi, low=lo, close=c, volume=100)


def test_continuation_long_on_first_close_above_orb():
    s = BigDaddyMaxORB(account_id=111, contract_id="ESM6", qty=2, rr=1.0)
    # 09:30 + 09:35 + 09:40 build the ORB: high=10, low=5
    s.on_bar("5m", _bar(9, 30, 6, 10, 5, 7))
    s.on_bar("5m", _bar(9, 35, 7,  9, 6, 8))
    s.on_bar("5m", _bar(9, 40, 8,  9, 7, 8))
    # 09:50: first close above 10 → continuation long, stop at midpoint 7.5, TP 1R
    intent = s.on_bar("5m", _bar(9, 50, 9, 12, 8, 11))
    assert intent is not None
    assert intent.side is Side.BUY
    assert intent.qty == 2
    assert intent.order_type == "MARKET"
    assert intent.stop_loss_price == 7.5
    assert intent.take_profit_price == 11 + (11 - 7.5)


def test_reversal_after_failed_long():
    s = BigDaddyMaxORB(
        account_id=111, contract_id="ESM6", qty=1, rr=1.0,
        allow_reversal_after_continuation_closed=False,
    )
    # ORB high=10 low=5
    s.on_bar("5m", _bar(9, 30, 6, 10, 5, 7))
    s.on_bar("5m", _bar(9, 40, 7,  9, 6, 8))
    # 09:50: continuation long fires, swing-high tracker starts at 12
    cont = s.on_bar("5m", _bar(9, 50, 9, 12, 8, 11))
    assert cont is not None and cont.side is Side.BUY
    # 09:55: bar still extends swing high to 13
    s.on_bar("5m", _bar(9, 55, 11, 13, 10, 12))
    # 09:59: closes back inside ORB (close=8 ∈ (5,10)) → reversal short,
    # stop at 13, qty = self.qty + flatten_qty (1 long open) = 2
    # (Stay inside NY killzone 07:00–10:00 so the filter doesn't drop it.)
    rev = s.on_bar("5m", _bar(9, 59, 12, 12, 7, 8))
    assert rev is not None
    assert rev.side is Side.SELL
    assert rev.qty == 2
    assert rev.stop_loss_price == 13
    assert rev.take_profit_price == 8 - (13 - 8)


def test_breakout_outside_any_session_window_is_dropped():
    """16:30 NY is between ny_open close (16:00) and futures_open (18:00) →
    neither session matches, so no entry should fire."""
    s = BigDaddyMaxORB(account_id=111, contract_id="ESM6", qty=1)
    s.on_bar("5m", _bar(9, 30, 6, 10, 5, 7))
    s.on_bar("5m", _bar(9, 40, 7,  9, 6, 8))
    intent = s.on_bar("5m", _bar(16, 30, 9, 12, 8, 11))
    assert intent is None


def test_futures_open_session_fires_at_18_15():
    """Second default session: 18:00–18:15 ORB, 18:15–22:00 trade window."""
    from propfirmbot.strategy.base import Side
    s = BigDaddyMaxORB(account_id=111, contract_id="MGCM26", qty=1, rr=3.0)
    # Build futures-open ORB high=10 low=5 at 18:00–18:14
    s.on_bar("1m", _bar(18, 0,  6, 10, 5, 7))
    s.on_bar("1m", _bar(18, 5,  7,  9, 6, 8))
    s.on_bar("1m", _bar(18, 10, 8,  9, 7, 8))
    # 18:30: close above 10 → continuation long; stop at midpoint 7.5
    intent = s.on_bar("1m", _bar(18, 30, 9, 12, 8, 11))
    assert intent is not None
    assert intent.side is Side.BUY
    assert intent.stop_loss_price == 7.5
    # rr=3 → tp = entry + 3 × risk
    assert intent.take_profit_price == 11 + 3 * (11 - 7.5)
    assert "futures_open" in intent.note
