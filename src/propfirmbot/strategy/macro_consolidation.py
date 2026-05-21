"""CL/NQ/ES/SI Macro Consolidation — context-only stub.

Source: Strategy Scripts (Pine Editor)/CL_NQ_ES_Consolidation.pine

This is a *context* indicator, not a trade trigger. It gives an HTF read on
which of CL / NQ / ES / SI are in S-tier consolidation simultaneously
("Quad S-Tier Confluence" alert). Use as a confluence filter on top of
another strategy: e.g. only take BDM ORB longs when ES is in a bullish
EMA stack and not pinned in a high-tier consolidation.

Pending: integration into other strategies' confluence checks.
"""

from __future__ import annotations

from ..indicators.zones import ConsolidationTracker
from .base import Bar, OrderIntent, Strategy


class MacroConsolidation(Strategy):
    name = "macro_consolidation"

    def __init__(self) -> None:
        # One tracker per (symbol, threshold). Symbols are passed in via
        # multi-feed fan-in once the bot supports it.
        self.trackers: dict[str, list[ConsolidationTracker]] = {}

    def warmup_bars(self) -> int:
        return 100

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        # Read-only context strategy — never emits.
        return None
