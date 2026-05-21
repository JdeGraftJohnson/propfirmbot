"""Account-isolation audit used at coordinator startup.

Walks every visible account, checks the non-whitelisted ones for open
orders and positions, and raises if any are active. The bot refuses to
start when this fails — protects against the case where you (manually,
through your broker's UI) opened a position on one of the non-whitelisted
accounts and then forgot.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..broker.base import BrokerClient


class AccountIsolationError(Exception):
    """Raised at startup if non-whitelisted accounts have open exposure."""


@dataclass(frozen=True)
class AuditReport:
    whitelisted_id: int
    other_account_count: int
    # (id, name, n_orders, n_positions)
    active_non_whitelisted: list[tuple[int, str, int, int]]


def verify_account_isolation(
    client: BrokerClient, whitelisted_account_id: int
) -> AuditReport:
    if whitelisted_account_id == 0:
        raise AccountIsolationError(
            "whitelisted_account_id is unset; cannot audit."
        )
    accounts = client.search_accounts(only_active=True)
    if not any(a.id == whitelisted_account_id for a in accounts):
        raise AccountIsolationError(
            f"Configured account {whitelisted_account_id} not visible to this client."
        )
    active: list[tuple[int, str, int, int]] = []
    for a in accounts:
        if a.id == whitelisted_account_id:
            continue
        orders = client.search_open_orders(a.id)
        positions = client.search_open_positions(a.id)
        if orders or positions:
            active.append((a.id, a.name, len(orders), len(positions)))
    if active:
        lines = "\n".join(
            f"  - {aid} {name}: {n_o} orders, {n_p} positions"
            for aid, name, n_o, n_p in active
        )
        raise AccountIsolationError(
            f"Non-whitelisted accounts have open exposure — close them first:\n{lines}"
        )
    return AuditReport(
        whitelisted_id=whitelisted_account_id,
        other_account_count=len(accounts) - 1,
        active_non_whitelisted=[],
    )
