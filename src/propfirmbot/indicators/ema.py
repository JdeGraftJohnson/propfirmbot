"""EMA tracker — incremental 9/21/50 exponential moving averages on close prices.

Mirrors the EMA logic from `CL_NQ_ES_Consolidation.pine`:
  - 9/21 cross    → momentum signal
  - 21/50 cross   → trend confirmation
  - 9 > 21 > 50   → "bull stack" (strong uptrend)
  - 9 < 21 < 50   → "bear stack" (strong downtrend)
  - everything else → "mixed"

Used by LevelConfluenceFilter to optionally require the EMA bias to match
trade direction (e.g. only allow BUY intents when ema9 > ema21).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..strategy.base import Bar


def _smoothing(period: int) -> float:
    return 2.0 / (period + 1.0)


@dataclass
class _EMA:
    period: int
    value: float | None = None
    _alpha: float = field(init=False)

    def __post_init__(self) -> None:
        self._alpha = _smoothing(self.period)

    def update(self, x: float) -> float:
        if self.value is None:
            self.value = x
        else:
            self.value = self._alpha * x + (1.0 - self._alpha) * self.value
        return self.value


@dataclass
class EMATracker:
    """Incrementally maintains 9/21/50 EMA on closes for one symbol."""

    period_short: int = 9
    period_mid: int = 21
    period_long: int = 50

    _e9: _EMA = field(init=False)
    _e21: _EMA = field(init=False)
    _e50: _EMA = field(init=False)
    bars_seen: int = 0

    def __post_init__(self) -> None:
        self._e9  = _EMA(self.period_short)
        self._e21 = _EMA(self.period_mid)
        self._e50 = _EMA(self.period_long)

    def on_bar(self, bar: "Bar") -> None:
        self._e9.update(bar.close)
        self._e21.update(bar.close)
        self._e50.update(bar.close)
        self.bars_seen += 1

    @property
    def ema9(self)  -> float | None: return self._e9.value
    @property
    def ema21(self) -> float | None: return self._e21.value
    @property
    def ema50(self) -> float | None: return self._e50.value

    @property
    def stack(self) -> str:
        """'bull' (9>21>50), 'bear' (9<21<50), 'mixed', or 'unknown' (warmup)."""
        if self.bars_seen < self.period_long:
            return "unknown"
        e9, e21, e50 = self.ema9, self.ema21, self.ema50
        if None in (e9, e21, e50):
            return "unknown"
        if e9 > e21 > e50:
            return "bull"
        if e9 < e21 < e50:
            return "bear"
        return "mixed"

    @property
    def short_bias(self) -> str:
        """Just the 9/21 relation: 'bull' (9>21), 'bear' (9<21), 'unknown'."""
        if self._e9.value is None or self._e21.value is None:
            return "unknown"
        if self._e9.value > self._e21.value:
            return "bull"
        if self._e9.value < self._e21.value:
            return "bear"
        return "mixed"

    def snapshot(self) -> dict:
        return {
            "ema9":   self.ema9,
            "ema21":  self.ema21,
            "ema50":  self.ema50,
            "stack":  self.stack,
            "short_bias": self.short_bias,
            "bars_seen":  self.bars_seen,
        }
