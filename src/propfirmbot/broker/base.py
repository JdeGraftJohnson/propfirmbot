"""Abstract broker interface.

The strategy + risk + confluence + execution layers above this package
talk only to the `BrokerClient` Protocol and the neutral dataclasses
below. No vendor-specific payload shape, hub name, JWT scheme, or numeric
enum leaks across this boundary.

To wire a real venue (Interactive Brokers via `ib_insync`, Alpaca,
Tradovate — read each vendor's TOS first), subclass `BrokerClient`
(or implement the Protocol structurally) and translate between these
neutral dataclasses and the vendor SDK.

See `broker/README.md` for adapter guidance and license-clean venue
candidates.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Protocol, runtime_checkable


# ---------------------------------------------------------------------------
# Neutral dataclasses — what crosses the boundary.
# ---------------------------------------------------------------------------


class SideRequest(str, Enum):
    """Order side requested by a strategy (matches strategy.base.Side)."""

    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"


class OrderStatus(str, Enum):
    NEW = "NEW"
    WORKING = "WORKING"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class Account:
    id: int
    name: str
    can_trade: bool = True


@dataclass(frozen=True)
class Contract:
    id: str
    symbol: str
    tick_size: float
    tick_value: float
    description: str = ""


@dataclass(frozen=True)
class BarRecord:
    """Historical OHLCV bar. Same fields as strategy.base.Bar."""

    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int


@dataclass(frozen=True)
class Order:
    """A neutral order request submitted via `BrokerClient.place_order`.

    `stop_loss_ticks` / `take_profit_ticks` are magnitudes (positive
    integers). The adapter is responsible for translating to the vendor's
    bracket-order conventions (sign relative to side, payload nesting).
    """

    account_id: int
    contract_id: str
    side: SideRequest
    qty: int
    order_type: OrderType
    limit_price: float | None = None
    stop_price: float | None = None
    stop_loss_ticks: int | None = None
    take_profit_ticks: int | None = None
    client_tag: str = ""


@dataclass(frozen=True)
class Position:
    account_id: int
    contract_id: str
    qty: int  # signed: positive long, negative short
    average_price: float


@dataclass(frozen=True)
class Fill:
    account_id: int
    contract_id: str
    order_id: int
    side: SideRequest
    qty: int
    price: float
    timestamp: datetime


@dataclass
class PlacedOrder:
    """Result of `place_order` — vendor identifiers wrapped in a neutral shape."""

    order_id: int
    status: OrderStatus = OrderStatus.NEW
    raw: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# BrokerClient Protocol.
# ---------------------------------------------------------------------------


@runtime_checkable
class BrokerClient(Protocol):
    """Minimum interface the execution + backtest layers need from a broker.

    Implementations must be safe to call from the coordinator's bar loop —
    a real adapter typically wraps a thread-pool around its vendor SDK.

    Event streaming (fills, position updates, market bars) is intentionally
    kept out of this Protocol so the abstraction stays REST-shaped; wire
    your vendor's streaming layer separately and push results into the
    coordinator's `on_bar` / fill-handling hooks via the callbacks below.
    """

    # ---- Account discovery + isolation -----------------------------------
    def search_accounts(self, only_active: bool = True) -> list[Account]: ...

    # ---- Contract / market data ------------------------------------------
    def search_contracts(self, search_text: str, live: bool) -> list[Contract]: ...

    def search_contract_by_id(self, contract_id: str) -> Contract | None: ...

    def retrieve_bars(
        self,
        *,
        contract_id: str,
        live: bool,
        start_time: datetime,
        end_time: datetime,
        unit_minutes: int,
        limit: int = 20_000,
        include_partial_bar: bool = False,
    ) -> list[BarRecord]: ...

    # ---- Orders ----------------------------------------------------------
    def place_order(self, order: Order) -> PlacedOrder: ...

    def cancel_order(self, account_id: int, order_id: int) -> None: ...

    def modify_order(
        self,
        *,
        account_id: int,
        order_id: int,
        limit_price: float | None = None,
        stop_price: float | None = None,
        qty: int | None = None,
    ) -> None: ...

    def search_orders(
        self, account_id: int, start: datetime, end: datetime
    ) -> list[dict[str, Any]]: ...

    def search_open_orders(self, account_id: int) -> list[dict[str, Any]]: ...

    # ---- Positions -------------------------------------------------------
    def search_open_positions(self, account_id: int) -> list[Position]: ...

    def close_position(self, account_id: int, contract_id: str) -> None: ...

    def close_position_partial(
        self, account_id: int, contract_id: str, size: int
    ) -> None: ...

    # ---- Stream callbacks (optional) -------------------------------------
    def on_fill(self, handler: Callable[[Fill], None]) -> None: ...

    def on_position_update(self, handler: Callable[[Position], None]) -> None: ...

    def on_bar(
        self, contract_id: str, unit_minutes: int, handler: Callable[[BarRecord], None]
    ) -> None: ...

    # ---- Session ---------------------------------------------------------
    def validate_session(self) -> bool: ...
