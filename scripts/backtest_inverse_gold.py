"""Validate the 'currency futures trend inversely to gold' thesis.

Operator hypothesis: 6E / 6B / 6J — and a synthetic US Dollar Index built
from the CME currency futures — move inversely to gold (MGC). This script
tests it two ways and writes docs/strategies/backtests/INVERSE_GOLD.md:

  1. Correlation validation — full-sample and rolling Pearson r of 15m
     log-returns, each series vs gold, with a significance t-test. The
     "inverse" thesis holds only where r is significantly *negative*.

  2. Divergence-reversion trade — walk an InverseTracker per series; when
     the spread z-score blows past `entry_z`, fade it (z>0 → SELL,
     z<0 → BUY) and exit on reversion / blow-out / time stop.

The synthetic DXY substitutes for ICE `DX`, which prop firm does not list.
It is the weighted geometric mean of 6E/6J/6B/6C/6S (SEK omitted — no CME
contract; the remaining weights are renormalised). See
indicators/synthetic_dxy.py.

Usage:
    python scripts/backtest_inverse_gold.py [window] [entry_z]
        window  rolling-correlation / spread window in 15m bars (default 96 = 1d)
        entry_z spread z-score that triggers a fade (default 2.0)
"""

from __future__ import annotations

import logging
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(level=logging.WARNING)

from _broker_helpers import build_http_client
from _broker_helpers import PropFirmClient
from propfirmbot.indicators.correlation import InverseTracker, _pearson
from propfirmbot.indicators.stats import binomial_z, confidence_label, t_statistic, wilson_ci
from propfirmbot.indicators.synthetic_dxy import CME_DXY_CONTRACTS, effective_weights, synthetic_dxy

from backtest_lib import BBar, load_bars

OUT = Path(__file__).resolve().parent.parent / "docs" / "strategies" / "backtests"
FLOOR = datetime(2026, 3, 1, tzinfo=timezone.utc)
BAR_MINUTES = 15

GOLD_ID = "CON.F.US.MGC.M26"
# Tradeable currency contracts validated individually.
CURRENCIES = [
    ("6E", "CON.F.US.EU6.M26"),
    ("6B", "CON.F.US.BP6.M26"),
    ("6J", "CON.F.US.JY6.M26"),
]

# Exit parameters for the divergence-reversion trade.
EXIT_Z = 0.5        # |z| this small → spread reverted, take profit
STOP_Z = 4.0        # |z| this large → spread blew out, cut the loss
MAX_HOLD = 96       # bars; hard time stop

Series = list[tuple[datetime, float]]   # (timestamp, close)


def corr_t_stat(r: float, n: int) -> float:
    """Two-tailed t-statistic for a Pearson r over n paired samples."""
    if n < 3 or abs(r) >= 1.0:
        return 0.0
    return r * math.sqrt((n - 2) / (1.0 - r * r))


def align(a: Series, b: Series) -> list[tuple[datetime, float, float]]:
    """Inner-join two series on timestamp. Returns (ts, a_close, b_close)."""
    bm = dict(b)
    return [(ts, av, bm[ts]) for ts, av in a if ts in bm]


def validate_correlation(pairs: list[tuple[datetime, float, float]], window: int) -> dict:
    """Full-sample + rolling correlation of series vs gold log-returns."""
    s_ret, g_ret = [], []
    for (_, s0, g0), (_, s1, g1) in zip(pairs, pairs[1:]):
        if s0 > 0 and s1 > 0 and g0 > 0 and g1 > 0:
            s_ret.append(math.log(s1 / s0))
            g_ret.append(math.log(g1 / g0))

    n = len(s_ret)
    full_r = _pearson(s_ret, g_ret) or 0.0
    rolling = [
        r for i in range(window, n + 1)
        if (r := _pearson(s_ret[i - window:i], g_ret[i - window:i])) is not None
    ]
    pct_neg = sum(1 for r in rolling if r < 0) / len(rolling) * 100 if rolling else 0.0
    return {
        "n_returns": n,
        "full_r": full_r,
        "full_t": corr_t_stat(full_r, n),
        "rolling_mean": sum(rolling) / len(rolling) if rolling else 0.0,
        "pct_windows_inverse": pct_neg,
    }


