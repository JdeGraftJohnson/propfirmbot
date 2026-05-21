"""Position-sizing: pick contract count from per-trade risk budget."""

from __future__ import annotations

import math


def contracts_for_risk(
    *,
    account_equity: float,
    risk_pct: float,
    stop_distance_price: float,
    tick_size: float,
    tick_value: float,
    max_contracts: int,
) -> int:
    """Risk-parity sizing: max contracts that keep a stop-out within risk_pct of equity.

    risk_pct is a fraction (0.005 == 0.5% per trade).
    Returns 0 if the smallest unit (1 contract) would itself exceed the budget.
    """
    if stop_distance_price <= 0 or tick_size <= 0 or tick_value <= 0:
        return 0
    risk_budget = account_equity * risk_pct
    ticks = stop_distance_price / tick_size
    loss_per_contract = ticks * tick_value
    if loss_per_contract <= 0:
        return 0
    raw = math.floor(risk_budget / loss_per_contract)
    return max(0, min(raw, max_contracts))
