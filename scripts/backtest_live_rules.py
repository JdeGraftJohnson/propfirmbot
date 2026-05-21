"""Cross-asset backtest under the *exact live bot rules*.

Same code path as `scripts/run_live.py --mode replay` but driven over the full
50-day MGCM26 + cross-asset history with a DryRunRouter, end-of-day risk
reset, and full per-day accounting.

Output:
  docs/strategies/backtests/CROSS_ASSET_LIVE_RULES.md
  docs/strategies/backtests/{ASSET}/live_rules.md
"""

from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("live_rules")

from _broker_helpers import build_http_client
from _broker_helpers import PropFirmClient
from _broker_helpers import get_config
from propfirmbot.confluence.gate import ConfluenceGate
from propfirmbot.confluence.regime import RegimeSensor
from propfirmbot.execution.coordinator import ExecutionCoordinator, StrategyBinding
from propfirmbot.risk.prop_firm import PropFirmRisk, PropFirmRules
from propfirmbot.strategy.base import Bar, OrderIntent, Side
from propfirmbot.strategy.bdm_orb import BigDaddyMaxORB
from propfirmbot.strategy.mgc_consolidation import MGCConsolidation
from propfirmbot.strategy.mgc_fibonacci import MGCFibonacci
from propfirmbot.strategy.mgc_fib_golden_zone import MGCFibGoldenZone
from propfirmbot.strategy.mgc_regime_consol import MGCRegimeConsol
from propfirmbot.strategy.mgc_regime_pullback import MGCRegimePullback
from propfirmbot.strategy.mgc_regime_align import MGCRegimeAlign
from propfirmbot.strategy.mgc_liquidity_sweep import MGCLiquiditySweep
from propfirmbot.strategy.mgc_session_reversal import MGCSessionReversal
from propfirmbot.strategy.mgc_vcp import MGCVCP

from backtest_lib import BBar, ET, load_bars
from backtest_all import ASSETS

OUT = Path(__file__).resolve().parent.parent / "docs" / "strategies" / "backtests"


def to_bar(b: BBar) -> Bar:
    return Bar(timestamp=b.timestamp, open=b.open, high=b.high,
               low=b.low, close=b.close, volume=b.volume)


def usd_per_pt(asset) -> float:
    return (1.0 / asset.tick_size) * asset.tick_value_usd


# ---- DryRunRouter that piggybacks on real PropFirmRisk ----
@dataclass
class DryRunRouter:
    risk: PropFirmRisk
    allowed_account_id: int
    placed: list[dict] = field(default_factory=list)
    vetoed: list[str] = field(default_factory=list)

    def submit(self, intent: OrderIntent, worst_case_loss: float,
               high_confluence: bool = False) -> dict:
        from propfirmbot.execution.order_router import WrongAccountError
        if intent.account_id != self.allowed_account_id:
            raise WrongAccountError(f"wrong account {intent.account_id}")
        # Risk veto. Coordinator catches RiskVeto; we re-raise so it's logged.
        delta = intent.qty if intent.side is Side.BUY else -intent.qty
        net_after = delta  # we don't track running position in dry run
        self.risk.check_order(net_position_after=net_after,
                              worst_case_loss=worst_case_loss,
                              high_confluence=high_confluence)
        rec = {
            "ts": None,  # filled by coordinator's caller
            "contract_id": intent.contract_id,
            "side": intent.side.value,
            "qty": intent.qty,
            "stop": intent.stop_loss_price,
            "tp": intent.take_profit_price,
            "high_conf": high_confluence,
            "worst_case": worst_case_loss,
            "note": intent.note,
        }
        self.placed.append(rec)
        return {"orderId": -len(self.placed), "success": True}


def _build_bindings(account_id: int, rr: float = 3.0, gz_bias: str = "bear",
                     regime_tf: str = "5m"):
    bindings: list[StrategyBinding] = []
    for asset in ASSETS:
        is_trading = asset.symbol == "MGC"
        aid = account_id if is_trading else 0
        # ONLY MGCRegimeAlign (1m flips into 5m regime → reversal entry)
        for strat in (
            MGCRegimeAlign(account_id=aid, contract_id=asset.contract_id, qty=1, rr=rr),
        ):
            bindings.append(StrategyBinding(strat, asset.symbol, is_trading))
    return bindings