def backtest_divergence(pairs, tick_size: float, tick_value: float,
                        window: int, entry_z: float) -> dict:
    """Single-pass divergence-reversion sim. One position at a time.

    Fade the spread when |z| >= entry_z; exit on reversion (|z| <= EXIT_Z),
    blow-out (|z| >= STOP_Z), or MAX_HOLD bars. `usd` = pnl_pts/tick_size *
    tick_value (for the synthetic DXY tick_size=tick_value=1 → index points).
    """
    tracker = InverseTracker(window=window)
    pos = None
    trades: list[dict] = []

    for i, (_, s_close, g_close) in enumerate(pairs):
        tracker.on_pair(s_close, g_close)
        z = tracker.divergence_z

        if pos is None:
            if z is not None and abs(z) >= entry_z:
                pos = {"side": "SELL" if z > 0 else "BUY",
                       "entry_price": s_close, "entry_idx": i}
        else:
            held = i - pos["entry_idx"]
            reverted = z is not None and abs(z) <= EXIT_Z
            blew_out = z is not None and abs(z) >= STOP_Z
            if reverted or blew_out or held >= MAX_HOLD:
                diff = s_close - pos["entry_price"]
                pts = diff if pos["side"] == "BUY" else -diff
                trades.append({
                    "usd": pts / tick_size * tick_value,
                    "outcome": "revert" if reverted else "stop" if blew_out else "time",
                })
                pos = None

    n = len(trades)
    wins = sum(1 for t in trades if t["usd"] > 0)
    total = sum(t["usd"] for t in trades)
    return {
        "n": n, "wins": wins,
        "win_pct": wins / n * 100 if n else 0.0,
        "total_usd": total, "mean_usd": total / n if n else 0.0,
        "reverts": sum(1 for t in trades if t["outcome"] == "revert"),
        "stops": sum(1 for t in trades if t["outcome"] == "stop"),
        "times": sum(1 for t in trades if t["outcome"] == "time"),
        "wilson": wilson_ci(wins, n),
        "binom_z": binomial_z(wins, n),
        "t_stat": t_statistic([t["usd"] for t in trades]),
    }


def build_synthetic_dxy(curr_series: dict[str, Series]) -> Series:
    """Weighted geometric mean of the currency-future series → synthetic DXY.

    Aligned on the timestamps common to every component currency.
    """
    codes = list(curr_series)
    common: set[datetime] | None = None
    maps = {c: dict(s) for c, s in curr_series.items()}
    for c in codes:
        ks = set(maps[c])
        common = ks if common is None else (common & ks)
    weights = effective_weights(codes, renormalize=True)
    out: Series = []
    for ts in sorted(common or set()):
        closes = {c: maps[c][ts] for c in codes}
        out.append((ts, synthetic_dxy(closes, renormalize=True)))
    print(f"  synthetic DXY: {len(out)} bars  weights={ {c: round(w,3) for c,w in weights.items()} }")
    return out


