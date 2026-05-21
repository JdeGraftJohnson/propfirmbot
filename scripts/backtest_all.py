"""Cross-asset backtest harness.

Runs the 5 wired strategies (mgc_consolidation, mgc_session_reversal,
mgc_liquidity_sweep, mgc_fibonacci, mgc_vcp — all contract-agnostic) plus
BDM ORB across MGC / MCL / MES / MNQ / SIL.

Per-asset parameters are derived from typical price level so range/min/rev
thresholds scale across assets (~0.15% of price by default — change in
ASSETS dict below).

Output:
  docs/strategies/backtests/{ASSET}/{strategy}.md  — per-strategy report
  docs/strategies/backtests/{ASSET}/README.md      — per-asset summary
  docs/strategies/backtests/SUMMARY.md             — cross-asset rollup
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

logging.basicConfig(level=logging.WARNING)

from _broker_helpers import build_http_client
from _broker_helpers import PropFirmClient
from _broker_helpers import get_config
from propfirmbot.strategy.base import Bar, Side
from propfirmbot.strategy.bdm_orb import BigDaddyMaxORB
from propfirmbot.strategy.mgc_consolidation import MGCConsolidation
from propfirmbot.strategy.mgc_fibonacci import MGCFibonacci
from propfirmbot.strategy.mgc_liquidity_sweep import MGCLiquiditySweep
from propfirmbot.strategy.mgc_session_reversal import MGCSessionReversal
from propfirmbot.strategy.mgc_vcp import MGCVCP

from backtest_lib import (
    ET, BBar, killzone_of, load_bars, session_bucket, simulate_trade, tabulate,
)

OUT_ROOT = Path(__file__).resolve().parent.parent / "docs" / "strategies" / "backtests"


@dataclass
class AssetCfg:
    symbol: str
    contract_id: str
    tick_size: float
    tick_value_usd: float
    typical_price: float       # for parameter scaling
    floor: datetime            # earliest bar requestable

    # Strategy params — scaled per asset
    cons_range_pts: float      # consolidation tracker threshold
    sweep_min_pts: float       # liquidity sweep wick distance
    sess_rev_pts: float        # session reversal direction-flip pts
    fib_touch_pts: float       # fibonacci touch tolerance


# Empirically: most contracts have ~50 days of front-month data on Prop Firm API
# (born when delivery month nears).
DEFAULT_FLOOR = datetime(2026, 3, 1, tzinfo=timezone.utc)

ASSETS: list[AssetCfg] = [
    AssetCfg("MGC", "CON.F.US.MGC.M26",  0.10,  1.00,  4670,  DEFAULT_FLOOR,  7.0,    1.0,   5.0,   1.0),
    AssetCfg("MCL", "CON.F.US.MCLE.M26", 0.01,  1.00,  60,    DEFAULT_FLOOR,  0.10,   0.05,  0.10,  0.02),
    AssetCfg("MES", "CON.F.US.MES.M26",  0.25,  1.25,  5800,  DEFAULT_FLOOR,  8.0,    1.5,   5.0,   1.0),
    AssetCfg("MNQ", "CON.F.US.MNQ.M26",  0.25,  0.50,  20800, DEFAULT_FLOOR,  30.0,   8.0,   25.0,  4.0),
    AssetCfg("SIL", "CON.F.US.SIL.N26",  0.005, 5.00,  33,    DEFAULT_FLOOR,  0.10,   0.03,  0.05,  0.02),
]


def to_bar(b: BBar) -> Bar:
    return Bar(timestamp=b.timestamp, open=b.open, high=b.high,
               low=b.low, close=b.close, volume=b.volume)


def run_strategy(strategy, bbars: list[BBar]) -> list:
    """Replay bars through `strategy`; for each emitted intent, simulate forward TP/SL."""
    results = []
    for i, bb in enumerate(bbars):
        intent = strategy.on_bar("1m", to_bar(bb))
        if intent is None:
            continue
        if intent.stop_loss_price is None or intent.take_profit_price is None:
            continue  # skip EOD-flat orders
        r = simulate_trade(bbars, i, intent.side.value, bb.close,
                           intent.stop_loss_price, intent.take_profit_price)
        r.note = intent.note
        results.append(r)
    return results


def write_report(results: list, asset: AssetCfg, strategy_name: str) -> Path:
    out = OUT_ROOT / asset.symbol / f"{strategy_name}.md"
    out.parent.mkdir(parents=True, exist_ok=True)

    lines = [f"# {asset.symbol} — `{strategy_name}` backtest\n",
             f"- Contract: `{asset.contract_id}`",
             f"- Tick: {asset.tick_size}  /  ${asset.tick_value_usd:.2f} per tick",
             f"- Trades emitted: **{len(results)}**\n"]

    if not results:
        lines.append("> Strategy emitted no trades on the available bars.")
        out.write_text("\n".join(lines))
        return out

    n = len(results)
    tp = sum(1 for r in results if r.outcome == "tp")
    sl = sum(1 for r in results if r.outcome == "sl")
    eod = sum(1 for r in results if r.outcome == "eod")
    total_pts = sum(r.pnl_pts for r in results)
    wins = sum(1 for r in results if r.pnl_pts > 0)

    # 1 point = how many ticks?
    ticks_per_pt = 1 / asset.tick_size
    dollar_per_pt = ticks_per_pt * asset.tick_value_usd
    total_usd = total_pts * dollar_per_pt
    commission_per_round_turn = 0.74  # prop firm MGC; approximate for micros
    net_usd = total_usd - n * commission_per_round_turn

    lines.append(f"## Headline\n")
    lines.append(f"| Metric | Value |")
    lines.append(f"|--------|-------|")
    lines.append(f"| N trades | {n} |")
    lines.append(f"| Wins / Losses / EOD | {tp} / {sl} / {eod} |")
    lines.append(f"| Win rate | {wins/n*100:.0f}% |")
    lines.append(f"| Mean P/L (pts) | {total_pts/n:+.3f} |")
    lines.append(f"| Total P/L (pts) | **{total_pts:+.2f}** |")
    lines.append(f"| Total P/L (USD, gross) | **${total_usd:+,.2f}** |")
    lines.append(f"| Net of commissions (~$0.74 RT) | **${net_usd:+,.2f}** |\n")

    lines.append(f"## By ICT killzone (entry bar)\n")
    lines.append(tabulate(results, lambda r: killzone_of(r.ts)))
    lines.append(f"\n## By session (London/NY full + overlap)\n")
    lines.append(tabulate(results, lambda r: session_bucket(r.ts)))
    lines.append(f"\n## By side\n")
    lines.append(tabulate(results, lambda r: r.side))

    out.write_text("\n".join(lines))
    return out


def main():
    cfg = get_config()
    http = build_http_client()
    client = PropFirmClient(http)
    http.current_token()

    summary: list[tuple[str, str, int, float, float, int]] = []

    for asset in ASSETS:
        print(f"\n========== {asset.symbol} ({asset.contract_id}) ==========")
        bbars = load_bars(client, asset.contract_id, cfg.live_data, floor_utc=asset.floor)
        if not bbars:
            print(f"  no bars available, skipping")
            continue
        print(f"  loaded {len(bbars)} bars, range {bbars[0].timestamp.astimezone(ET):%Y-%m-%d}{bbars[-1].timestamp.astimezone(ET):%Y-%m-%d}")

        strategies = {
            "bdm_orb": BigDaddyMaxORB(account_id=cfg.trading_account_id,
                                      contract_id=asset.contract_id, qty=1, rr=1.0),
            "consolidation": MGCConsolidation(account_id=cfg.trading_account_id,
                                              contract_id=asset.contract_id, qty=1, rr=1.0),
            "session_reversal": MGCSessionReversal(account_id=cfg.trading_account_id,
                                                   contract_id=asset.contract_id, qty=1, rr=1.0,
                                                   rev_pts=asset.sess_rev_pts),
            "liquidity_sweep": MGCLiquiditySweep(account_id=cfg.trading_account_id,
                                                 contract_id=asset.contract_id, qty=1, rr=1.0,
                                                 min_pts=asset.sweep_min_pts),
            "fibonacci": MGCFibonacci(account_id=cfg.trading_account_id,
                                      contract_id=asset.contract_id, qty=1, rr=1.0,
                                      touch_pts=asset.fib_touch_pts),
            "vcp": MGCVCP(account_id=cfg.trading_account_id,
                          contract_id=asset.contract_id, qty=1, rr=1.0,
                          range_pts=asset.cons_range_pts),
        }

        # Patch the consolidation tracker's range_pts at runtime since it's a constructor arg
        strategies["consolidation"].tracker.range_pts = asset.cons_range_pts

        per_asset_summary = []
        for sname, strategy in strategies.items():
            results = run_strategy(strategy, bbars)
            n = len(results)
            total_pts = sum(r.pnl_pts for r in results)
            wins = sum(1 for r in results if r.pnl_pts > 0)
            wr = (wins / n * 100) if n else 0
            ticks_per_pt = 1 / asset.tick_size
            dollar_per_pt = ticks_per_pt * asset.tick_value_usd
            total_usd = total_pts * dollar_per_pt
            net_usd = total_usd - n * 0.74
            per_asset_summary.append((sname, n, wr, total_pts, total_usd, net_usd))
            summary.append((asset.symbol, sname, n, total_pts, net_usd, wins))
            write_report(results, asset, sname)
            print(f"  {sname:<18}  n={n:>4}  wr={wr:>4.0f}%  pts={total_pts:+8.2f}  "
                  f"$gross={total_usd:+9.2f}  $net={net_usd:+9.2f}")

        # Per-asset README
        readme = OUT_ROOT / asset.symbol / "README.md"
        rl = [f"# {asset.symbol} — backtest summary\n",
              f"- Contract: `{asset.contract_id}`",
              f"- Tick: {asset.tick_size}  /  ${asset.tick_value_usd:.2f} per tick",
              f"- Bars used: {len(bbars):,} 1-min  ({bbars[0].timestamp.astimezone(ET):%Y-%m-%d}{bbars[-1].timestamp.astimezone(ET):%Y-%m-%d ET})\n",
              f"## Per-strategy headline\n",
              f"| Strategy | N | Win % | Pts | $ gross | $ net (≈$0.74 RT comm) |",
              f"|----------|---|-------|-----|---------|------------------------|"]
        for sname, n, wr, pts, ug, un in per_asset_summary:
            rl.append(f"| {sname} | {n} | {wr:.0f}% | {pts:+.2f} | ${ug:+,.2f} | **${un:+,.2f}** |")
        rl.append(f"\n## Strategy parameters (this asset)\n")
        rl.append(f"- Consolidation `range_pts`: {asset.cons_range_pts}")
        rl.append(f"- Liquidity sweep `min_pts`: {asset.sweep_min_pts}")
        rl.append(f"- Session reversal `rev_pts`: {asset.sess_rev_pts}")
        rl.append(f"- Fibonacci `touch_pts`: {asset.fib_touch_pts}")
        readme.write_text("\n".join(rl))

    # Top-level cross-asset summary
    print("\n========== CROSS-ASSET SUMMARY ==========")
    sl = ["# Cross-asset backtest summary\n",
          "All 5 wired strategies + BDM ORB run across MGC / MCL / MES / MNQ / SIL on each contract's full available 1-min bar history (~50 days for current front-month).\n",
          "**Net P/L estimates assume ~$0.74 round-turn commission** (prop firm micro-futures rate). Actual fills, slippage, and platform-specific fees not modelled.\n",
          "| Asset | Strategy | N | Total pts | $ gross | $ net |",
          "|-------|----------|---|-----------|---------|-------|"]
    for a, s, n, pts, net, wins in sorted(summary, key=lambda x: -x[4]):
        # gross = pts × ($/pt) — back-derive
        cfg_a = next(x for x in ASSETS if x.symbol == a)
        dpp = (1 / cfg_a.tick_size) * cfg_a.tick_value_usd
        ug = pts * dpp
        sl.append(f"| {a} | {s} | {n} | {pts:+.2f} | ${ug:+,.2f} | **${net:+,.2f}** |")
    (OUT_ROOT / "SUMMARY.md").write_text("\n".join(sl))
    print(f"wrote {OUT_ROOT / 'SUMMARY.md'}")


if __name__ == "__main__":
    main()
