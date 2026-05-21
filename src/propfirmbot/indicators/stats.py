"""Statistical helpers shared by the MGC probability strategies.

Ported once from the Pine `MGC_Fibonacci_Probability` script (the canonical
source) and re-used by Session Reversal, Liquidity Sweep, and VCP. Critical
values are large-sample z approximations — for n < 10 the displayed
confidence is slightly liberal, treat as indicative.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from enum import Enum

# Large-sample one-tailed z critical values
Z_P10 = 1.282
Z_P05 = 1.645
Z_95CI = 1.96


class ConfidenceLabel(str, Enum):
    HIGH = "HIGH ★"      # both t and binomial significant at p<0.05
    MED = "MED ◆"        # at least one significant at p<0.05
    TREND = "TREND"      # at least one borderline at p<0.10
    LOW = "LOW"
    INSUFF = "INSUFF"


def t_statistic(returns: Sequence[float]) -> float:
    """One-sample t-stat under H0: mean = 0 (one-tailed, alt: mean > 0)."""
    n = len(returns)
    if n < 3:
        return 0.0
    mean = sum(returns) / n
    var = sum((r - mean) ** 2 for r in returns) / max(1, n - 1)
    sd = math.sqrt(max(0.0, var))
    if sd <= 0:
        return 0.0
    return mean / (sd / math.sqrt(n))


def binomial_z(wins: int, total: int) -> float:
    """Binomial z-score under H0: p = 0.5 (one-tailed, alt: p > 0.5).

    Returns 0 when total < 5 (too few observations to test).
    """
    if total < 5:
        return 0.0
    se = math.sqrt(0.25 / total)
    if se <= 0:
        return 0.0
    return (wins / total - 0.5) / se


def wilson_ci(wins: int, total: int) -> tuple[float, float]:
    """Wilson Score 95% CI on the win-rate proportion. Returns (lo%, hi%)."""
    if total < 2:
        return (0.0, 100.0)
    z2 = Z_95CI ** 2
    denom = total + z2
    centre = (wins + z2 / 2.0) / denom
    margin = (
        Z_95CI
        * math.sqrt(wins * (total - wins) / total + z2 / 4.0)
        / denom
    )
    return (max(0.0, centre - margin) * 100.0, min(1.0, centre + margin) * 100.0)


def rolling_hit_rate(history: Sequence[int], window: int | None = None) -> float | None:
    """Win-rate (%) over the most recent `window` entries (or all if None).

    `history` entries: 0 = no win, >0 = win.
    Returns None if the buffer is empty.
    """
    n = len(history) if window is None else min(window, len(history))
    if n == 0:
        return None
    wins = sum(1 for x in history[-n:] if x > 0)
    return wins / n * 100.0


def confidence_label(t_stat: float, binom_z: float, total: int) -> ConfidenceLabel:
    """Combine t and binomial z into a HIGH/MED/TREND/LOW/INSUFF label."""
    if total < 5:
        return ConfidenceLabel.INSUFF
    if t_stat >= Z_P05 and binom_z >= Z_P05:
        return ConfidenceLabel.HIGH
    if t_stat >= Z_P05 or binom_z >= Z_P05:
        return ConfidenceLabel.MED
    if t_stat >= Z_P10 or binom_z >= Z_P10:
        return ConfidenceLabel.TREND
    return ConfidenceLabel.LOW
