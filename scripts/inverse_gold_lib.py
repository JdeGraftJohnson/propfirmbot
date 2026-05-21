"""Shared machinery for the inverse-of-gold sweep harness.

Three concerns the audit flagged as prerequisites to a parameter sweep:

  * Alignment fix  — `outer_align` / `build_synthetic_dxy` replace the naive
    inner-join with an outer join + bounded forward-fill, so a missing minor
    leg no longer silently drops a valid gold / major-pair bar.

  * Cointegration gate — `adf_tstat` runs an Augmented Dickey-Fuller test on
    the rolling spread. The divergence trade only opens when the spread is
    statistically stationary; a correlated-but-not-cointegrated pair whose
    spread is drifting is skipped.

  * Cost model — `CostModel` deducts slippage + commission per round turn,
    so the sweep optimises *net* expectancy, not gross.

ADF is implemented locally on numpy (constant, no trend) to avoid the
statsmodels/scipy version coupling in this environment.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import numpy as np

from propfirmbot.indicators.cointegration import adf_stationary
from propfirmbot.indicators.correlation import InverseTracker
from propfirmbot.indicators.stats import wilson_ci
from propfirmbot.indicators.synthetic_dxy import effective_weights, synthetic_dxy

Series = list[tuple[datetime, float]]              # (timestamp, close)
Pairs = list[tuple[datetime, float, float]]        # (timestamp, series, gold)


# ---------------------------------------------------------------- alignment
def outer_ffill(series: Series, all_ts: list[datetime], max_ffill: int) -> dict:
    """Project `series` onto `all_ts`, forward-filling gaps up to `max_ffill`
    bars. Longer gaps (and the pre-history before the first print) map to None.
    """
    m = dict(series)
    out: dict[datetime, float | None] = {}
    last: float | None = None
    gap = 0
    for ts in all_ts:
        if ts in m:
            last, gap = m[ts], 0
            out[ts] = last
        else:
            gap += 1
            out[ts] = last if (last is not None and gap <= max_ffill) else None
    return out


def outer_align(a: Series, b: Series, *, max_ffill: int = 3) -> Pairs:
    """Outer-join two series on timestamp with bounded forward-fill.

    A timestamp survives only if *both* sides have a real or recently-filled
    value — so a stale leg (gap > max_ffill) still drops out rather than
    poisoning the study with a frozen price.
    """
    all_ts = sorted(set(t for t, _ in a) | set(t for t, _ in b))
    fa, fb = outer_ffill(a, all_ts, max_ffill), outer_ffill(b, all_ts, max_ffill)
    return [(ts, fa[ts], fb[ts]) for ts in all_ts
            if fa[ts] is not None and fb[ts] is not None]


def build_synthetic_dxy(curr_series: dict[str, Series], *, max_ffill: int = 3) -> Series:
    """Synthetic DXY from the currency-future series, with the alignment fix.

    A minor leg (CAD / CHF) that misses a bar is forward-filled rather than
    collapsing the whole DXY timestamp — only a gap longer than `max_ffill`
    drops the bar.
    """
    codes = list(curr_series)
    all_ts = sorted(set().union(*({t for t, _ in s} for s in curr_series.values())))
    filled = {c: outer_ffill(s, all_ts, max_ffill) for c, s in curr_series.items()}
    effective_weights(codes, renormalize=True)  # validates the basket
    out: Series = []
    for ts in all_ts:
        closes = {c: filled[c][ts] for c in codes}
        if all(v is not None for v in closes.values()):
            out.append((ts, synthetic_dxy(closes, renormalize=True)))  # type: ignore[arg-type]
    return out


# ------------------------------------------------------------------- costs
@dataclass(frozen=True)
class CostModel:
    """Per-round-turn trading friction. `slippage_ticks` is charged per side."""

    slippage_ticks: float = 1.0
    commission_usd: float = 2.50          # round-turn commission

    def round_turn(self, tick_size: float, tick_value: float) -> float:
        """Total friction for one entry+exit, in the contract's pnl units."""
        return self.slippage_ticks * 2.0 * tick_value + self.commission_usd