def main() -> int:
    window = int(sys.argv[1]) if len(sys.argv) > 1 else 96
    entry_z = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0

    client = PropFirmClient(build_http_client())

    # tick size / value per tradeable contract — so USD pnl is exact.
    ticks: dict[str, tuple[float, float]] = {}
    for _, cid in CURRENCIES:
        meta = client.search_contract_by_id(cid) or {}
        ticks[cid] = (float(meta.get("tickSize", 1)), float(meta.get("tickValue", 1)))

    def bars_to_series(bars: list[BBar]) -> Series:
        return [(b.timestamp, b.close) for b in bars]

    print(f"loading gold bars ({BAR_MINUTES}m) ...")
    gold = bars_to_series(load_bars(client, GOLD_ID, live=False,
                                    floor_utc=FLOOR, unit_number=BAR_MINUTES))

    # All five DXY-component currency futures (for the synthetic index).
    dxy_series: dict[str, Series] = {}
    for code, cid in CME_DXY_CONTRACTS.items():
        print(f"loading {code} ({cid}) ...")
        dxy_series[code] = bars_to_series(
            load_bars(client, cid, live=False, floor_utc=FLOOR, unit_number=BAR_MINUTES))

    synth_dxy = build_synthetic_dxy(dxy_series)

    # Series under test: the three currencies + the synthetic DXY.
    targets: list[tuple[str, Series, tuple[float, float]]] = []
    for sym, cid in CURRENCIES:
        targets.append((sym, dxy_series[{"6E": "EUR", "6B": "GBP", "6J": "JPY"}[sym]], ticks[cid]))
    targets.append(("DXY*", synth_dxy, (1.0, 1.0)))   # synthetic — pnl in index pts

    lines = [
        "# Inverse-of-Gold Validation — 6E / 6B / 6J / synthetic DXY vs MGC",
        "",
        f"_Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} · "
        f"{BAR_MINUTES}m bars · rolling window {window} bars · entry z {entry_z}_",
        "",
        "Thesis under test: **currency futures trend inversely to gold.** It "
        "holds only where the correlation is significantly *negative*. "
        "`DXY*` is the synthetic US Dollar Index (geometric mean of "
        "6E/6J/6B/6C/6S, SEK omitted) — it stands in for the ICE `DX` "
        "contract that prop firm does not list.",
        "",
        "## 1 · Correlation validation",
        "",
        "| Series | Returns | Full r | t-stat | Inverse & sig.? | Rolling r (mean) | % windows inverse |",
        "|--------|---------|--------|--------|-----------------|------------------|-------------------|",
    ]
    corr_rows, trade_rows = {}, {}

    for sym, series, (tsz, tval) in targets:
        pairs = align(series, gold)
        if len(pairs) < window + 5:
            print(f"  {sym}: only {len(pairs)} aligned bars — skipped")
            continue
        cv = validate_correlation(pairs, window)
        corr_rows[sym] = cv
        sig = "yes" if (cv["full_r"] < 0 and abs(cv["full_t"]) >= 1.96) else \
              "no (not sig.)" if cv["full_r"] < 0 else "**NO — positive**"
        lines.append(
            f"| {sym} | {cv['n_returns']} | {cv['full_r']:+.3f} | {cv['full_t']:+.1f} | "
            f"{sig} | {cv['rolling_mean']:+.3f} | {cv['pct_windows_inverse']:.0f}% |"
        )
        trade_rows[sym] = backtest_divergence(pairs, tsz, tval, window, entry_z)

    lines += [
        "",
        "## 2 · Divergence-reversion trade",
        "",
        "Fade the spread when its z-score exceeds the entry threshold; exit on "
        f"reversion (|z|≤{EXIT_Z}), blow-out (|z|≥{STOP_Z}) or {MAX_HOLD}-bar time stop. "
        "`DXY*` pnl is in **index points** (notional — trade it via the "
        "6E/6J/6B/6C/6S basket, not directly).",
        "",
        "| Series | Trades | Win % | Wilson 95% CI | Total | Mean/trade | revert/stop/time | binom z | confidence |",
        "|--------|--------|-------|---------------|-------|------------|------------------|---------|------------|",
    ]
    for sym, _, _ in targets:
        t = trade_rows.get(sym)
        if not t:
            continue
        label = confidence_label(t["t_stat"], abs(t["binom_z"]), t["n"]).value
        unit = "" if sym == "DXY*" else "$"
        lines.append(
            f"| {sym} | {t['n']} | {t['win_pct']:.0f}% | "
            f"{t['wilson'][0]:.0f}–{t['wilson'][1]:.0f}% | {unit}{t['total_usd']:+,.0f} | "
            f"{unit}{t['mean_usd']:+,.1f} | {t['reverts']}/{t['stops']}/{t['times']} | "
            f"{t['binom_z']:+.2f} | {label} |"
        )

    lines += ["", "## Verdict", ""]
    for sym, _, _ in targets:
        cv = corr_rows.get(sym)
        if not cv:
            continue
        if cv["full_r"] < 0 and abs(cv["full_t"]) >= 1.96:
            v = (f"**inverse confirmed** — r={cv['full_r']:+.3f} (t={cv['full_t']:+.1f}), "
                 f"inverse in {cv['pct_windows_inverse']:.0f}% of rolling windows.")
        elif cv["full_r"] >= 0:
            v = (f"**thesis REJECTED** — correlation is *positive* (r={cv['full_r']:+.3f}). "
                 f"These futures and gold both price against USD, so they move *together*.")
        else:
            v = (f"**inconclusive** — r={cv['full_r']:+.3f} is negative but not "
                 f"significant (t={cv['full_t']:+.1f}).")
        lines.append(f"- {sym}: {v}")

    report = "\n".join(lines) + "\n"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "INVERSE_GOLD.md").write_text(report)
    print("\n" + report)
    print(f"written: {OUT / 'INVERSE_GOLD.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
