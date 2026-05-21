"""MGC-only execution backtest with cross-asset context.

For each strategy, the bot only TRADES MGC. The other 4 futures (MCL, MES,
MNQ, SIL) are used as **context signals** — we measure whether their
recent direction or simultaneous signal-firing predicts MGC trade outcomes.

Outputs:
  docs/strategies/backtests/mgc_context_report.html
  docs/strategies/backtests/mgc_context_report.pdf
"""

from __future__ import annotations

import logging
import statistics
import subprocess
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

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
from backtest_lib import ET, BBar, killzone_of, load_bars, session_bucket

OUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "strategies" / "backtests"
RR = 3.0
LEAD_MINUTES = 15      # lookback window for "what was MES doing right before MGC fired"
CONFLUENCE_WINDOW_MIN = 30  # window inside which a same-direction other-asset signal counts


def build_strategies(asset: AssetCfg, account_id: int, rr: float):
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


def lookup_bar_at(bars: list[BBar], ts: datetime) -> int | None:
    """Binary-search for the bar index whose timestamp is the largest ≤ ts."""
    lo, hi = 0, len(bars) - 1
    res = None
    while lo <= hi:
        mid = (lo + hi) // 2
        if bars[mid].timestamp <= ts:
            res = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return res


def asset_direction(bars: list[BBar], ts: datetime, lookback_min: int) -> str:
    """Return 'up' / 'down' / 'flat' based on close change over lookback window."""
    end_idx = lookup_bar_at(bars, ts)
    if end_idx is None or end_idx < 1:
        return "unknown"
    start_idx = max(0, end_idx - lookback_min)
    if start_idx == end_idx:
        return "flat"
    pct = (bars[end_idx].close - bars[start_idx].close) / max(1e-9, bars[start_idx].close)
    if pct > 0.001:   # >0.1% in lookback window
        return "up"
    if pct < -0.001:
        return "down"
    return "flat"


def confluence_signal(other_results: list, mgc_ts: datetime, mgc_side: str,
                       window_min: int) -> str:
    """Did a same-direction other-asset entry fire within ±window_min of mgc_ts?"""
    half = timedelta(minutes=window_min)
    same_dir = [r for r in other_results
                if abs(r.ts - mgc_ts) <= half and r.side == mgc_side]
    if same_dir:
        return "confirmed"
    opposite = [r for r in other_results
                if abs(r.ts - mgc_ts) <= half and r.side != mgc_side]
    if opposite:
        return "conflicted"
    return "silent"


# ---- HTML helpers ----
CSS = """
@page { size: Letter; margin: 0.55in 0.5in; }
body { font: 11px/1.4 -apple-system, "Helvetica Neue", Helvetica, Arial, sans-serif; color: #222; }
h1 { font-size: 24px; margin: 16px 0 6px; border-bottom: 3px solid #333; padding-bottom: 4px; }
h2 { font-size: 18px; margin: 16px 0 6px; padding: 4px 8px; background: #5a3a8c; color: white; border-radius: 3px; page-break-after: avoid; }
h3 { font-size: 14px; margin: 12px 0 4px; color: #5a3a8c; border-bottom: 1px solid #ccc; padding-bottom: 2px; page-break-after: avoid; }
h4 { font-size: 12px; margin: 8px 0 4px; color: #333; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 12px; font-size: 10px; }
th { background: #f0f0f0; text-align: left; padding: 4px 6px; border-bottom: 1px solid #999; }
td { padding: 3px 6px; border-bottom: 1px solid #eee; }
tr.total td { font-weight: bold; background: #fafafa; border-top: 2px solid #999; }
.pos { color: #006400; font-weight: 600; }
.neg { color: #b22222; font-weight: 600; }
.meta { color: #666; font-size: 10px; }
.callout { background: #fff3cd; border-left: 4px solid #f0a500; padding: 6px 10px; margin: 8px 0; font-size: 10px; }
.section-break { page-break-before: always; }
.matrix th, .matrix td { text-align: center; font-family: SF Mono, Menlo, monospace; }
.matrix .corr-pos { background: #d4edda; }
.matrix .corr-neg { background: #f8d7da; }
.matrix .corr-mid { background: #fff3cd; }
.kpi { display: inline-block; padding: 6px 10px; margin: 4px; background: #f7f7f9; border: 1px solid #ddd; border-radius: 4px; }
"""


