"""Build the printable backtest report (HTML → PDF via Chrome headless).

Re-runs every (asset, strategy) backtest, captures per-trade results,
then computes per-strategy and multi-strategy breakdowns including
session/overlap segmentation and cross-strategy correlations.

Output:
  $HOME/Git/propfirmbot/docs/strategies/backtests/report.html
  $HOME/Git/propfirmbot/docs/strategies/backtests/report.pdf
"""

from __future__ import annotations

import logging
import statistics
import subprocess
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

logging.basicConfig(level=logging.WARNING)

from _broker_helpers import build_http_client
from _broker_helpers import PropFirmClient
from _broker_helpers import get_config
from propfirmbot.strategy.base import Bar
from propfirmbot.strategy.bdm_orb import BigDaddyMaxORB
from propfirmbot.strategy.mgc_consolidation import MGCConsolidation
from propfirmbot.strategy.mgc_fibonacci import MGCFibonacci
from propfirmbot.strategy.mgc_liquidity_sweep import MGCLiquiditySweep
from propfirmbot.strategy.mgc_session_reversal import MGCSessionReversal
from propfirmbot.strategy.mgc_vcp import MGCVCP

from backtest_all import ASSETS, AssetCfg, run_strategy, to_bar
from backtest_lib import ET, load_bars, killzone_of, session_bucket

OUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "strategies" / "backtests"


def build_strategies(asset: AssetCfg, account_id: int, rr: float = 1.0):
    return {
        "bdm_orb":          BigDaddyMaxORB(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=rr),
        "consolidation":    MGCConsolidation(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=rr),
        "session_reversal": MGCSessionReversal(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=rr, rev_pts=asset.sess_rev_pts),
        "liquidity_sweep":  MGCLiquiditySweep(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=rr, min_pts=asset.sweep_min_pts),
        "fibonacci":        MGCFibonacci(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=rr, touch_pts=asset.fib_touch_pts),
        "vcp":              MGCVCP(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=rr, range_pts=asset.cons_range_pts),
    }


def usd_per_pt(asset: AssetCfg) -> float:
    return (1.0 / asset.tick_size) * asset.tick_value_usd


# ---- Aggregations ----
def agg(results: list, asset: AssetCfg, commission_rt: float = 0.74) -> dict[str, Any]:
    n = len(results)
    if n == 0:
        return {"n": 0, "wr": 0.0, "pts": 0.0, "usd_gross": 0.0, "usd_net": 0.0,
                "tp": 0, "sl": 0, "eod": 0, "mean_pts": 0.0}
    tp = sum(1 for r in results if r.outcome == "tp")
    sl = sum(1 for r in results if r.outcome == "sl")
    eod = sum(1 for r in results if r.outcome == "eod")
    wins = sum(1 for r in results if r.pnl_pts > 0)
    pts = sum(r.pnl_pts for r in results)
    g = pts * usd_per_pt(asset)
    return {"n": n, "wr": wins / n * 100, "pts": pts,
            "usd_gross": g, "usd_net": g - n * commission_rt,
            "tp": tp, "sl": sl, "eod": eod, "mean_pts": pts / n}


def by_key(results: list, key_fn, asset: AssetCfg) -> dict[str, dict]:
    grouped = defaultdict(list)
    for r in results:
        grouped[key_fn(r)].append(r)
    return {k: agg(v, asset) for k, v in grouped.items()}


# ---- Cross-strategy correlation ----
def daily_pnl_series(results: list, asset: AssetCfg) -> dict[date, float]:
    daily = defaultdict(float)
    for r in results:
        d = r.ts.astimezone(ET).date()
        daily[d] += r.pnl_pts * usd_per_pt(asset)
    return dict(daily)