# ------------------------------------------------------------ precompute
@dataclass(frozen=True)
class Record:
    """One bar of replay state — z-score and ADF gate are window-dependent
    only, so they are computed once and reused across the threshold grid.
    """

    ts: datetime
    close: float
    z: float | None
    stationary: bool


def precompute_records(pairs: Pairs, window: int, *,
                       adf_level: str = "5%", adf_min: int = 40) -> list[Record]:
    """Walk an InverseTracker once; capture z-score + ADF stationarity per bar.

    The result feeds `simulate`, which is a pure replay — the expensive
    InverseTracker / ADF work is done once per `window`, not per grid cell.
    """
    tracker = InverseTracker(window=window)
    out: list[Record] = []
    for ts, s_close, g_close in pairs:
        tracker.on_pair(s_close, g_close)
        spread = tracker.spread_window()
        stationary = len(spread) >= adf_min and adf_stationary(spread, level=adf_level)
        out.append(Record(ts, s_close, tracker.divergence_z, stationary))
    return out


# ----------------------------------------------------------------- simulate
def _metrics(trades: list[dict]) -> dict:
    """Trade-list → win-rate (Wilson CI) + net-expectancy (t-based lower bound)."""
    n = len(trades)
    if n == 0:
        return {"n": 0, "wins": 0, "win_pct": 0.0, "wilson_lo": 0.0, "wilson_hi": 0.0,
                "total_net": 0.0, "expectancy": 0.0, "expectancy_lb": 0.0,
                "profit_factor": 0.0, "reverts": 0, "stops": 0, "times": 0}
    nets = np.array([t["net"] for t in trades], dtype=float)
    wins = int((nets > 0).sum())
    mean = float(nets.mean())
    sd = float(nets.std(ddof=1)) if n > 1 else 0.0
    se = sd / np.sqrt(n) if n > 1 else 0.0
    gains = float(nets[nets > 0].sum())
    losses = float(-nets[nets < 0].sum())
    lo, hi = wilson_ci(wins, n)
    return {
        "n": n, "wins": wins, "win_pct": wins / n * 100.0,
        "wilson_lo": lo, "wilson_hi": hi,
        "total_net": float(nets.sum()),
        "expectancy": mean,
        "expectancy_lb": mean - 1.96 * se,          # 95% lower bound on mean
        "profit_factor": gains / losses if losses > 0 else float("inf"),
        "reverts": sum(1 for t in trades if t["outcome"] == "revert"),
        "stops": sum(1 for t in trades if t["outcome"] == "stop"),
        "times": sum(1 for t in trades if t["outcome"] == "time"),
    }


def simulate(records: list[Record], *, entry_z: float, exit_z: float, stop_z: float,
             max_hold: int, tick_size: float, tick_value: float, cost: CostModel,
             require_stationary: bool) -> dict:
    """Replay precomputed records under one threshold set. One position at a time.

    `require_stationary` is the cointegration gate: when True, a divergence is
    only faded if the spread's ADF test was stationary at the entry bar.
    """
    rt_cost = cost.round_turn(tick_size, tick_value)
    pos: dict | None = None
    trades: list[dict] = []
    for i, r in enumerate(records):
        z = r.z
        if pos is None:
            if z is not None and abs(z) >= entry_z:
                if require_stationary and not r.stationary:
                    continue
                pos = {"side": "SELL" if z > 0 else "BUY", "entry": r.close, "idx": i}
        else:
            held = i - pos["idx"]
            reverted = z is not None and abs(z) <= exit_z
            blew_out = z is not None and abs(z) >= stop_z
            if reverted or blew_out or held >= max_hold:
                diff = r.close - pos["entry"]
                pts = diff if pos["side"] == "BUY" else -diff
                gross = pts / tick_size * tick_value
                trades.append({
                    "net": gross - rt_cost, "gross": gross,
                    "outcome": "revert" if reverted else "stop" if blew_out else "time",
                })
                pos = None
    return _metrics(trades)
