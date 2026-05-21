"""Cross-asset inverse-correlation tracker — currency futures vs gold.

Operator thesis: the currency futures (6E / 6B / 6J) trend *inversely* to
gold (MGC / GC). Both instruments are quoted against the US dollar, so this
tracker exists to **test** that thesis and to flag when a pair decouples
from it.

Feed synchronized closes via `on_pair(curr_close, gold_close)`. The tracker
keeps rolling log-return buffers and exposes:

  - `correlation`   Pearson r of the two return series over `window` bars.
  - `beta`          OLS hedge ratio — `curr_return ≈ beta · gold_return`.
                    Under the inverse thesis `beta` is negative.
  - `is_inverse`    True when the correlation sign matches `expected_sign`.
  - `divergence_z`  z-score of the cumulative regression residual (the
                    "spread"). Large |z| means the currency has drifted
                    away from its gold-implied path → mean-reversion
                    candidate. Sign convention: z > 0 = currency rich
                    vs. gold-implied (fade = SELL currency); z < 0 = cheap.

This is a measurement tool, not a strategy. `scripts/backtest_inverse_gold.py`
consumes it to validate the relationship; a divergence-reversion strategy
can be layered on top once the backtest confirms the edge is stable.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    """Pearson r over paired samples. None when undefined (n<2 or flat series)."""
    n = len(xs)
    if n < 2:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 0.0 or syy <= 0.0:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / math.sqrt(sxx * syy)


@dataclass
class InverseTracker:
    """Rolling inverse-correlation tracker for one currency future vs gold.

    `window`       — bars in the rolling correlation / spread window.
    `expected_sign`— hypothesised correlation sign (-1 = inverse thesis).
    `min_obs`      — return samples required before stats are reported.
    """

    window: int = 96
    expected_sign: int = -1
    min_obs: int = 30

    _curr_prev: float | None = field(default=None, init=False)
    _gold_prev: float | None = field(default=None, init=False)
    _curr_ret: deque[float] = field(init=False)
    _gold_ret: deque[float] = field(init=False)
    _cum_resid: float = field(default=0.0, init=False)
    _resid_hist: deque[float] = field(init=False)
    bars_seen: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        self._curr_ret = deque(maxlen=self.window)
        self._gold_ret = deque(maxlen=self.window)
        self._resid_hist = deque(maxlen=self.window)

    # ---- ingest ----------------------------------------------------------
    def on_pair(self, curr_close: float, gold_close: float) -> None:
        """Feed one synchronized (currency, gold) close pair.

        Bars must already be time-aligned by the caller — pass the closes of
        the same wall-clock bar for both contracts.
        """
        cp, gp = self._curr_prev, self._gold_prev
        if (cp and gp and curr_close > 0 and gold_close > 0):
            cr = math.log(curr_close / cp)
            gr = math.log(gold_close / gp)
            self._curr_ret.append(cr)
            self._gold_ret.append(gr)
            # residual against the *current* hedge ratio, before this bar
            # widens it — keeps the spread causal (no look-ahead).
            resid = cr - self.beta * gr
            self._cum_resid += resid
            self._resid_hist.append(self._cum_resid)
            self.bars_seen += 1
        self._curr_prev = curr_close
        self._gold_prev = gold_close

    # ---- queries ---------------------------------------------------------
    @property
    def ready(self) -> bool:
        return len(self._curr_ret) >= self.min_obs

    @property
    def correlation(self) -> float | None:
        """Pearson r of currency vs gold log-returns over the window."""
        if not self.ready:
            return None
        return _pearson(list(self._curr_ret), list(self._gold_ret))

    @property
    def beta(self) -> float:
        """OLS hedge ratio `curr_return ≈ beta · gold_return` (0.0 on warmup)."""
        n = len(self._gold_ret)
        if n < 2:
            return 0.0
        gs = list(self._gold_ret)
        cs = list(self._curr_ret)
        mg = sum(gs) / n
        mc = sum(cs) / n
        var_g = sum((g - mg) ** 2 for g in gs)
        if var_g <= 0.0:
            return 0.0
        cov = sum((g - mg) * (c - mc) for g, c in zip(gs, cs))
        return cov / var_g

    @property
    def is_inverse(self) -> bool:
        """True when the measured correlation matches the hypothesised sign."""
        r = self.correlation
        return r is not None and (r < 0) == (self.expected_sign < 0) and abs(r) > 0.0

    @property
    def divergence_z(self) -> float | None:
        """z-score of the current spread (cumulative residual) over the window.

        z > 0 → currency richer than its gold-implied path (fade: SELL).
        z < 0 → currency cheaper than implied (fade: BUY).
        """
        hist = list(self._resid_hist)
        if len(hist) < self.min_obs:
            return None
        m = sum(hist) / len(hist)
        var = sum((h - m) ** 2 for h in hist) / (len(hist) - 1)
        sd = math.sqrt(max(0.0, var))
        if sd <= 0.0:
            return None
        return (hist[-1] - m) / sd

    @property
    def spread(self) -> float:
        """Current spread level — the running cumulative regression residual."""
        return self._cum_resid

    def spread_window(self) -> list[float]:
        """The trailing spread series (cumulative-residual values) the z-score
        is taken over. Hand this to a stationarity test (ADF) to gate whether
        the spread is actually mean-reverting before fading a divergence.
        """
        return list(self._resid_hist)

    def snapshot(self) -> dict:
        return {
            "correlation": self.correlation,
            "beta": self.beta,
            "is_inverse": self.is_inverse,
            "divergence_z": self.divergence_z,
            "bars_seen": self.bars_seen,
            "ready": self.ready,
        }