def pearson(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n < 3:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((xs[i] - mx) * (ys[i] - my) for i in range(n))
    dx = sum((xs[i] - mx) ** 2 for i in range(n)) ** 0.5
    dy = sum((ys[i] - my) ** 2 for i in range(n)) ** 0.5
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


# ---- HTML rendering ----
CSS = """
@page { size: Letter; margin: 0.6in 0.5in; }
body { font: 11px/1.4 -apple-system, "Helvetica Neue", Helvetica, Arial, sans-serif; color: #222; }
h1 { font-size: 26px; margin: 18px 0 6px; border-bottom: 3px solid #333; padding-bottom: 4px; }
h2 { font-size: 19px; margin: 18px 0 6px; padding: 4px 8px; background: #1f4e79; color: white; border-radius: 3px; page-break-after: avoid; }
h3 { font-size: 15px; margin: 14px 0 4px; color: #1f4e79; border-bottom: 1px solid #ccc; padding-bottom: 2px; page-break-after: avoid; }
h4 { font-size: 13px; margin: 10px 0 4px; color: #333; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 12px; font-size: 10px; }
th { background: #f0f0f0; text-align: left; padding: 4px 6px; border-bottom: 1px solid #999; }
td { padding: 3px 6px; border-bottom: 1px solid #eee; }
tr.total td { font-weight: bold; background: #fafafa; border-top: 2px solid #999; }
.pos { color: #006400; font-weight: 600; }
.neg { color: #b22222; font-weight: 600; }
.meta { color: #666; font-size: 10px; }
.callout { background: #fff3cd; border-left: 4px solid #f0a500; padding: 6px 10px; margin: 8px 0; font-size: 10px; }
.section-break { page-break-before: always; }
.summary-card { background: #f7f7f9; border: 1px solid #ddd; border-radius: 4px; padding: 8px 12px; margin: 6px 0; }
.matrix th, .matrix td { text-align: center; font-family: SF Mono, Menlo, monospace; }
.matrix .corr-pos { background: #d4edda; }
.matrix .corr-neg { background: #f8d7da; }
.matrix .corr-mid { background: #fff3cd; }
.toc { columns: 2; font-size: 10px; line-height: 1.6; margin: 10px 0; }
.toc a { color: #1f4e79; text-decoration: none; }
"""


def colour_usd(v: float) -> str:
    cls = "pos" if v > 0 else ("neg" if v < 0 else "")
    return f'<span class="{cls}">${v:+,.2f}</span>'


def colour_pts(v: float) -> str:
    cls = "pos" if v > 0 else ("neg" if v < 0 else "")
    return f'<span class="{cls}">{v:+.2f}</span>'


def t_overall(rows: list[tuple[str, dict]]) -> str:
    out = ['<table><tr><th>Group</th><th>N</th><th>TP</th><th>SL</th><th>EOD</th>'
           '<th>Win %</th><th>Mean (pts)</th><th>Total (pts)</th><th>Gross $</th><th>Net $</th></tr>']
    tot = {"n": 0, "tp": 0, "sl": 0, "eod": 0, "pts": 0.0, "usd_gross": 0.0, "usd_net": 0.0, "wins": 0}
    for label, a in rows:
        if a["n"] == 0:
            out.append(f'<tr><td>{label}</td><td colspan="9" class="meta">— no trades —</td></tr>')
            continue
        out.append(f'<tr><td>{label}</td><td>{a["n"]}</td><td>{a["tp"]}</td><td>{a["sl"]}</td>'
                   f'<td>{a["eod"]}</td><td>{a["wr"]:.0f}%</td>'
                   f'<td>{colour_pts(a["mean_pts"])}</td><td>{colour_pts(a["pts"])}</td>'
                   f'<td>{colour_usd(a["usd_gross"])}</td><td>{colour_usd(a["usd_net"])}</td></tr>')
        tot["n"] += a["n"]; tot["tp"] += a["tp"]; tot["sl"] += a["sl"]; tot["eod"] += a["eod"]
        tot["pts"] += a["pts"]; tot["usd_gross"] += a["usd_gross"]; tot["usd_net"] += a["usd_net"]
        tot["wins"] += int(a["wr"] * a["n"] / 100)
    if tot["n"]:
        out.append(f'<tr class="total"><td>TOTAL</td><td>{tot["n"]}</td><td>{tot["tp"]}</td>'
                   f'<td>{tot["sl"]}</td><td>{tot["eod"]}</td>'
                   f'<td>{tot["wins"]/tot["n"]*100:.0f}%</td>'
                   f'<td>{colour_pts(tot["pts"]/tot["n"])}</td><td>{colour_pts(tot["pts"])}</td>'
                   f'<td>{colour_usd(tot["usd_gross"])}</td><td>{colour_usd(tot["usd_net"])}</td></tr>')
    out.append('</table>')
    return "".join(out)


def run_full_matrix(rr: float):
    """Run every (asset × strategy) at the given R:R. Returns dict keyed by (asset, sname)."""
    cfg = get_config()
    http = build_http_client()
    client = PropFirmClient(http)
    http.current_token()
    by_as: dict[tuple[str, str], list] = {}
    asset_bars = {}
    print(f"\n=== running matrix at RR = {rr:.1f}:1 ===")
    for asset in ASSETS:
        bbars = load_bars(client, asset.contract_id, cfg.live_data, floor_utc=asset.floor)
        asset_bars[asset.symbol] = bbars
        if not bbars:
            continue
        strategies = build_strategies(asset, cfg.trading_account_id, rr=rr)
        strategies["consolidation"].tracker.range_pts = asset.cons_range_pts
        for sname, s in strategies.items():
            results = run_strategy(s, bbars)
            by_as[(asset.symbol, sname)] = results
            print(f"  rr={rr:.1f}  {asset.symbol:<3} × {sname:<18} -> {len(results):>4} trades")
    return by_as, asset_bars


def main(rr: float = 1.0, suffix: str = ""):
    by_as, asset_bars = run_full_matrix(rr)

    # === Build HTML ===
    parts: list[str] = [
        f"<!doctype html><html><head><meta charset='utf-8'><title>Backtest Report (RR {rr:.0f}:1)</title>"
        f"<style>{CSS}</style></head><body>",
        f"<h1>Prop Firm Bot — Backtest Report  (R:R = {rr:.0f}:1)</h1>",
        f"<div class='meta'>Generated {datetime.now(ET):%Y-%m-%d %H:%M ET} • "
        f"TP = stop distance × {rr:.1f} • Forward-scan TP/SL on 1-min OHLC • "
        f"Commission est. $0.74/RT (prop firm micros) • Bars: single front-month / asset (~30–60 days)</div>",
    ]

    # Cross-asset / strategy headline matrix
    parts.append("<h2 id='top'>Headline matrix — net $ per (strategy × asset)</h2>")
    parts.append("<table class='matrix'><tr><th>Strategy ↓ / Asset →</th>")
    for a in ASSETS:
        parts.append(f"<th>{a.symbol}</th>")
    parts.append("<th>Sum</th></tr>")
    sname_list = ["session_reversal", "vcp", "fibonacci", "consolidation", "bdm_orb", "liquidity_sweep"]
    asset_totals = defaultdict(float)
    strategy_totals = {}
    for sname in sname_list:
        parts.append(f"<tr><td><b>{sname}</b></td>")
        sum_s = 0.0
        for a in ASSETS:
            r = by_as.get((a.symbol, sname), [])
            ag = agg(r, a)
            sum_s += ag["usd_net"]
            asset_totals[a.symbol] += ag["usd_net"]
            cls = "corr-pos" if ag["usd_net"] > 0 else "corr-neg" if ag["usd_net"] < 0 else "corr-mid"
            parts.append(f"<td class='{cls}'>{colour_usd(ag['usd_net'])}</td>")
        strategy_totals[sname] = sum_s
        cls = "corr-pos" if sum_s > 0 else "corr-neg"
        parts.append(f"<td class='{cls}'><b>{colour_usd(sum_s)}</b></td></tr>")
    parts.append("<tr class='total'><td>Asset Σ</td>")
    for a in ASSETS:
        v = asset_totals[a.symbol]
        cls = "corr-pos" if v > 0 else "corr-neg"
        parts.append(f"<td class='{cls}'>{colour_usd(v)}</td>")
    grand = sum(strategy_totals.values())
    parts.append(f"<td class='{'corr-pos' if grand > 0 else 'corr-neg'}'>{colour_usd(grand)}</td></tr></table>")

    # === Part 1 — Per-Strategy ===
    parts.append("<div class='section-break'></div><h1>Part 1 — Per-Strategy</h1>")
    for sname in sname_list:
        parts.append(f"<h2 id='strat-{sname}'>{sname}</h2>")
        # Headline per asset
        rows = [(a.symbol, agg(by_as.get((a.symbol, sname), []), a)) for a in ASSETS]
        parts.append("<h3>By asset (gross + net P/L)</h3>")
        parts.append(t_overall(rows))

        # Per-killzone (across all assets, summed in dollars normalised per asset)
        parts.append("<h3>By ICT killzone (entry bar)</h3>")
        kz_rows = []
        for kz in ("kz_asian", "kz_london", "kz_new_york", "kz_london_close", "outside_kz"):
            combined = []
            tot_usd = 0.0
            for a in ASSETS:
                r = [x for x in by_as.get((a.symbol, sname), []) if killzone_of(x.ts) == kz]
                ag = agg(r, a)
                if ag["n"]:
                    combined.append((a.symbol, ag))
                    tot_usd += ag["usd_net"]
            if combined:
                # Show one collapsed row per killzone with the per-asset sub-rows
                kz_rows.append(f"<h4>{kz}  →  total {colour_usd(tot_usd)} net</h4>")
                kz_rows.append(t_overall(combined))
        parts.extend(kz_rows or ["<div class='meta'>(no trades inside any killzone)</div>"])

        # By broader session window (overlap)
        parts.append("<h3>By broader session (London full / NY full / their overlap)</h3>")
        sess_rows = []
        for sess in ("ldn_ny_overlap", "sess_new_york", "sess_london", "outside_session"):
            combined = []
            tot_usd = 0.0
            for a in ASSETS:
                r = [x for x in by_as.get((a.symbol, sname), []) if session_bucket(x.ts) == sess]
                ag = agg(r, a)
                if ag["n"]:
                    combined.append((a.symbol, ag))
                    tot_usd += ag["usd_net"]
            if combined:
                sess_rows.append(f"<h4>{sess}  →  total {colour_usd(tot_usd)} net</h4>")
                sess_rows.append(t_overall(combined))
        parts.extend(sess_rows or ["<div class='meta'>(no session-tagged trades)</div>"])

        # Cross-asset correlation for this strategy
        parts.append("<h3>Cross-asset correlation (daily P/L)</h3>")
        # Build daily-P/L series per asset for this strategy, intersect dates
        series = {a.symbol: daily_pnl_series(by_as.get((a.symbol, sname), []), a) for a in ASSETS}
        common_dates = sorted(set.intersection(*(set(s.keys()) for s in series.values() if s)) if any(series.values()) else set())
        if len(common_dates) < 5:
            parts.append("<div class='meta'>(insufficient overlapping days for correlation)</div>")
        else:
            parts.append("<table class='matrix'><tr><th></th>")
            for a in ASSETS: parts.append(f"<th>{a.symbol}</th>")
            parts.append("</tr>")
            for ai in ASSETS:
                parts.append(f"<tr><td><b>{ai.symbol}</b></td>")
                for aj in ASSETS:
                    xs = [series[ai.symbol].get(d, 0.0) for d in common_dates]
                    ys = [series[aj.symbol].get(d, 0.0) for d in common_dates]
                    c = pearson(xs, ys)
                    if c is None:
                        parts.append("<td>–</td>")
                    else:
                        cls = "corr-pos" if c > 0.3 else ("corr-neg" if c < -0.3 else "corr-mid")
                        parts.append(f"<td class='{cls}'>{c:+.2f}</td>")
                parts.append("</tr>")
            parts.append("</table>")
            parts.append(f"<div class='meta'>n = {len(common_dates)} common trading days. "
                         f"Green = +0.30+ (assets co-move), red = −0.30+ (anti-correlated), yellow = noise.</div>")

    # === Part 2 — Multi-Strategy ===
    parts.append("<div class='section-break'></div><h1>Part 2 — Multi-Strategy</h1>")
    for asset in ASSETS:
        parts.append(f"<h2 id='asset-{asset.symbol}'>{asset.symbol}  ({asset.contract_id})</h2>")
        bbars = asset_bars.get(asset.symbol, [])
        if bbars:
            parts.append(f"<div class='meta'>Tick {asset.tick_size} / ${asset.tick_value_usd:.2f}/tick "
                         f"({usd_per_pt(asset):.0f} $/pt) • Bars {len(bbars):,} 1-min "
                         f"({bbars[0].timestamp.astimezone(ET):%Y-%m-%d}{bbars[-1].timestamp.astimezone(ET):%Y-%m-%d})</div>")

        # All strategies side-by-side for this asset
        rows = [(sname, agg(by_as.get((asset.symbol, sname), []), asset)) for sname in sname_list]
        parts.append("<h3>All strategies on this asset</h3>")
        parts.append(t_overall(rows))

        # Per-killzone breakdown for each strategy on this asset
        parts.append("<h3>Strategy × killzone (this asset only)</h3>")
        parts.append("<table><tr><th>Strategy</th><th>Asian</th><th>London</th><th>NY</th><th>Ldn Close</th><th>Outside KZ</th><th>Total</th></tr>")
        for sname in sname_list:
            r = by_as.get((asset.symbol, sname), [])
            row = [f"<tr><td><b>{sname}</b></td>"]
            tot = 0.0
            for kz in ("kz_asian", "kz_london", "kz_new_york", "kz_london_close", "outside_kz"):
                sub = [x for x in r if killzone_of(x.ts) == kz]
                ag = agg(sub, asset)
                if ag["n"] == 0:
                    row.append("<td class='meta'>–</td>")
                else:
                    row.append(f"<td>{colour_usd(ag['usd_net'])}<br><span class='meta'>n={ag['n']} wr={ag['wr']:.0f}%</span></td>")
                tot += ag["usd_net"]
            row.append(f"<td><b>{colour_usd(tot)}</b></td></tr>")
            parts.append("".join(row))
        parts.append("</table>")

        # Pairwise strategy correlation on this asset
        parts.append("<h3>Pairwise strategy correlation (daily $ P/L on this asset)</h3>")
        series_s = {sname: daily_pnl_series(by_as.get((asset.symbol, sname), []), asset) for sname in sname_list}
        common = sorted(set().union(*(set(s.keys()) for s in series_s.values())))
        if len(common) < 5:
            parts.append("<div class='meta'>(insufficient days)</div>")
        else:
            parts.append("<table class='matrix'><tr><th></th>")
            for s in sname_list: parts.append(f"<th>{s}</th>")
            parts.append("</tr>")
            for si in sname_list:
                parts.append(f"<tr><td><b>{si}</b></td>")
                for sj in sname_list:
                    xs = [series_s[si].get(d, 0.0) for d in common]
                    ys = [series_s[sj].get(d, 0.0) for d in common]
                    c = pearson(xs, ys)
                    if c is None:
                        parts.append("<td>–</td>")
                    else:
                        cls = "corr-pos" if c > 0.3 else ("corr-neg" if c < -0.3 else "corr-mid")
                        parts.append(f"<td class='{cls}'>{c:+.2f}</td>")
                parts.append("</tr>")
            parts.append("</table>")
            parts.append(f"<div class='meta'>n = {len(common)} trading days. Strategies that correlate strongly are doubling up risk; anti-correlated pairs are natural hedges.</div>")

    # === Footer ===
    parts.append("<div class='section-break'></div><h2>Methodology &amp; Caveats</h2>")
    parts.append("""
    <ul>
      <li><b>Single front-month contract per asset.</b> No roll stitching, so each backtest covers ~30–60 days only.
          Statistically, 31–52-trade samples (where most session-reversal results live) are <em>suggestive, not conclusive</em>.</li>
      <li><b>Forward-scan TP/SL on 1-min OHLC</b> assumes any tick reaching the level fills at that exact price.
          Real fills slip, especially on fast SIL/MNQ moves.</li>
      <li><b>Commission</b>: flat $0.74 round-turn (prop firm micro nominal). Real platform/exchange fees may add $0.10–$0.30/RT.</li>
      <li><b>No confluence-gate filter.</b> The streaming-rate confluence gate (<code>confluence/gate.py</code>) is not in the loop here;
          live, it would block trades when DLL/MLL pressure is high or substrate is thin — likely improving most strategies' WR.</li>
      <li><b>EOD-flat at 16:00 NY</b> applies to all assets. Suboptimal for 24h instruments (MGC, MCL, SIL).</li>
      <li><b>Killzones (EDT-shifted from EST source)</b>: Asian 20:00–23:00, London 03:00–06:00, NY 08:00–11:00, London Close 11:00–13:00.
          Broader session windows (London full 03:00–11:00, NY full 09:30–16:00) overlap 09:30–11:00 EDT.</li>
      <li><b>Correlation</b> = Pearson on daily P/L series. Green ≥+0.30 (co-moves), red ≤−0.30 (hedges), yellow in between (noise).</li>
    </ul>
    """)
    parts.append("</body></html>")

    html_path = OUT_DIR / f"report{suffix}.html"
    html_path.write_text("".join(parts))
    print(f"\nwrote {html_path}")
    pdf_path = OUT_DIR / f"report{suffix}.pdf"
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    cmd = [chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           f"--print-to-pdf={pdf_path}", f"file://{html_path}"]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if pdf_path.exists():
        print(f"wrote {pdf_path}  ({pdf_path.stat().st_size/1024:.1f} KB)")
    else:
        print(f"PDF generation FAILED:\n  stderr: {res.stderr[:500]}")
    return by_as


def build_comparison(matrices: dict[float, dict]):
    """Render an RR-comparison PDF showing net $ for each (strategy × asset) at each RR."""
    sname_list = ["session_reversal", "vcp", "fibonacci", "consolidation", "bdm_orb", "liquidity_sweep"]
    parts = [
        f"<!doctype html><html><head><meta charset='utf-8'><title>RR Comparison</title>"
        f"<style>{CSS}</style></head><body>",
        "<h1>R:R Sensitivity — net $ across 1:1 / 2:1 / 3:1</h1>",
        f"<div class='meta'>Generated {datetime.now(ET):%Y-%m-%d %H:%M ET} • "
        f"Same bars + entry logic, only TP distance varies. Stops unchanged.</div>",
    ]

    # Per-strategy table: rows = assets, columns = RR
    parts.append("<h2>By strategy — net $ per asset at each RR</h2>")
    for sname in sname_list:
        parts.append(f"<h3>{sname}</h3>")
        parts.append("<table class='matrix'><tr><th>Asset</th>"
                     "<th>1:1 net</th><th>2:1 net</th><th>3:1 net</th>"
                     "<th>1:1 N</th><th>2:1 N</th><th>3:1 N</th>"
                     "<th>1:1 wr</th><th>2:1 wr</th><th>3:1 wr</th>"
                     "<th>Best RR</th></tr>")
        for a in ASSETS:
            row = [f"<tr><td><b>{a.symbol}</b></td>"]
            nets, nlist, wrs = [], [], []
            for rr in (1.0, 2.0, 3.0):
                r = matrices[rr].get((a.symbol, sname), [])
                ag = agg(r, a)
                nets.append(ag["usd_net"]); nlist.append(ag["n"]); wrs.append(ag["wr"])
            for v in nets:
                cls = "corr-pos" if v > 0 else "corr-neg" if v < 0 else "corr-mid"
                row.append(f"<td class='{cls}'>{colour_usd(v)}</td>")
            for n in nlist:
                row.append(f"<td>{n}</td>")
            for w in wrs:
                row.append(f"<td>{w:.0f}%</td>")
            best_rr = max(zip((1.0, 2.0, 3.0), nets), key=lambda x: x[1])[0] if max(nets) > 0 else None
            row.append(f"<td><b>{best_rr or '—'}{':1' if best_rr else ''}</b></td></tr>")
            parts.append("".join(row))
        # strategy total
        srow = ["<tr class='total'><td>SUM</td>"]
        sums = []
        for rr in (1.0, 2.0, 3.0):
            s = sum(agg(matrices[rr].get((a.symbol, sname), []), a)["usd_net"] for a in ASSETS)
            sums.append(s)
        for v in sums:
            cls = "corr-pos" if v > 0 else "corr-neg"
            srow.append(f"<td class='{cls}'><b>{colour_usd(v)}</b></td>")
        srow.append("<td colspan='6'></td>")
        best_rr = max(zip((1.0, 2.0, 3.0), sums), key=lambda x: x[1])[0] if max(sums) > 0 else None
        srow.append(f"<td><b>{best_rr or '—'}{':1' if best_rr else ''}</b></td></tr></table>")
        parts.append("".join(srow))

    # Aggregate matrix: total $ at each RR for each strategy×asset cell
    for rr in (1.0, 2.0, 3.0):
        parts.append(f"<div class='section-break'></div><h2>Headline matrix @ RR {rr:.0f}:1</h2>")
        parts.append("<table class='matrix'><tr><th>Strategy ↓ / Asset →</th>")
        for a in ASSETS: parts.append(f"<th>{a.symbol}</th>")
        parts.append("<th>Sum</th></tr>")
        for sname in sname_list:
            parts.append(f"<tr><td><b>{sname}</b></td>")
            row_sum = 0.0
            for a in ASSETS:
                r = matrices[rr].get((a.symbol, sname), [])
                ag = agg(r, a)
                row_sum += ag["usd_net"]
                cls = "corr-pos" if ag["usd_net"] > 0 else "corr-neg" if ag["usd_net"] < 0 else "corr-mid"
                parts.append(f"<td class='{cls}'>{colour_usd(ag['usd_net'])}</td>")
            cls = "corr-pos" if row_sum > 0 else "corr-neg"
            parts.append(f"<td class='{cls}'><b>{colour_usd(row_sum)}</b></td></tr>")
        parts.append("</table>")

    parts.append("</body></html>")

    html = OUT_DIR / "rr_comparison.html"
    html.write_text("".join(parts))
    pdf = OUT_DIR / "rr_comparison.pdf"
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    res = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                          f"--print-to-pdf={pdf}", f"file://{html}"],
                         capture_output=True, text=True, timeout=60)
    if pdf.exists():
        print(f"wrote {pdf}  ({pdf.stat().st_size/1024:.1f} KB)")
    else:
        print(f"PDF FAILED: {res.stderr[:300]}")


if __name__ == "__main__":
    matrices = {}
    for rr_val, sfx in [(1.0, ""), (2.0, "_rr2x"), (3.0, "_rr3x")]:
        matrices[rr_val] = main(rr=rr_val, suffix=sfx)
    print("\n=== building RR comparison PDF ===")
    build_comparison(matrices)
