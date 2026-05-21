"""Risk-checked order router.

Linchpin of portfolio protection: every OrderIntent is asserted against
the single configured trading account. There is no path that lets a
strategy target a different account.

The router speaks the neutral `BrokerClient` interface from
`propfirmbot.broker.base`. Vendor-specific payload shape (numeric side
enums, bracket-tick sign conventions, etc.) lives entirely inside the
concrete adapter that implements `BrokerClient`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..broker.base import Order as BrokerOrder
from ..broker.base import OrderType, SideRequest
from ..risk.prop_firm import PropFirmRisk
from ..strategy.base import OrderIntent, Side

if TYPE_CHECKING:
    from ..broker.base import BrokerClient, PlacedOrder


class WrongAccountError(Exception):
    """Raised when an OrderIntent targets an account other than the whitelisted one."""


_SIDE_MAP = {Side.BUY: SideRequest.BUY, Side.SELL: SideRequest.SELL}
_TYPE_MAP = {
    "MARKET": OrderType.MARKET,
    "LIMIT": OrderType.LIMIT,
    "STOP": OrderType.STOP,
}


class OrderRouter:
    """Submits OrderIntents to a `BrokerClient` after running the risk veto.

    The whitelisted account id is passed explicitly at construction. The
    upstream wiring code (your live runner) is responsible for sourcing
    it from wherever your deployment stores it — a config file, a secret
    store, or an env var. This package no longer assumes any particular
    config shape.
    """

    def __init__(
        self,
        client: "BrokerClient",
        risk: PropFirmRisk,
        *,
        allowed_account_id: int,
        net_position: int = 0,
    ) -> None:
        if allowed_account_id == 0:
            raise WrongAccountError(
                "allowed_account_id is unset (=0). Refusing to construct an "
                "OrderRouter that could match any account. Pass the integer "
                "account id of the single account this bot is permitted to "
                "trade on."
            )
        self.client = client
        self.risk = risk
        self.net_position = net_position
        self.allowed_account_id = allowed_account_id

    def submit(
        self,
        intent: OrderIntent,
        worst_case_loss: float,
        high_confluence: bool = False,
    ) -> "PlacedOrder":
        if intent.account_id != self.allowed_account_id:
            raise WrongAccountError(
                f"intent targets account {intent.account_id} but bot is "
                f"whitelisted to {self.allowed_account_id}"
            )

        delta = intent.qty if intent.side is Side.BUY else -intent.qty
        net_after = self.net_position + delta
        # Risk veto BEFORE any network call. Fails closed. Per-intent
        # overrides (level-reclaim reversal): max_loss_override raises the
        # per-trade cap; exempt_trade_count skips the 3-trades/session
        # throttle.
        self.risk.check_order(
            net_position_after=net_after,
            worst_case_loss=worst_case_loss,
            high_confluence=high_confluence,
            max_loss_override=intent.max_loss_override,
            exempt_trade_count=intent.exempt_trade_count,
        )

        order = BrokerOrder(
            account_id=intent.account_id,
            contract_id=intent.contract_id,
            side=_SIDE_MAP[intent.side],
            qty=intent.qty,
            order_type=_TYPE_MAP[intent.order_type],
            limit_price=intent.limit_price,
            stop_price=intent.stop_price,
            stop_loss_ticks=(
                abs(int(intent.stop_loss_ticks))
                if intent.stop_loss_ticks
                else None
            ),
            take_profit_ticks=(
                abs(int(intent.take_profit_ticks))
                if intent.take_profit_ticks
                else None
            ),
            client_tag=intent.note,
        )
        return self.client.place_order(order)
