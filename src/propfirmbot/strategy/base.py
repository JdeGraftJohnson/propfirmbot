"""Strategy ABC + lightweight value types.

Strategies are pure: they receive market events and return optional
OrderIntents. They never call the REST client directly. The OrderRouter
applies the risk module's veto and submits intents that survive.

The same interface drives backtesting (BacktestRunner iterates historical
bars) and live trading (LiveCandleAggregator pushes bars from the SignalR
market hub).

ICT killzone filter (see docs/strategies/ict_killzones.md): if a strategy
sets `killzone_filter`, any OrderIntent it produces is dropped if the bar's
timestamp falls outside the killzone window. This is enforced in
`Strategy.maybe_emit` — strategies should call that wrapper rather than
returning OrderIntents directly from their hooks if they want the filter.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..indicators.session import SessionWindow


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


@dataclass(frozen=True)
class Bar:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int


@dataclass(frozen=True)
class Quote:
    timestamp: datetime
    bid: float
    ask: float
    last: float


@dataclass(frozen=True)
class OrderIntent:
    """A strategy's request to trade. account_id is enforced by the router."""

    account_id: int
    contract_id: str
    side: Side
    qty: int
    order_type: str            # "MARKET" | "LIMIT" | "STOP"
    limit_price: float | None = None
    stop_price: float | None = None
    stop_loss_price: float | None = None  # informational; risk module uses it
    take_profit_price: float | None = None
    # Native OCO bracket: tick distances from the fill. When set, the router
    # attaches stopLossBracket / takeProfitBracket to the place-order call so
    # the broker carries a real protective stop + target on the position.
    stop_loss_ticks: int | None = None
    take_profit_ticks: int | None = None
    # Per-intent risk overrides (used by the level-reclaim reversal setup):
    #   max_loss_override   — replaces PropFirmRules.max_loss_per_trade for
    #                         THIS intent only (e.g. $500 for a 2-lot PW/PM
    #                         reversal). None → the normal flat cap applies.
    #   exempt_trade_count  — when True the router's RiskVeto neither blocks
    #                         on, nor increments, the 3-trades/session limit.
    #                         DLL / MLL / contract cap still enforced.
    max_loss_override: float | None = None
    exempt_trade_count: bool = False
    note: str = ""


class Strategy(ABC):
    """Subclass and override the event hooks you care about."""

    name: str = "unnamed"
    killzone_filter: SessionWindow | None = None

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:  # noqa: ARG002
        return None

    def on_quote(self, quote: Quote) -> OrderIntent | None:  # noqa: ARG002
        return None

    def on_fill(self, fill: dict) -> None:  # noqa: ARG002
        return None

    @abstractmethod
    def warmup_bars(self) -> int:
        """How many historical bars to seed before generating signals."""

    def maybe_emit(self, intent: OrderIntent | None, ts: datetime) -> OrderIntent | None:
        """Apply the killzone filter. Strategies should pipe entry intents through this."""
        if intent is None or self.killzone_filter is None:
            return intent
        if not self.killzone_filter.contains(ts):
            return None
        return intent
