"""Cross-asset backtest of every strategy, bucketed by entry's proximity to
PDH/PDL/PWH/PWL plus daily/weekly swing levels. Output drives the
LevelConfluenceFilter parameters per (strategy, asset).

Walks a fresh LevelTracker alongside each strategy on each asset's bars.
At every emit, snapshots level state, classifies the entry, simulates
forward TP/SL. Aggregates per (asset, strategy, bucket).
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(level=logging.WARNING)

from _broker_helpers import build_http_client
from _broker_helpers import PropFirmClient
from _broker_helpers import get_config
from propfirmbot.confluence.level_filters import classify as filter_classify
from propfirmbot.indicators.levels import LevelTracker
from propfirmbot.strategy.base import Bar, Side
from propfirmbot.strategy.bdm_orb import BigDaddyMaxORB
from propfirmbot.strategy.mgc_consolidation import MGCConsolidation
from propfirmbot.strategy.mgc_fibonacci import MGCFibonacci
from propfirmbot.strategy.mgc_liquidity_sweep import MGCLiquiditySweep
from propfirmbot.strategy.mgc_session_reversal import MGCSessionReversal
from propfirmbot.strategy.mgc_vcp import MGCVCP

from backtest_lib import load_bars, simulate_trade, ET, BBar
from backtest_all import ASSETS

OUT = Path(__file__).resolve().parent.parent / "docs" / "strategies" / "backtests"


def to_bar(b: BBar) -> Bar:
    return Bar(timestamp=b.timestamp, open=b.open, high=b.high,
               low=b.low, close=b.close, volume=b.volume)


# Use the production classifier (includes swing buckets) so the backtest
# matches what runs at gate-time.
def classify(entry_price: float, side: Side, snap: dict, near_pts: float = 5.0) -> str:
    return filter_classify(entry_price, snap, near_pts=near_pts)


BUCKETS = ("near_pwh","near_pwl","near_pdh","near_pdl",
           "near_swing_high","near_swing_low",
           "near_wk_swing_high","near_wk_swing_low",
           "above_pwh","below_pwl","above_pdh","below_pdl",
           "mid_range","no_levels")


def make_strategies(asset, account_id):
    return {
        "bdm_orb":          BigDaddyMaxORB(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0),
        "consolidation":    MGCConsolidation(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0),
        "session_reversal": MGCSessionReversal(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0, rev_pts=asset.sess_rev_pts),
        "liquidity_sweep":  MGCLiquiditySweep(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0, min_pts=asset.sweep_min_pts),
        "fibonacci":        MGCFibonacci(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0, touch_pts=asset.fib_touch_pts),
        "vcp":              MGCVCP(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0, range_pts=asset.cons_range_pts),
    }


def run_one_asset(asset, bbars, account_id, near_pts: float):
    """Returns dict[strategy_name -> dict[bucket -> {n, wr, pts, net}]]."""
    usd_per_pt = (1.0 / asset.tick_size) * asset.tick_value_usd
    out = {}
    for sname, strat in make_strategies(asset, account_id).items():
        tracker = LevelTracker()
        per_bucket = defaultdict(list)
        for i, bb in enumerate(bbars):
            tracker.on_bar(to_bar(bb))
            intent = strat.on_bar("1m", to_bar(bb))
            if intent is None or intent.stop_loss_price is None or intent.take_profit_price is None:
                continue
            snap = tracker.snapshot(swing_days=5, swing_weeks=4)
            bucket = classify(bb.close, intent.side, snap, near_pts=near_pts)
            r = simulate_trade(bbars, i, intent.side.value, bb.close,
                               intent.stop_loss_price, intent.take_profit_price)
            per_bucket[bucket].append(r)
        bsum = {}
        for b in BUCKETS:
            recs = per_bucket.get(b, [])
            if not recs:
                continue
            n = len(recs)
            wins = sum(1 for r in recs if r.pnl_pts > 0)
            pts = sum(r.pnl_pts for r in recs)
            net = pts * usd_per_pt - n * 0.74
            bsum[b] = {"n": n, "wr": wins/n*100, "pts": pts, "net": net}
        out[sname] = bsum
    return out


def write_per_asset_md(asset, results: dict, bars_count: int) -> Path:
    out_path = OUT / asset.symbol / "level_confluence_backtest.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# {asset.symbol} level-confluence backtest\n",
             f"- Contract: `{asset.contract_id}`",
             f"- Bars: {bars_count:,}",
             f"- RR: 3:1",
             f"- Buckets defined by entry-price relation to PDH/PDL/PWH/PWL + daily/weekly swing (5pt 'near' band).\n"]
    for sname, buckets in results.items():
        lines.append(f"\n## {sname}\n")
        lines.append("| Bucket | N | WR | Mean pts | Net $ |")
        lines.append("|--------|---|----|----------|-------|")
        for b in BUCKETS:
            s = buckets.get(b)
            if s is None: continue
            lines.append(f"| {b} | {s['n']} | {s['wr']:.0f}% | {s['pts']/s['n']:+.2f} | ${s['net']:+,.2f} |")
    out_path.write_text("\n".join(lines))
    return out_path


def main():
    cfg = get_config()
    http = build_http_client()
    client = PropFirmClient(http)
    http.current_token()

    NEAR = 5.0  # uniform "near" band across assets — reasonable for MGC; loose for SIL/MCL
    NEAR_BY_ASSET = {"MGC": 5.0, "MCL": 0.10, "MES": 5.0, "MNQ": 20.0, "SIL": 0.10}

    # full[asset][strategy][bucket] = {n, wr, pts, net}
    full: dict[str, dict[str, dict]] = {}
    bars_count_by_asset: dict[str, int] = {}
    for asset in ASSETS:
        bbars = load_bars(client, asset.contract_id, cfg.live_data, floor_utc=asset.floor)
        if not bbars:
            continue
        bars_count_by_asset[asset.symbol] = len(bbars)
        near = NEAR_BY_ASSET.get(asset.symbol, NEAR)
        print(f"\n=== {asset.symbol} ({len(bbars)} bars, near_pts={near}) ===")
        results = run_one_asset(asset, bbars, cfg.trading_account_id, near_pts=near)
        full[asset.symbol] = results
        write_per_asset_md(asset, results, len(bbars))

    # Cross-asset rollup: aggregate net $ per (strategy, bucket) summing across assets
    print("\n" + "=" * 100)
    print("CROSS-ASSET LEVEL-CONFLUENCE — recommended ALLOW buckets per strategy")
    print("=" * 100)

    sname_list = ["bdm_orb","consolidation","session_reversal","liquidity_sweep","fibonacci","vcp"]
    rollup_lines = ["# Cross-asset level-confluence backtest\n",
                    "Sum of net $ across all 5 assets per (strategy, bucket). Per-asset detail in each `<ASSET>/level_confluence_backtest.md`.\n",
                    "| Strategy | ALLOW (positive net, n≥10 across all assets) | BLOCK (negative net) |",
                    "|----------|-----------------------------------------------|----------------------|"]
    for sname in sname_list:
        # Sum per bucket across assets
        agg: dict[str, dict[str, float]] = {}
        for sym, by_strat in full.items():
            buckets = by_strat.get(sname, {})
            for b, s in buckets.items():
                a = agg.setdefault(b, {"n": 0, "net": 0.0, "wins": 0})
                a["n"]    += s["n"]
                a["net"]  += s["net"]
                a["wins"] += int(s["wr"] * s["n"] / 100)
        allow, block = [], []
        for b, a in agg.items():
            if a["n"] < 10:
                continue
            label = f"{b} (+${a['net']:.0f}, n={a['n']})" if a["net"] > 0 else f"{b} (${a['net']:.0f}, n={a['n']})"
            (allow if a["net"] > 0 else block).append(label)
        rollup_lines.append(f"| {sname} | {', '.join(allow) or '*none*'} | {', '.join(block) or '–'} |")
        print(f"\n{sname}")
        if allow: print(f"  ALLOW : {', '.join(allow[:6])}")
        else: print(f"  ALLOW : (none — bypass)")
        if block: print(f"  BLOCK : {', '.join(block[:4])}{'...' if len(block) > 4 else ''}")

    rollup_path = OUT / "CROSS_ASSET_LEVEL_CONFLUENCE.md"
    rollup_path.write_text("\n".join(rollup_lines))
    print(f"\nwrote rollup → {rollup_path}")


if __name__ == "__main__":
    main()