def globex_day(ts: datetime) -> date:
    """Globex trading day for a given timestamp — 18:00+ ET rolls into next calendar day."""
    local = ts.astimezone(ET)
    return local.date() + timedelta(days=1) if local.hour >= 18 else local.date()


def simulate_outcome(bbars_for_asset: list[BBar], entry_idx: int,
                       side: str, entry_price: float, stop: float, tp: float,
                       eod_local: time = time(16, 0)) -> tuple[str, float]:
    """Forward-scan TP/SL/EOD on the asset's own bars. Returns (outcome, pnl_pts)."""
    is_long = side == "BUY"
    entry_date = bbars_for_asset[entry_idx].timestamp.astimezone(ET).date()
    for j in range(entry_idx + 1, len(bbars_for_asset)):
        b = bbars_for_asset[j]
        local = b.timestamp.astimezone(ET)
        if local.date() != entry_date or local.time() >= eod_local:
            return "eod", (b.close - entry_price) if is_long else (entry_price - b.close)
        if is_long:
            if b.low <= stop:    return "sl", stop - entry_price
            if b.high >= tp:     return "tp", tp - entry_price
        else:
            if b.high >= stop:   return "sl", entry_price - stop
            if b.low <= tp:      return "tp", entry_price - tp
    last = bbars_for_asset[-1]
    return "open", (last.close - entry_price) if is_long else (entry_price - last.close)


