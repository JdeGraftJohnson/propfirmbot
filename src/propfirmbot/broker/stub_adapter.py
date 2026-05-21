"""Stub `BrokerClient` — raises NotImplementedError on every wire call.

Use this where the execution or backtest layer needs a typed broker
object but no real wire connectivity is required (e.g. unit tests with
mocked methods, or backtests running entirely off a local bar cache).

To run the bot against a real venue, implement a concrete adapter against
your broker SDK. See `broker/README.md` for guidance on license-clean
venue choices (Interactive Brokers via `ib_insync`, Alpaca, etc.) and the
exact method contracts.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

from .base import (
    Account,
    BarRecord,
    BrokerClient,
    Contract,
    Fill,
    Order,
    PlacedOrder,
    Position,
)


def _stub(name: str) -> NotImplementedError:
    return NotImplementedError(
        f"StubBrokerClient.{name}() is not implemented. "
        "Wire a concrete BrokerClient adapter against your broker SDK; "
        "see src/propfirmbot/broker/README.md."
    )


class StubBrokerClient(BrokerClient):
    """Inert broker. Every method raises until you replace it."""

    def search_accounts(self, only_active: bool = True) -> list[Account]:
        raise _stub("search_accounts")

    def search_contracts(self, search_text: str, live: bool) -> list[Contract]:
        raise _stub("search_contracts")

    def search_contract_by_id(self, contract_id: str) -> Contract | None:
        raise _stub("search_contract_by_id")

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
    ) -> list[BarRecord]:
        raise _stub("retrieve_bars")

    def place_order(self, order: Order) -> PlacedOrder:
        raise _stub("place_order")

    def cancel_order(self, account_id: int, order_id: int) -> None:
        raise _stub("cancel_order")

    def modify_order(
        self,
        *,
        account_id: int,
        order_id: int,
        limit_price: float | None = None,
        stop_price: float | None = None,
        qty: int | None = None,
    ) -> None:
        raise _stub("modify_order")

    def search_orders(
        self, account_id: int, start: datetime, end: datetime
    ) -> list[dict[str, Any]]:
        raise _stub("search_orders")

    def search_open_orders(self, account_id: int) -> list[dict[str, Any]]:
        raise _stub("search_open_orders")

    def search_open_positions(self, account_id: int) -> list[Position]:
        raise _stub("search_open_positions")

    def close_position(self, account_id: int, contract_id: str) -> None:
        raise _stub("close_position")

    def close_position_partial(
        self, account_id: int, contract_id: str, size: int
    ) -> None:
        raise _stub("close_position_partial")

    def on_fill(self, handler: Callable[[Fill], None]) -> None:
        raise _stub("on_fill")

    def on_position_update(self, handler: Callable[[Position], None]) -> None:
        raise _stub("on_position_update")

    def on_bar(
        self, contract_id: str, unit_minutes: int, handler: Callable[[BarRecord], None]
    ) -> None:
        raise _stub("on_bar")

    def validate_session(self) -> bool:
        raise _stub("validate_session")
