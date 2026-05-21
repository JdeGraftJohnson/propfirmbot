"""Coordinator's dropped_intents audit log."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from propfirmbot.confluence.context_filters import (
    ContextFilter, FilterMode,
)
from propfirmbot.confluence.gate import ConfluenceGate
from propfirmbot.execution.coordinator import (
    ExecutionCoordinator, StrategyBinding,
)
from propfirmbot.risk.prop_firm import PropFirmRisk, PropFirmRules
from propfirmbot.strategy.base import Bar, OrderIntent, Side, Strategy

ET = ZoneInfo("America/New_York")


class _AlwaysBuy(Strategy):
    name = "mgc_vcp"   # picked because DEFAULT_REGISTRY has an mgc_vcp ContextFilter

    def warmup_bars(self) -> int: return 0

    def on_bar(self, timeframe, bar):
        return OrderIntent(
            account_id=111, contract_id="MGCM26", side=Side.BUY, qty=1,
            order_type="MARKET", limit_price=bar.close,
            stop_loss_price=bar.close - 5, take_profit_price=bar.close + 15,
        )


class _NoopRouter:
    def __init__(self):
        self.allowed_account_id = 111
        self.risk = PropFirmRisk(rules=PropFirmRules(
            account_label="t", daily_loss_limit=10_000, trailing_max_drawdown=10_000,
            max_contracts=10, eod_flat_required=False, starting_balance=50_000,
            max_loss_per_trade=10_000, max_loss_per_trade_high_conf=10_000,
        ))
    def submit(self, intent, worst_case_loss, high_confluence=False):
        self.risk.check_order(net_position_after=intent.qty, worst_case_loss=worst_case_loss,
                              high_confluence=high_confluence)
        return {"orderId": 1, "success": True}


def test_context_filter_drop_is_recorded():
    """vcp on MGC needs MES same-direction within ±30min. With nothing in cache,
    ContextFilter blocks → coordinator should record the drop."""
    from propfirmbot.confluence.regime import RegimeSensor
    sensor = RegimeSensor(_NoopRouter().risk)
    gate = ConfluenceGate()
    router = _NoopRouter()
    coord = ExecutionCoordinator(
        bindings=[StrategyBinding(_AlwaysBuy(), "MGC", is_trading=True)],
        gate=gate, sensor=sensor, router=router,
        tick_value_per_contract=10.0,
        skip_startup_audit=True, primary_symbol="MGC",
    )
    bar = Bar(timestamp=datetime(2026, 5, 14, 9, 50, tzinfo=ET),
              open=100, high=105, low=98, close=103, volume=1)
    coord.on_bar("MGC", "1m", bar)

    assert len(coord.dropped_intents) >= 1
    last = coord.dropped_intents[-1]
    assert last["asset"] == "MGC"
    assert last["strategy"] == "mgc_vcp"
    assert last["layer"] == "context_filter"
    assert "MES" in last["reason"] or "silent" in last["reason"]
    assert last["side"] == "BUY"


def test_dropped_log_is_bounded_to_5000():
    from propfirmbot.confluence.regime import RegimeSensor
    sensor = RegimeSensor(_NoopRouter().risk)
    gate = ConfluenceGate()
    router = _NoopRouter()
    coord = ExecutionCoordinator(
        bindings=[StrategyBinding(_AlwaysBuy(), "MGC", is_trading=True)],
        gate=gate, sensor=sensor, router=router,
        tick_value_per_contract=10.0,
        skip_startup_audit=True, primary_symbol="MGC",
    )
    base = datetime(2026, 5, 14, 9, 50, tzinfo=ET)
    for i in range(5050):
        bar = Bar(timestamp=base + timedelta(seconds=i),
                  open=100, high=105, low=98, close=103, volume=1)
        coord.on_bar("MGC", "1m", bar)
    assert len(coord.dropped_intents) == 5000