def colour_usd(v: float) -> str:
    cls = "pos" if v > 0 else "neg" if v < 0 else ""
    return f'<span class="{cls}">${v:+,.2f}</span>'


def pearson(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n < 3:
        return None
    mx = sum(xs) / n; my = sum(ys) / n
    num = sum((xs[i]-mx)*(ys[i]-my) for i in range(n))
    dx = sum((xs[i]-mx)**2 for i in range(n))**0.5
    dy = sum((ys[i]-my)**2 for i in range(n))**0.5
    return None if dx == 0 or dy == 0 else num / (dx*dy)


def main():
    cfg = get_config()
    http = build_http_client()
    client = PropFirmClient(http)
    http.current_token()

    print("loading bars...")
    asset_bars: dict[str, list[BBar]] = {}
    for asset in ASSETS:
        asset_bars[asset.symbol] = load_bars(client, asset.contract_id, cfg.live_data, floor_utc=asset.floor)

    # Run every (asset, strategy) at 3:1 R:R
    print(f"\nrunning all (asset × strategy) at RR={RR:.1f}...")
    by_as: dict[tuple[str, str], list] = {}
    for asset in ASSETS:
        bbars = asset_bars[asset.symbol]
        if not bbars: continue
        strategies = build_strategies(asset, cfg.trading_account_id, rr=RR)
        strategies["consolidation"].tracker.range_pts = asset.cons_range_pts
        for sname, s in strategies.items():
            by_as[(asset.symbol, sname)] = run_strategy(s, bbars)
            print(f"  {asset.symbol} × {sname:<18} -> {len(by_as[(asset.symbol, sname)]):>4}")

    MGC = next(a for a in ASSETS if a.symbol == "MGC")
    OTHER_SYMS = [a.symbol for a in ASSETS if a.symbol != "MGC"]
    sname_list = ["session_reversal", "vcp", "fibonacci", "consolidation", "bdm_orb", "liquidity_sweep"]

    # === Build report ===
    parts = [
        f"<!doctype html><html><head><meta charset='utf-8'><title>MGC-Only Context Report</title>"
        f"<style>{CSS}</style></head><body>",
        "<h1>MGC-Only Bot — Cross-Asset Context Backtest</h1>",
        f"<div class='meta'>Generated {datetime.now(ET):%Y-%m-%d %H:%M ET} • R:R = {RR:.0f}:1 • "
        f"Bot only trades MGC; MCL/MES/MNQ/SIL act as context only.</div>",
        f"<div class='callout'>This report answers: <b>For each strategy, when an MGC trade fires, "
        f"do the other futures (MCL/MES/MNQ/SIL) provide reliable confirmation? "
        f"Should the bot require their agreement before firing?</b></div>",
    ]

    # ============ Section 1: Lead-direction confirmation ============
    parts.append("<h2>1. Lead-direction filter</h2>")
    parts.append(f"<div class='meta'>For each MGC trade, look at each other asset's price direction "
                 f"in the {LEAD_MINUTES} minutes leading up to the entry. Bucket MGC outcomes by whether the other "
                 f"asset was moving in the same direction (confirms), opposite (conflicts), or flat.</div>")

    # For each strategy → for each other asset → table
    for sname in sname_list:
        mgc_trades = by_as.get(("MGC", sname), [])
        if not mgc_trades:
            continue
        parts.append(f"<h3>{sname}  —  {len(mgc_trades)} MGC trades total</h3>")
        # Headline: MGC trades alone (no filter)
        wins_all = sum(1 for r in mgc_trades if r.pnl_pts > 0)
        net_all = sum(r.pnl_pts for r in mgc_trades) * usd_per_pt(MGC) - len(mgc_trades) * 0.74
        parts.append(f"<div class='kpi'><b>MGC alone:</b> n={len(mgc_trades)}, wr={wins_all/len(mgc_trades)*100:.0f}%, net = {colour_usd(net_all)}</div>")

        parts.append("<table><tr><th>Lead asset</th><th>Direction agrees?</th>"
                     "<th>N</th><th>WR</th><th>Net $</th></tr>")
        for sym in OTHER_SYMS:
            obars = asset_bars.get(sym, [])
            if not obars: continue
            for bucket in ("up_long_or_down_short", "opposite", "flat"):
                subset = []
                for r in mgc_trades:
                    direction = asset_direction(obars, r.ts, LEAD_MINUTES)
                    side_dir = "up" if r.side == "BUY" else "down"
                    if bucket == "up_long_or_down_short" and direction == side_dir:
                        subset.append(r)
                    elif bucket == "opposite" and direction in ("up","down") and direction != side_dir:
                        subset.append(r)
                    elif bucket == "flat" and direction == "flat":
                        subset.append(r)
                if not subset:
                    continue
                wins = sum(1 for r in subset if r.pnl_pts > 0)
                net = sum(r.pnl_pts for r in subset) * usd_per_pt(MGC) - len(subset) * 0.74
                label = {"up_long_or_down_short":"agrees", "opposite":"conflicts", "flat":"flat"}[bucket]
                cls = "pos" if net > 0 else "neg" if net < 0 else ""
                parts.append(f"<tr><td>{sym}</td><td>{label}</td>"
                             f"<td>{len(subset)}</td><td>{wins/len(subset)*100:.0f}%</td>"
                             f"<td class='{cls}'>{colour_usd(net)}</td></tr>")
        parts.append("</table>")

    # ============ Section 2: Same-strategy confluence ============
    parts.append("<div class='section-break'></div>")
    parts.append("<h2>2. Same-strategy cross-asset confluence</h2>")
    parts.append(f"<div class='meta'>For each MGC trade, did the same strategy *also* fire on at least one "
                 f"other asset in the same direction within ±{CONFLUENCE_WINDOW_MIN} min? Bucket MGC outcomes "
                 f"by whether at least one other asset confirmed.</div>")

    for sname in sname_list:
        mgc_trades = by_as.get(("MGC", sname), [])
        if not mgc_trades:
            continue
        # Collect other-asset same-strategy trades
        other_trades_by_sym = {sym: by_as.get((sym, sname), []) for sym in OTHER_SYMS}
        if not any(other_trades_by_sym.values()):
            continue
        parts.append(f"<h3>{sname}</h3>")
        parts.append("<table><tr><th>Confluence asset</th><th>Confluence state</th>"
                     "<th>N</th><th>WR</th><th>Net $</th></tr>")
        for sym in OTHER_SYMS:
            others = other_trades_by_sym[sym]
            if not others: continue
            for state in ("confirmed", "conflicted", "silent"):
                subset = [r for r in mgc_trades
                          if confluence_signal(others, r.ts, r.side, CONFLUENCE_WINDOW_MIN) == state]
                if not subset: continue
                wins = sum(1 for r in subset if r.pnl_pts > 0)
                net = sum(r.pnl_pts for r in subset) * usd_per_pt(MGC) - len(subset) * 0.74
                cls = "pos" if net > 0 else "neg" if net < 0 else ""
                parts.append(f"<tr><td>{sym}</td><td>{state}</td>"
                             f"<td>{len(subset)}</td><td>{wins/len(subset)*100:.0f}%</td>"
                             f"<td class='{cls}'>{colour_usd(net)}</td></tr>")
        parts.append("</table>")

    # ============ Section 3: Daily-PnL Pearson correlation ============
    parts.append("<div class='section-break'></div>")
    parts.append("<h2>3. Daily P/L correlation — MGC vs other futures</h2>")
    parts.append(f"<div class='meta'>For each strategy, compute Pearson correlation of daily $ P/L "
                 f"between MGC and each other asset. Strong positive correlation (≥+0.3) means MGC P/L "
                 f"tracks that asset's P/L — useful for context but doesn't reduce risk through diversification.</div>")

    parts.append("<table class='matrix'><tr><th>Strategy</th>")
    for sym in OTHER_SYMS:
        parts.append(f"<th>vs {sym}</th>")
    parts.append("</tr>")
    for sname in sname_list:
        mgc_trades = by_as.get(("MGC", sname), [])
        if not mgc_trades:
            parts.append(f"<tr><td>{sname}</td><td colspan='{len(OTHER_SYMS)}' class='meta'>no MGC trades</td></tr>")
            continue
        # Build daily P/L per asset for this strategy
        daily = {}
        for sym in ["MGC"] + OTHER_SYMS:
            asset_cfg = next(a for a in ASSETS if a.symbol == sym)
            results = by_as.get((sym, sname), [])
            d = defaultdict(float)
            for r in results:
                d[r.ts.astimezone(ET).date()] += r.pnl_pts * usd_per_pt(asset_cfg)
            daily[sym] = d
        common = sorted(set(daily["MGC"].keys()))
        parts.append(f"<tr><td><b>{sname}</b></td>")
        for sym in OTHER_SYMS:
            xs = [daily["MGC"].get(d, 0.0) for d in common]
            ys = [daily[sym].get(d, 0.0) for d in common]
            c = pearson(xs, ys)
            if c is None:
                parts.append("<td>–</td>")
            else:
                cls = "corr-pos" if c > 0.3 else "corr-neg" if c < -0.3 else "corr-mid"
                parts.append(f"<td class='{cls}'>{c:+.2f}</td>")
        parts.append("</tr>")
    parts.append("</table>")

    # ============ Section 4: Recommended filter ============
    parts.append("<div class='section-break'></div>")
    parts.append("<h2>4. Recommended filter — MGC bot tuned for cross-asset confluence</h2>")
    parts.append(f"<div class='callout'>For each strategy, the table below shows the <b>best confluence rule</b> "
                 f"discovered above and the resulting MGC-only P/L if you applied that filter live.</div>")

    parts.append("<table><tr><th>Strategy</th><th>MGC alone (net $)</th>"
                 "<th>Best context filter</th><th>Filtered N</th><th>Filtered WR</th>"
                 "<th>Filtered Net $</th><th>Δ vs alone</th></tr>")
    for sname in sname_list:
        mgc_trades = by_as.get(("MGC", sname), [])
        if not mgc_trades: continue
        n_alone = len(mgc_trades)
        net_alone = sum(r.pnl_pts for r in mgc_trades) * usd_per_pt(MGC) - n_alone * 0.74

        # Try every (other_sym, state) confluence filter, pick best
        best = None
        for sym in OTHER_SYMS:
            others = by_as.get((sym, sname), [])
            if not others:
                continue
            for required_state in ("confirmed",):
                subset = [r for r in mgc_trades
                          if confluence_signal(others, r.ts, r.side, CONFLUENCE_WINDOW_MIN) == required_state]
                if len(subset) < 5: continue
                wins = sum(1 for r in subset if r.pnl_pts > 0)
                net = sum(r.pnl_pts for r in subset) * usd_per_pt(MGC) - len(subset) * 0.74
                if best is None or net > best[3]:
                    best = (sym, required_state, len(subset), net, wins)
        # Also try lead-direction filter
        for sym in OTHER_SYMS:
            obars = asset_bars.get(sym, [])
            if not obars: continue
            subset = []
            for r in mgc_trades:
                direction = asset_direction(obars, r.ts, LEAD_MINUTES)
                side_dir = "up" if r.side == "BUY" else "down"
                if direction == side_dir:
                    subset.append(r)
            if len(subset) < 5: continue
            wins = sum(1 for r in subset if r.pnl_pts > 0)
            net = sum(r.pnl_pts for r in subset) * usd_per_pt(MGC) - len(subset) * 0.74
            if best is None or net > best[3]:
                best = (sym, f"{LEAD_MINUTES}m lead-direction", len(subset), net, wins)

        if best is None:
            parts.append(f"<tr><td>{sname}</td><td>{colour_usd(net_alone)}</td>"
                         f"<td colspan='5' class='meta'>no useful filter</td></tr>")
            continue
        sym, state, n_f, net_f, wins_f = best
        delta = net_f - net_alone
        cls = "pos" if delta > 0 else "neg"
        parts.append(f"<tr><td><b>{sname}</b></td>"
                     f"<td>{colour_usd(net_alone)}</td>"
                     f"<td>{sym} {state}</td>"
                     f"<td>{n_f} / {n_alone}</td>"
                     f"<td>{wins_f/n_f*100:.0f}%</td>"
                     f"<td>{colour_usd(net_f)}</td>"
                     f"<td class='{cls}'>{colour_usd(delta)}</td></tr>")
    parts.append("</table>")

    parts.append("</body></html>")

    html_path = OUT_DIR / "mgc_context_report.html"
    html_path.write_text("".join(parts))
    pdf_path = OUT_DIR / "mgc_context_report.pdf"
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    res = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                          f"--print-to-pdf={pdf_path}", f"file://{html_path}"],
                         capture_output=True, text=True, timeout=60)
    if pdf_path.exists():
        print(f"\nwrote {pdf_path}  ({pdf_path.stat().st_size/1024:.1f} KB)")
    else:
        print(f"PDF FAILED: {res.stderr[:300]}")


if __name__ == "__main__":
    main()
