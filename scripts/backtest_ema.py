"""Cross-asset EMA-bias backtest. For each (asset, strategy), bucket
trades by:
  (intent_side × ema_stack_at_entry)

→ produces 6 buckets per strategy: BUY/{bull,mixed,bear} + SELL/{bull,mixed,bear}.
Where ema_stack ∈ {bull, bear, mixed, unknown(warmup)}.

Output drives the per-strategy `LevelFilter.ema_alignment` parameter:
  - if BUY-bull and SELL-bear are both positive → "9_21" or "full_stack"
  - if only one side has an edge → directional bias filter
  - if neither → leave ema_alignment=None
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import timezone
from pathlib import Path

logging.basicConfig(level=logging.WARNING)

from _broker_helpers import build_http_client
from _broker_helpers import PropFirmClient
from _broker_helpers import get_config
from propfirmbot.indicators.ema import EMATracker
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
    return Bar(timestamp=b.timestamp, open=b.open, high=b.high, low=b.low, close=b.close, volume=b.volume)


def make_strategies(asset, account_id):
    return {
        "bdm_orb":          BigDaddyMaxORB(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0),
        "consolidation":    MGCConsolidation(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0),
        "session_reversal": MGCSessionReversal(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0, rev_pts=asset.sess_rev_pts),
        "liquidity_sweep":  MGCLiquiditySweep(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0, min_pts=asset.sweep_min_pts),
        "fibonacci":        MGCFibonacci(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0, touch_pts=asset.fib_touch_pts),
        "vcp":              MGCVCP(account_id=account_id, contract_id=asset.contract_id, qty=1, rr=3.0, range_pts=asset.cons_range_pts),
    }


BUCKETS = ["BUY+bull", "BUY+mixed", "BUY+bear",
           "SELL+bull", "SELL+mixed", "SELL+bear"]


def run_one_asset(asset, bbars, account_id):
    usd_per_pt = (1.0 / asset.tick_size) * asset.tick_value_usd
    out = {}
    for sname, strat in make_strategies(asset, account_id).items():
        ema = EMATracker()
        per_bucket = defaultdict(list)
        for i, bb in enumerate(bbars):
            ema.on_bar(to_bar(bb))
            intent = strat.on_bar("1m", to_bar(bb))
            if intent is None or intent.stop_loss_price is None or intent.take_profit_price is None:
                continue
            if ema.bars_seen < ema.period_long:
                bucket = "warmup"
            else:
                stack = ema.stack
                bucket = f"{intent.side.value}+{stack}"
            r = simulate_trade(bbars, i, intent.side.value, bb.close,
                               intent.stop_loss_price, intent.take_profit_price)
            per_bucket[bucket].append(r)
        bsum = {}
        for b, recs in per_bucket.items():
            n = len(recs)
            wins = sum(1 for r in recs if r.pnl_pts > 0)
            pts = sum(r.pnl_pts for r in recs)
            net = pts * usd_per_pt - n * 0.74
            bsum[b] = {"n": n, "wr": wins/n*100 if n else 0, "pts": pts, "net": net}
        out[sname] = bsum
    return out


def main():
    cfg = get_config()
    http = build_http_client()
    client = PropFirmClient(http)
    http.current_token()

    full: dict[str, dict[str, dict]] = {}
    for asset in ASSETS:
        bbars = load_bars(client, asset.contract_id, cfg.live_data, floor_utc=asset.floor)
        if not bbars: continue
        print(f"\n=== {asset.symbol} ({len(bbars)} bars) ===")
        full[asset.symbol] = run_one_asset(asset, bbars, cfg.trading_account_id)
        # Per-asset detail file
        out_path = OUT / asset.symbol / "ema_alignment_backtest.md"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"# {asset.symbol} — EMA-alignment backtest",
                 f"- Bars: {len(bbars):,}  RR: 3:1  Buckets: side × EMA stack at entry\n"]
        for sname, buckets in full[asset.symbol].items():
            lines.append(f"\n## {sname}\n")
            lines.append("| Side+Stack | N | WR | Mean pts | Net $ |")
            lines.append("|------------|---|----|----------|-------|")
            for b in BUCKETS + ["warmup"]:
                s = buckets.get(b)
                if s is None or s["n"] == 0: continue
                lines.append(f"| {b} | {s['n']} | {s['wr']:.0f}% | {s['pts']/s['n']:+.2f} | ${s['net']:+,.2f} |")
        out_path.write_text("\n".join(lines))

    # Cross-asset rollup
    print("\n" + "=" * 100)
    print("CROSS-ASSET EMA-ALIGNMENT — sum net $ per (strategy, side, stack)")
    print("=" * 100)
    sname_list = ["bdm_orb","consolidation","session_reversal","liquidity_sweep","fibonacci","vcp"]
    rollup_lines = ["# Cross-asset EMA-alignment backtest\n",
                    "Sum of net $ across all 5 assets per (strategy, side+stack).\n",
                    "| Strategy | BUY bull | BUY mixed | BUY bear | SELL bull | SELL mixed | SELL bear | Recommendation |",
                    "|----------|---------:|----------:|---------:|----------:|-----------:|----------:|----------------|"]
    print(f"\n{'strategy':<20}  {'BUY bull':>10}  {'BUY mix':>10}  {'BUY bear':>10}  {'SEL bull':>10}  {'SEL mix':>10}  {'SEL bear':>10}  recommendation")
    for sname in sname_list:
        agg = {b: {"n": 0, "net": 0.0} for b in BUCKETS}
        for sym, by_strat in full.items():
            for b in BUCKETS:
                s = by_strat.get(sname, {}).get(b)
                if s is None: continue
                agg[b]["n"]   += s["n"]
                agg[b]["net"] += s["net"]
        # Recommendation logic
        buy_bull  = agg["BUY+bull"]["net"]
        buy_bear  = agg["BUY+bear"]["net"]
        sell_bull = agg["SELL+bull"]["net"]
        sell_bear = agg["SELL+bear"]["net"]
        # If aligned (buy in bull, sell in bear) outperform counter-aligned → require alignment
        aligned = buy_bull + sell_bear
        counter = buy_bear + sell_bull
        if aligned > 0 and counter < 0 and (aligned - counter) > 200:
            rec = "**`9_21`** (require alignment)"
        elif aligned > 0 and counter > 0 and abs(aligned - counter) < 100:
            rec = "None (no clear EMA bias)"
        elif counter > aligned:
            rec = "**`trend_or_mixed`** (counter-trend works; only block extreme stacks)"
        else:
            rec = "None"
        cells = [f"${agg[b]['net']:+,.0f}<br>n={agg[b]['n']}" for b in BUCKETS]
        rollup_lines.append(f"| {sname} | {' | '.join(cells)} | {rec} |")
        print(f"{sname:<20}  ${buy_bull:>+9,.0f}  ${agg['BUY+mixed']['net']:>+9,.0f}  "
              f"${buy_bear:>+9,.0f}  ${sell_bull:>+9,.0f}  ${agg['SELL+mixed']['net']:>+9,.0f}  "
              f"${sell_bear:>+9,.0f}  {rec.replace('**','').replace('`','')}")

    rollup_path = OUT / "CROSS_ASSET_EMA_ALIGNMENT.md"
    rollup_path.write_text("\n".join(rollup_lines))
    print(f"\nwrote rollup → {rollup_path}")


if __name__ == "__main__":
    main()
