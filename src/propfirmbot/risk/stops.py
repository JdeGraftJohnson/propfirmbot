"""ATR-multiple stop helpers. Cross-instrument indicators default to ATR
multiples so volatility scales per asset (per global preference).
"""

from __future__ import annotations

from collections.abc import Sequence


def atr(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float], n: int = 14) -> float:
    if len(highs) < n + 1:
        raise ValueError(f"need at least {n + 1} bars for ATR-{n}, got {len(highs)}")
    trs: list[float] = []
    for i in range(1, len(highs)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        trs.append(tr)
    window = trs[-n:]
    return sum(window) / n


def atr_stop_distance(atr_value: float, multiple: float = 1.5) -> float:
    """Return the stop distance in price units."""
    return atr_value * multiple
