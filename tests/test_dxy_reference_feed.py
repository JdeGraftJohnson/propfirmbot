"""Synthetic-DXY aggregator + coordinator reference-feed dispatch."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from propfirmbot.confluence.gate import ConfluenceGate
from propfirmbot.confluence.regime import RegimeSensor
from propfirmbot.execution.coordinator import (
    ExecutionCoordinator, StrategyBinding,
)
from propfirmbot.indicators.synthetic_dxy import SyntheticDxyAggregator
from propfirmbot.risk.prop_firm import PropFirmRisk, PropFirmRules
from propfirmbot.strategy.base import Bar
from propfirmbot.strategy.dxy_orb import DxyConfluenceORB

ET = ZoneInfo("America/New_York")
PRICES = {"EUR": 1.08, "JPY": 0.0068, "GBP": 1.27, "CAD": 0.73, "CHF": 1.12}
SYMS = {f"DXY_{c}": c for c in PRICES}


def _bar(px: float, ts: datetime) -> Bar:
    return Bar(timestamp=ts, open=px, high=px * 1.001, low=px * 0.999,
               close=px, volume=5)


def test_aggregator_completes_only_when_basket_is_full():
    agg = SyntheticDxyAggregator(SYMS)
    ts = datetime(2026, 5, 17, 18, 0, tzinfo=ET)
    syms = list(SYMS)
    for sym in syms[:-1]:
        assert agg.feed(sym, _bar(PRICES[SYMS[sym]], ts)) is None
    dxy = agg.feed(syms[-1], _bar(PRICES[SYMS[syms[-1]]], ts))
    assert dxy is not None
    assert dxy.timestamp == ts
    assert dxy.high >= dxy.low > 0


def test_aggregator_ignores_unknown_symbol():
    agg = SyntheticDxyAggregator(SYMS)
    assert agg.feed("MGC", _bar(3200.0, datetime(2026, 5, 17, 18, 0, tzinfo=ET))) is None


class _NoopRouter:
    allowed_account_id = 111

    def __init__(self) -> None:
        self.risk = PropFirmRisk(rules=PropFirmRules(
            account_label="T", daily_loss_limit=750.0, trailing_max_drawdown=2000.0,
            max_contracts=5, eod_flat_required=False, starting_balance=50_000))
        self.submitted: list = []

    def submit(self, intent, worst_case_loss, high_confluence=False):
        self.submitted.append(intent)
        return {"orderId": 1, "success": True}


def _coordinator():
    router = _NoopRouter()
    strat = DxyConfluenceORB(account_id=111, contract_id="CON.F.US.MGC.M26",
                             timeframe="15m")
    coord = ExecutionCoordinator(
        bindings=[StrategyBinding(strat, "MGC", is_trading=True)],
        gate=ConfluenceGate(), sensor=RegimeSensor(router.risk), router=router,
        tick_value_per_contract=10.0, skip_startup_audit=True,
        primary_symbol="MGC", reference_aggregator=SyntheticDxyAggregator(SYMS),
    )
    return coord, strat


def test_coordinator_folds_fx_bars_into_the_strategy_reference_feed():
    coord, strat = _coordinator()
    ts = datetime(2026, 5, 17, 18, 0, tzinfo=ET)

    # First four legs: incomplete basket — nothing reaches the strategy yet.
    for sym in list(SYMS)[:-1]:
        coord.on_bar(sym, "15m", _bar(PRICES[SYMS[sym]], ts))
    assert ts not in strat._dxy_by_ts

    # Fifth leg completes the basket → a synthetic-DXY bar is dispatched.
    last = list(SYMS)[-1]
    coord.on_bar(last, "15m", _bar(PRICES[SYMS[last]], ts))
    assert ts in strat._dxy_by_ts
    # The 18:00 bar also seeded the strategy's DXY ORB-1 window.
    assert strat._states[strat._state_for(ts).day_label].dxy_orb1 is not None


def test_reference_symbols_never_route_or_pollute_bar_history():
    coord, _strat = _coordinator()
    ts = datetime(2026, 5, 17, 18, 0, tzinfo=ET)
    responses = coord.on_bar("DXY_EUR", "15m", _bar(PRICES["EUR"], ts))
    assert responses == []                       # reference bar never routes
    assert "DXY_EUR" not in coord._bars          # and never enters bar history
