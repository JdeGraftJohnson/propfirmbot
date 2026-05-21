"""Consolidation-zone tracker.

Ported from the Pine `MGC_Consolidation_Detector` script and used by:
  - mgc_consolidation strategy (3 parallel trackers @ 5/7/10pt)
  - macro_consolidation strategy (3 trackers per CL/NQ/ES/SI symbol)
  - mgc_vcp strategy (one zone tracker + volume direction analysis)

A zone is "active" while every bar's high/low fits inside the running
[zone_lo, zone_hi] band, expanded by `range_pts`. Tier promotions fire when
the zone has held for B/A/S minute thresholds.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import IntEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..strategy.base import Bar


class Tier(IntEnum):
    NONE = 0
    B = 1   # default 15+ min
    A = 2   # default 30+ min
    S = 3   # default 60+ min


@dataclass
class ConsolidationZone:
    high: float
    low: float
    started_at: datetime
    tier: Tier = Tier.NONE
    bars: int = 0


@dataclass
class ConsolidationTracker:
    """Tracks one zone at one range-points threshold."""

    range_pts: float
    tier_b_minutes: int = 15
    tier_a_minutes: int = 30
    tier_s_minutes: int = 60

    zone: ConsolidationZone | None = None
    last_promoted_tier: Tier = Tier.NONE
    history: list[ConsolidationZone] = field(default_factory=list)

    def reset(self) -> None:
        self.zone = None
        self.last_promoted_tier = Tier.NONE

    def _tier_for(self, started_at: datetime, now: datetime) -> Tier:
        elapsed = (now - started_at).total_seconds() / 60.0
        if elapsed >= self.tier_s_minutes:
            return Tier.S
        if elapsed >= self.tier_a_minutes:
            return Tier.A
        if elapsed >= self.tier_b_minutes:
            return Tier.B
        return Tier.NONE

    def on_bar(self, bar: "Bar") -> Tier | None:
        """Returns the new tier if a promotion just happened, else None."""
        if self.zone is None:
            self.zone = ConsolidationZone(
                high=bar.high, low=bar.low, started_at=bar.timestamp, bars=1
            )
            return None

        new_high = max(self.zone.high, bar.high)
        new_low = min(self.zone.low, bar.low)
        if new_high - new_low > self.range_pts:
            # Breakout — archive and reset for a fresh zone starting at this bar.
            self.history.append(self.zone)
            self.zone = ConsolidationZone(
                high=bar.high, low=bar.low, started_at=bar.timestamp, bars=1
            )
            self.last_promoted_tier = Tier.NONE
            return None

        self.zone.high = new_high
        self.zone.low = new_low
        self.zone.bars += 1
        new_tier = self._tier_for(self.zone.started_at, bar.timestamp)
        self.zone.tier = new_tier
        if new_tier > self.last_promoted_tier:
            self.last_promoted_tier = new_tier
            return new_tier
        return None

    def active_tier(self) -> Tier:
        return Tier.NONE if self.zone is None else self.zone.tier