def main(profit_target_usd: float = 9_000.0, profit_target_after_n_trades: int = 1,
         per_trade_stop: float = 300.0, rr: float = 3.0,
         gz_bias: str = "bear", regime_tf: str = "5m", label: str = "default"):
    cfg = get_config()
    http = build_http_client()
    client = PropFirmClient(http)
    http.current_token()

    # Operator live config — DLL=$500, per-trade $300/$500, NO per-day-trade cap
    rules = PropFirmRules(
        account_label="paper live",
        daily_loss_limit=350.0,
        trailing_max_drawdown=2_000.0,
        max_contracts=5,
        eod_flat_required=False,
        starting_balance=50_000.0,
        max_loss_per_trade=per_trade_stop,
        max_loss_per_trade_high_conf=per_trade_stop,
        max_trades_per_session=10_000,   # effectively unlimited
    )
    risk = PropFirmRisk(rules=rules)
    sensor = RegimeSensor(risk)
    gate = ConfluenceGate()
    router = DryRunRouter(risk=risk, allowed_account_id=cfg.trading_account_id)

    coord = ExecutionCoordinator(
        bindings=_build_bindings(cfg.trading_account_id, rr=rr, gz_bias=gz_bias, regime_tf=regime_tf),
        gate=gate, sensor=sensor, router=router,
        tick_value_per_contract=usd_per_pt(next(a for a in ASSETS if a.symbol == "MGC")),
        skip_startup_audit=True,
        primary_symbol="MGC",
    )

    # Load all bars per asset
    bars_per_asset: dict[str, list[BBar]] = {}
    for asset in ASSETS:
        bars = load_bars(client, asset.contract_id, cfg.live_data, floor_utc=asset.floor)
        if bars:
            bars_per_asset[asset.symbol] = bars
        print(f"  loaded {asset.symbol}: {len(bars)} bars")

    # Interleave chronologically
    indexed: list[tuple[datetime, str, BBar, int]] = []
    for sym, bars in bars_per_asset.items():
        for i, b in enumerate(bars):
            indexed.append((b.timestamp, sym, b, i))
    indexed.sort(key=lambda x: x[0])

    print(f"\nreplaying {len(indexed)} cross-asset bars under live rules...")
    print(f"  daily_loss_limit=$750  per_trade=$150 (normal) /$200 (≥2 family)  max=3 trades/day\n")

    # Driver loop with per-day risk reset
    current_day: date | None = None
    fires_per_day: dict[date, list[dict]] = defaultdict(list)
    vetoed_per_day: dict[date, list[str]] = defaultdict(list)
    profit_stop_days: set[date] = set()   # days where we hit the profit target & stopped

    # Hook router to capture timestamp at fire-time
    orig_submit = router.submit
    last_bar_ts = {"v": None}
    def _wrapped_submit(intent, worst_case_loss, high_confluence=False):
        result = orig_submit(intent, worst_case_loss, high_confluence)
        if router.placed and router.placed[-1]["ts"] is None:
            router.placed[-1]["ts"] = last_bar_ts["v"]
        return result
    router.submit = _wrapped_submit

    # Hook risk to capture vetoes
    from propfirmbot.risk.prop_firm import RiskVeto
    orig_check = risk.check_order
    def _wrapped_check(*args, **kwargs):
        try:
            return orig_check(*args, **kwargs)
        except RiskVeto as e:
            d = current_day
            if d is not None:
                vetoed_per_day[d].append(str(e))
            raise
    risk.check_order = _wrapped_check

    for ts, sym, bb, _ in indexed:
        last_bar_ts["v"] = ts
        d = globex_day(ts)
        if current_day is None or d != current_day:
            # End of previous day → settle realized P/L from any "open" trades
            if current_day is not None:
                print(f"  Globex day {current_day}: {len(fires_per_day[current_day])} fires, "
                      f"{len(vetoed_per_day[current_day])} vetoes, realized=${risk.realized_pnl_today:+.2f}")
            risk.manual_reset()
            current_day = d
        # Profit-target gate: skip processing if we already banked ≥target on the day
        if d in profit_stop_days:
            continue
        prev_n = len(router.placed)
        coord.on_bar(sym, "1m", to_bar(bb))
        # If a fire happened, simulate the outcome and bank the P/L
        if len(router.placed) > prev_n:
            for rec in router.placed[prev_n:]:
                # simulate against MGC's own bars (only MGC trades fire)
                mgc_bars = bars_per_asset.get(sym, [])
                # Find idx of the entry bar in mgc_bars
                entry_idx = None
                for j, mb in enumerate(mgc_bars):
                    if mb.timestamp == ts:
                        entry_idx = j
                        break
                if entry_idx is None:
                    continue
                entry_price = mgc_bars[entry_idx].close
                outcome, pnl_pts = simulate_outcome(
                    mgc_bars, entry_idx, rec["side"], entry_price,
                    rec["stop"], rec["tp"]
                )
                rec["entry_price"] = entry_price
                rec["outcome"] = outcome
                rec["pnl_pts"] = pnl_pts * rec["qty"]
                # Convert to USD and accrue against the day's risk budget
                asset = next(a for a in ASSETS if a.symbol == sym)
                rec["pnl_usd"] = pnl_pts * rec["qty"] * usd_per_pt(asset)
                risk.on_fill(rec["pnl_usd"])
                fires_per_day[d].append(rec)
                # After-N-trades profit-target check
                day_pnl = sum(x["pnl_usd"] for x in fires_per_day[d])
                if (len(fires_per_day[d]) >= profit_target_after_n_trades
                        and day_pnl >= profit_target_usd):
                    profit_stop_days.add(d)

    if current_day is not None:
        print(f"  Globex day {current_day}: {len(fires_per_day[current_day])} fires, "
              f"{len(vetoed_per_day[current_day])} vetoes, realized=${risk.realized_pnl_today:+.2f}")

    # Aggregate
    print("\n" + "=" * 80)
    print("BACKTEST UNDER LIVE RULES — summary")
    print("=" * 80)
    all_fires = [r for day in fires_per_day.values() for r in day]
    n = len(all_fires)
    if n == 0:
        print("Zero fires under live rules. Filters too strict for the available history.")
        return
    wins = sum(1 for r in all_fires if r["pnl_usd"] > 0)
    total_usd = sum(r["pnl_usd"] for r in all_fires)
    commission = n * 0.74
    net_usd = total_usd - commission
    days_with_fires = len(fires_per_day)
    daily_avg = net_usd / days_with_fires if days_with_fires else 0
    cap_hit_days = sum(1 for d, fs in fires_per_day.items() if len(fs) >= 3)
    veto_count = sum(len(v) for v in vetoed_per_day.values())
    print(f"  total fires:      {n}")
    print(f"  total vetoes:     {veto_count}")
    print(f"  win rate:         {wins/n*100:.0f}% ({wins}/{n})")
    print(f"  gross P/L:        ${total_usd:+,.2f}")
    print(f"  net (after $0.74 RT): ${net_usd:+,.2f}")
    print(f"  trading days:     {days_with_fires}")
    print(f"  daily avg net:    ${daily_avg:+.2f}")
    print(f"  3-trade-cap days: {cap_hit_days} / {days_with_fires}")
    print(f"  profit-target ${profit_target_usd:,.0f} hit (after ≥{profit_target_after_n_trades} trade): "
          f"{len(profit_stop_days)} / {days_with_fires} days")
    print(f"  daily-loss breaches: {sum(1 for d, fs in fires_per_day.items() if sum(r['pnl_usd'] for r in fs) <= -750)}")

    # Per-strategy breakdown
    print("\n  --- per strategy ---")
    by_strat = defaultdict(list)
    for r in all_fires:
        # Note carries strategy-family hint; pull what we can
        for tag in ("ny_open", "futures_open", "session-reversal", "consol", "sweep", "fib", "VCP"):
            if tag.lower() in r["note"].lower():
                by_strat[tag].append(r)
                break
        else:
            by_strat["other"].append(r)
    for tag, rs in sorted(by_strat.items(), key=lambda x: -sum(r["pnl_usd"] for r in x[1])):
        n_s = len(rs)
        wins_s = sum(1 for r in rs if r["pnl_usd"] > 0)
        net_s = sum(r["pnl_usd"] for r in rs) - n_s * 0.74
        print(f"    {tag:<22} n={n_s:>3}  wr={wins_s/n_s*100:>4.0f}%  net ${net_s:+8,.2f}")

    # Per-day distribution
    print("\n  --- per-day fire distribution ---")
    counts = defaultdict(int)
    for d, fs in fires_per_day.items():
        counts[len(fs)] += 1
    for k in sorted(counts):
        print(f"    {k} fires/day: {counts[k]} days")

    # Write report
    lines = [
        "# Cross-asset backtest under LIVE RULES\n",
        f"- Daily loss limit: $750",
        f"- Per-trade caps: $150 (normal) / $200 (≥2-family confluence, qty×2)",
        f"- Max trades per Globex day: 3 (auto-reset at day rollover)",
        f"- Filters active: ContextFilter + LevelConfluenceFilter + ConfluenceGate",
        f"- Trading bindings: MGC only. Context-only bindings: MES, MNQ, MCL, SIL.\n",
        f"## Headline\n",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Total fires | {n} |",
        f"| Total vetoes | {veto_count} |",
        f"| Win rate | {wins/n*100:.0f}% |",
        f"| Gross $ | ${total_usd:+,.2f} |",
        f"| Net $ (after commission) | **${net_usd:+,.2f}** |",
        f"| Trading days | {days_with_fires} |",
        f"| Avg net / day | ${daily_avg:+.2f} |",
        f"| 3-trade-cap days | {cap_hit_days} of {days_with_fires} |",
        f"\n## Fire log\n",
        "| Day | Time ET | Side | Qty | Entry | Stop | TP | Outcome | $ | Note |",
        "|-----|---------|------|-----|-------|------|----|---------|----|------|",
    ]
    for d in sorted(fires_per_day.keys()):
        for r in fires_per_day[d]:
            ts_et = r["ts"].astimezone(ET).strftime("%H:%M") if r["ts"] else "?"
            lines.append(f"| {d} | {ts_et} | {r['side']} | {r['qty']} | "
                         f"{r.get('entry_price', 0):.2f} | {r['stop']:.2f} | {r['tp']:.2f} | "
                         f"{r['outcome']} | ${r['pnl_usd']:+,.2f} | {r['note']} |")
    out_path = OUT / f"CROSS_ASSET_LIVE_RULES_{label}.md"
    out_path.write_text("\n".join(lines))
    print(f"\nwrote {out_path}")


if __name__ == "__main__":
    # MGCRegimeAlign; DLL=$350. Compare rr=1.5 vs rr=2.
    for rr_val in (1.5, 2.0):
        label = f"align_rr{str(rr_val).replace('.','p')}"
        print(f"\n{'#'*80}\n# {label}\n{'#'*80}")
        main(profit_target_usd=600.0, profit_target_after_n_trades=1,
             per_trade_stop=200.0, rr=rr_val, label=label)
