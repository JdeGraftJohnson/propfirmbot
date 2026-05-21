"""Re-run the live-rules backtest at 1m / 3m / 5m / 15m granularities.

Same operator config (DLL=$500, per-trade $300/$500, unlimited trades),
same filter chain. Only the bar timeframe changes.

Output: docs/strategies/backtests/GRANULARITY_COMPARISON.md
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")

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


class DryRunRouter:
    def __init__(self, risk: PropFirmRisk, allowed_account_id: int) -> None:
        self.risk = risk
        self.allowed_account_id = allowed_account_id
        self.placed: list[dict] = []

    def submit(self, intent: OrderIntent, worst_case_loss: float,
               high_confluence: bool = False) -> dict:
        from propfirmbot.execution.order_router import WrongAccountError
        if intent.account_id != self.allowed_account_id:
            raise WrongAccountError("wrong account")
        delta = intent.qty if intent.side is Side.BUY else -intent.qty
        self.risk.check_order(net_position_after=delta,
                              worst_case_loss=worst_case_loss,
                              high_confluence=high_confluence)
        rec = {
            "ts": None,
            "contract_id": intent.contract_id,
            "side": intent.side.value,
            "qty": intent.qty,
            "stop": intent.stop_loss_price,
            "tp": intent.take_profit_price,
            "high_conf": high_confluence,
            "note": intent.note,
        }
        self.placed.append(rec)
        return {"orderId": -len(self.placed), "success": True}


def _build_bindings(account_id):
    bindings = []
    for asset in ASSETS:
        is_trading = asset.symbol == "MGC"
        aid = account_id if is_trading else 0
        for strat in (
            BigDaddyMaxORB(account_id=aid, contract_id=asset.contract_id, qty=1, rr=3.0),
            MGCConsolidation(account_id=aid, contract_id=asset.contract_id, qty=1, rr=3.0),
            MGCSessionReversal(account_id=aid, contract_id=asset.contract_id, qty=1, rr=3.0, rev_pts=asset.sess_rev_pts),
            MGCLiquiditySweep(account_id=aid, contract_id=asset.contract_id, qty=1, rr=3.0, min_pts=asset.sweep_min_pts),
            MGCFibonacci(account_id=aid, contract_id=asset.contract_id, qty=1, rr=3.0, touch_pts=asset.fib_touch_pts),
            MGCVCP(account_id=aid, contract_id=asset.contract_id, qty=1, rr=3.0, range_pts=asset.cons_range_pts),
        ):
            bindings.append(StrategyBinding(strat, asset.symbol, is_trading))
    return bindings


def globex_day(ts: datetime) -> date:
    local = ts.astimezone(ET)
    return local.date() + timedelta(days=1) if local.hour >= 18 else local.date()


def simulate_outcome(bbars, entry_idx, side, entry, stop, tp, eod=time(16, 0)):
    is_long = side == "BUY"
    entry_date = bbars[entry_idx].timestamp.astimezone(ET).date()
    for j in range(entry_idx + 1, len(bbars)):
        b = bbars[j]
        local = b.timestamp.astimezone(ET)
        if local.date() != entry_date or local.time() >= eod:
            return "eod", (b.close - entry) if is_long else (entry - b.close)
        if is_long:
            if b.low <= stop:    return "sl", stop - entry
            if b.high >= tp:     return "tp", tp - entry
        else:
            if b.high >= stop:   return "sl", entry - stop
            if b.low <= tp:      return "tp", entry - tp
    last = bbars[-1]
    return "open", (last.close - entry) if is_long else (entry - last.close)


def run_at_granularity(unit_number: int, account_id: int) -> dict:
    cfg = get_config()
    http = build_http_client()
    client = PropFirmClient(http)
    http.current_token()

    bars_per_asset = {}
    for asset in ASSETS:
        b = load_bars(client, asset.contract_id, cfg.live_data,
                       floor_utc=asset.floor, unit_number=unit_number)
        if b: bars_per_asset[asset.symbol] = b

    rules = PropFirmRules(
        account_label=f"paper {unit_number}m",
        daily_loss_limit=500.0,
        trailing_max_drawdown=2_000.0,
        max_contracts=5,
        eod_flat_required=False,
        starting_balance=50_000.0,
        max_loss_per_trade=300.0,
        max_loss_per_trade_high_conf=500.0,
        max_trades_per_session=10_000,
    )
    risk = PropFirmRisk(rules=rules)
    sensor = RegimeSensor(risk)
    gate = ConfluenceGate()
    router = DryRunRouter(risk=risk, allowed_account_id=account_id)
    coord = ExecutionCoordinator(
        bindings=_build_bindings(account_id),
        gate=gate, sensor=sensor, router=router,
        tick_value_per_contract=usd_per_pt(next(a for a in ASSETS if a.symbol == "MGC")),
        skip_startup_audit=True,
        primary_symbol="MGC",
    )

    indexed = []
    for sym, bars in bars_per_asset.items():
        for b in bars:
            indexed.append((b.timestamp, sym, b))
    indexed.sort(key=lambda x: x[0])

    fires_per_day = defaultdict(list)
    current_day = None
    orig = router.submit
    last_ts = {"v": None}
    def wrapped(intent, worst_case_loss, high_confluence=False):
        result = orig(intent, worst_case_loss, high_confluence)
        if router.placed and router.placed[-1]["ts"] is None:
            router.placed[-1]["ts"] = last_ts["v"]
        return result
    router.submit = wrapped

    label = f"{unit_number}m"
    for ts, sym, bb in indexed:
        last_ts["v"] = ts
        d = globex_day(ts)
        if current_day is None or d != current_day:
            risk.manual_reset()
            current_day = d
        prev_n = len(router.placed)
        coord.on_bar(sym, label, to_bar(bb))
        if len(router.placed) > prev_n:
            for rec in router.placed[prev_n:]:
                mgc_bars = bars_per_asset.get(sym, [])
                idx = next((j for j, mb in enumerate(mgc_bars) if mb.timestamp == ts), None)
                if idx is None: continue
                entry = mgc_bars[idx].close
                outcome, pnl_pts = simulate_outcome(mgc_bars, idx, rec["side"], entry, rec["stop"], rec["tp"])
                rec["entry"] = entry
                rec["outcome"] = outcome
                rec["pnl_pts"] = pnl_pts * rec["qty"]
                asset = next(a for a in ASSETS if a.symbol == sym)
                rec["pnl_usd"] = pnl_pts * rec["qty"] * usd_per_pt(asset)
                risk.on_fill(rec["pnl_usd"])
                fires_per_day[d].append(rec)

    fires = [r for day in fires_per_day.values() for r in day]
    bars_total = sum(len(b) for b in bars_per_asset.values())
    n = len(fires)
    if n == 0:
        return {"granularity": label, "bars": bars_total, "n": 0, "wins": 0,
                 "net": 0.0, "tp": 0, "sl": 0, "eod": 0, "trading_days": 0,
                 "qty2plus": 0, "max_day_fires": 0}
    wins = sum(1 for r in fires if r["pnl_usd"] > 0)
    tp = sum(1 for r in fires if r["outcome"] == "tp")
    sl = sum(1 for r in fires if r["outcome"] == "sl")
    eod = sum(1 for r in fires if r["outcome"] == "eod")
    total = sum(r["pnl_usd"] for r in fires)
    net = total - n * 0.74
    qty2plus = sum(1 for r in fires if r["qty"] >= 2)
    max_day = max(len(v) for v in fires_per_day.values()) if fires_per_day else 0
    return {"granularity": label, "bars": bars_total, "n": n, "wins": wins,
             "net": net, "tp": tp, "sl": sl, "eod": eod,
             "trading_days": len(fires_per_day),
             "qty2plus": qty2plus, "max_day_fires": max_day,
             "fires": fires}


def main():
    cfg = get_config()
    rows = []
    for unit_n in (1, 3, 5, 15):
        print(f"\n=== {unit_n}m granularity ===")
        s = run_at_granularity(unit_n, cfg.trading_account_id)
        rows.append(s)
        wr = (s["wins"]/s["n"]*100) if s["n"] else 0
        print(f"  bars={s['bars']:,}  fires={s['n']}  wins={s['wins']} ({wr:.0f}%)  "
              f"TP/SL/EOD={s['tp']}/{s['sl']}/{s['eod']}  qty≥2={s['qty2plus']}  net=${s['net']:+,.2f}")

    print("\n" + "=" * 100)
    print(f"{'gran':<6} {'bars':>9} {'fires':>6} {'WR':>5} {'TP':>4} {'SL':>4} {'EOD':>4} "
          f"{'qty≥2':>6} {'days w/fires':>13} {'max/day':>8} {'net $':>12}")
    print("=" * 100)
    for s in rows:
        wr = (s["wins"]/s["n"]*100) if s["n"] else 0
        print(f"{s['granularity']:<6} {s['bars']:>9,} {s['n']:>6} {wr:>4.0f}% "
              f"{s['tp']:>4} {s['sl']:>4} {s['eod']:>4} {s['qty2plus']:>6} "
              f"{s['trading_days']:>13} {s['max_day_fires']:>8} ${s['net']:>+10,.2f}")

    lines = ["# Granularity comparison — live-rules backtest at 1m / 3m / 5m / 15m\n",
             "Operator config: DLL=$500, per-trade $300/$500, unlimited trades. "
             "Filter stack on (Context + Level + Gate). EMA tracking but not filtering.\n",
             "## Results\n",
             "| Granularity | Bars | Fires | WR | TP | SL | EOD | qty≥2 | Days w/ fires | Max fires/day | Net $ |",
             "|------------|-----:|------:|---:|----|----|----|------:|---------------:|--------------:|------:|"]
    for s in rows:
        wr = (s["wins"]/s["n"]*100) if s["n"] else 0
        lines.append(f"| {s['granularity']} | {s['bars']:,} | {s['n']} | {wr:.0f}% | "
                     f"{s['tp']} | {s['sl']} | {s['eod']} | {s['qty2plus']} | "
                     f"{s['trading_days']} | {s['max_day_fires']} | ${s['net']:+,.2f} |")
    lines.append("\n## Caveats\n")
    lines.append("- Strategies are tuned for 1-min bars. Coarser timeframes degrade pattern detection: "
                 "BDM ORB's 09:30–09:45 window is 5 bars at 3m, 3 bars at 5m, **1 bar at 15m** (degenerate).")
    lines.append("- ConsolidationTracker tier promotion is time-based (minutes elapsed), so it works "
                 "across granularities. But mgc_liquidity_sweep `lookback=20` is bar-count, so 20×N min "
                 "scales: 20m→60m→100m→300m of lookback respectively.")
    lines.append("- Forward-scan TP/SL precision degrades on coarser bars; same-bar TP+SL ambiguity widens.")
    (OUT / "GRANULARITY_COMPARISON.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
