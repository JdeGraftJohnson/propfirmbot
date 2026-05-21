"""Tightest-cohort-wins for OrderIntents.

We classify each intent into a 4-tuple cohort, ordered tightest → loosest:

    (strategy_family, instrument, direction, timeframe)
    (strategy_family, instrument, direction)
    (strategy_family, instrument)
    (strategy_family,)

For confluence, only the *family* dimension matters: votes from the same
strategy family are collapsed to one effective vote, regardless of how many
contracts/timeframes triggered. The cross-class bonus (+25% per extra class)
fires when distinct *families* agree on direction.

Strategy family is derived from `Strategy.name` — the name's first underscore
segment is treated as the family (e.g. `bdm_orb` → `bdm`, `mgc_session_reversal`
→ `mgc`). This matches the on-the-ground reality that the 5 MGC strategies are
correlated readings of the same instrument and should not double-count.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..strategy.base import OrderIntent, Side


@dataclass(frozen=True)
class SignalClass:
    family: str
    instrument: str
    side: Side


def family_of(strategy_name: str) -> str:
    return strategy_name.split("_", 1)[0] if strategy_name else "unknown"


def classify(intent: OrderIntent, strategy_name: str) -> SignalClass:
    return SignalClass(
        family=family_of(strategy_name),
        instrument=intent.contract_id,
        side=intent.side,
    )


def tightest_class(classes: list[SignalClass]) -> dict[tuple[str, Side], list[SignalClass]]:
    """Group classes by (family, side). Used by the gate to count distinct
    family-votes per direction and detect cross-instrument same-family stacking.
    """
    grouped: dict[tuple[str, Side], list[SignalClass]] = {}
    for c in classes:
        grouped.setdefault((c.family, c.side), []).append(c)
    return grouped
