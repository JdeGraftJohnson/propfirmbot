"""Broker abstraction layer.

Everything above this package (strategy, indicators, risk, confluence,
execution coordinator, audit, state) is broker-agnostic. This package
declares the abstract `BrokerClient` interface plus neutral dataclasses
(Order, Position, Fill, BarRecord, Account, Contract). Implementers wire
their venue SDK against `BrokerClient` and feed a concrete instance into
the execution layer.

See `broker/README.md` for adapter guidance.
"""

from .base import (
    Account,
    BarRecord,
    BrokerClient,
    Contract,
    Fill,
    Order,
    OrderStatus,
    OrderType,
    Position,
    SideRequest,
)
from .stub_adapter import StubBrokerClient

__all__ = [
    "Account",
    "BarRecord",
    "BrokerClient",
    "Contract",
    "Fill",
    "Order",
    "OrderStatus",
    "OrderType",
    "Position",
    "SideRequest",
    "StubBrokerClient",
]
