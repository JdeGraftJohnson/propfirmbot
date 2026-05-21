"""Streaming-rate primitives.

Substrate (S) — market readiness  ∈ [0, 1]   (higher = more capacity to absorb a trade)
Inhibitor (I) — risk friction     ∈ [0, 1]   (higher = more reasons to stand down)
k_eff         — confluence floor  ≥ 0        (per-killzone baseline; 0 = gate closed)

Generation rate = k_eff · S · E / (1 + I), where E is the per-strategy enzyme
strength (1.0 per agreeing distinct signal-class, capped at 3 — see plan).
The gate fires when generation_rate ≥ 1.0.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Substrate:
    value: float           # [0, 1]
    atr_percentile: float  # diagnostic only
    note: str = ""


@dataclass(frozen=True)
class Inhibitor:
    """Risk-side multiplicative damper. DLL and MLL pressure compound, never sum.

    News windows and outside-killzone are *not* part of the inhibitor — they
    are hard gates that the RegimeSensor expresses by setting k_eff = 0.
    Mixing them in caused 3 agreeing families to override a news block.
    """

    dll_pressure: float       # [0, 1]: realised+open loss as fraction of DLL
    mll_pressure: float       # [0, 1]: drawdown vs trailing MLL
    note: str = ""

    @property
    def value(self) -> float:
        compounded = 1.0 - (1.0 - self.dll_pressure) * (1.0 - self.mll_pressure)
        return min(0.99, max(0.0, compounded))


@dataclass(frozen=True)
class Regime:
    """Snapshot returned by RegimeSensor at decision time."""

    substrate: Substrate
    inhibitor: Inhibitor
    k_eff: float
    killzone_name: str | None
