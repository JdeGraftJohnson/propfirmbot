"""3×3 grid for MGC longs only, 3m/5m/15m × 1:1/2:1/3:1 R:R.

Operator config:
  - daily_loss_limit = $350
  - max_trades_per_session = 5
  - Globex day boundary at 18:00 ET → reset at next 18:00
  - SELL intents from any strategy are dropped before the gate
  - Cross-asset context-only bindings still feed the SignalCache

Output: docs/strategies/backtests/MGC_LONGS_GRID_3x3.md
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import date, datetime, time, timedelta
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
        self.placed.append({
            "ts": None, "contract_id": intent.contract_id,
            "side": intent.side.value, "qty": intent.qty,
            "stop": intent.stop_loss_price, "tp": intent.take_profit_price,
            "high_conf": high_confluence, "note": intent.note,
        })
        return {"orderId": -len(self.placed), "success": True}


def _wrap_long_only(strategy):
    """Patch a strategy so its on_bar returns None on any SELL intent."""
    orig = strategy.on_bar
    def long_only(timeframe, bar):
        intent = orig(timeframe, bar)
        if intent is None or intent.side is Side.BUY:
            return intent
        return None
    strategy.on_bar = long_only
    return strategy


def _build_bindings(account_id, rr: float):
    bindings = []
    for asset in ASSETS:
        is_trading = asset.symbol == "MGC"
        aid = account_id if is_trading else 0
        for strat in (
            BigDaddyMaxORB(account_id=aid, contract_id=asset.contract_id, qty=1, rr=rr),
            MGCConsolidation(account_id=aid, contract_id=asset.contract_id, qty=1, rr=rr),
            MGCSessionReversal(account_id=aid, contract_id=asset.contract_id, qty=1, rr=rr, rev_pts=asset.sess_rev_pts),
            MGCLiquiditySweep(account_id=aid, contract_id=asset.contract_id, qty=1, rr=rr, min_pts=asset.sweep_min_pts),
            MGCFibonacci(account_id=aid, contract_id=asset.contract_id, qty=1, rr=rr, touch_pts=asset.fib_touch_pts),
            MGCVCP(account_id=aid, contract_id=asset.contract_id, qty=1, rr=rr, range_pts=asset.cons_range_pts),
        ):
            # Long-only filter applies to MGC trading bindings AND the cross-asset
            # context-only bindings (so cached context signals are also long-only).
            _wrap_long_only(strat)
            bindings.append(StrategyBinding(strat, asset.symbol, is_trading))
    return bindings


def globex_day(ts):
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


def run_cell(unit_n: int, rr: float, account_id: int, bars_per_asset: dict) -> dict:
    rules = PropFirmRules(
        account_label=f"paper longs {unit_n}m rr={rr}",
        daily_loss_limit=350.0,
        trailing_max_drawdown=2_000.0,
        max_contracts=5,
        eod_flat_required=False,
        starting_balance=50_000.0,
        max_loss_per_trade=300.0,
        max_loss_per_trade_high_conf=500.0,
        max_trades_per_session=5,           # operator: 5 trades / Globex day
    )
    risk = PropFirmRisk(rules=rules)
    sensor = RegimeSensor(risk)
    gate = ConfluenceGate()
    router = DryRunRouter(risk=risk, allowed_account_id=account_id)
    coord = ExecutionCoordinator(
        bindings=_build_bindings(account_id, rr=rr),
        gate=gate, sensor=sensor, router=router,
        tick_value_per_contract=usd_per_pt(next(a for a in ASSETS if a.symbol == "MGC")),
        skip_startup_audit=True, primary_symbol="MGC",
    )

    indexed = []
    for sym, bars in bars_per_asset.items():
        for b in bars:
            indexed.append((b.timestamp, sym, b))
    indexed.sort(key=lambda x: x[0])

    fires_per_day: dict[date, list[dict]] = defaultdict(list)
    current_day = None
    last_ts = {"v": None}
    orig = router.submit
    def wrapped(intent, worst_case_loss, high_confluence=False):
        result = orig(intent, worst_case_loss, high_confluence)
        if router.placed and router.placed[-1]["ts"] is None:
            router.placed[-1]["ts"] = last_ts["v"]
        return result
    router.submit = wrapped

    label = f"{unit_n}m"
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
                rec["entry"] = entry; rec["outcome"] = outcome
                rec["pnl_pts"] = pnl_pts * rec["qty"]
                asset = next(a for a in ASSETS if a.symbol == sym)
                rec["pnl_usd"] = pnl_pts * rec["qty"] * usd_per_pt(asset)
                risk.on_fill(rec["pnl_usd"])
                fires_per_day[d].append(rec)

    fires = [r for day in fires_per_day.values() for r in day]
    n = len(fires)
    if n == 0:
        return {"granularity": label, "rr": rr, "n": 0, "wins": 0, "tp": 0, "sl": 0, "eod": 0,
                "qty2plus": 0, "net": 0.0, "trading_days": 0, "max_per_day": 0,
                "cap_hit_days": 0}
    wins = sum(1 for r in fires if r["pnl_usd"] > 0)
    tp = sum(1 for r in fires if r["outcome"] == "tp")
    sl = sum(1 for r in fires if r["outcome"] == "sl")
    eod = sum(1 for r in fires if r["outcome"] == "eod")
    qty2 = sum(1 for r in fires if r["qty"] >= 2)
    total = sum(r["pnl_usd"] for r in fires)
    return {"granularity": label, "rr": rr, "n": n, "wins": wins,
            "tp": tp, "sl": sl, "eod": eod, "qty2plus": qty2,
            "net": total - n * 0.74,
            "trading_days": len(fires_per_day),
            "max_per_day": max(len(v) for v in fires_per_day.values()),
            "cap_hit_days": sum(1 for v in fires_per_day.values() if len(v) >= 5),
            "fires": fires}


def main():
    cfg = get_config()
    http = build_http_client()
    client = PropFirmClient(http)
    http.current_token()

    granularities = (3, 5, 15)
    rrs = (1.0, 2.0, 3.0)

    bars_by_gran = {}
    for u in granularities:
        bars_by_gran[u] = {}
        for asset in ASSETS:
            b = load_bars(client, asset.contract_id, cfg.live_data,
                           floor_utc=asset.floor, unit_number=u)
            if b: bars_by_gran[u][asset.symbol] = b
        print(f"  {u}m total bars across all assets: {sum(len(v) for v in bars_by_gran[u].values()):,}")

    print(f"\nrunning 3×3 grid (MGC LONGS only, DLL=$350, max 5 trades/day)...")
    grid: dict[tuple[int, float], dict] = {}
    for u in granularities:
        for rr in rrs:
            print(f"  {u}m × {rr:.0f}:1 ...")
            grid[(u, rr)] = run_cell(u, rr, cfg.trading_account_id, bars_by_gran[u])

    print("\n" + "=" * 100)
    print(f"{'gran':<6} {'rr':<5} {'fires':>6} {'wins':>5} {'WR':>5} {'TP':>4} {'SL':>4} {'EOD':>4} "
          f"{'qty≥2':>6} {'days':>5} {'cap':>4} {'net $':>12}")
    print("=" * 100)
    rows = []
    for u in granularities:
        for rr in rrs:
            s = grid[(u, rr)]
            wr = (s["wins"]/s["n"]*100) if s["n"] else 0
            print(f"{s['granularity']:<6} {s['rr']:.0f}:1{'':<2} {s['n']:>6} {s['wins']:>5} {wr:>4.0f}% "
                  f"{s['tp']:>4} {s['sl']:>4} {s['eod']:>4} {s['qty2plus']:>6} {s['trading_days']:>5} "
                  f"{s['cap_hit_days']:>4} ${s['net']:>+10,.2f}")
            rows.append(s)

    best = max(grid.values(), key=lambda x: x["net"])
    print(f"\n  best cell: {best['granularity']} × {best['rr']:.0f}:1  →  ${best['net']:+,.2f} "
          f"(n={best['n']}, wr={best['wins']/best['n']*100 if best['n'] else 0:.0f}%, qty≥2={best['qty2plus']}, "
          f"cap-hit-days={best['cap_hit_days']})")

    # Markdown
    lines = ["# MGC LONGS-only — 3×3 granularity × R:R grid\n",
             "Live-rules config:",
             "- DLL = $350 / Globex day (18:00 ET → 17:00 ET, reset at 18:00)",
             "- Max 5 trades / Globex day (manual reset enforced — but auto-reset at day boundary in this backtest)",
             "- Per-trade caps: $300 normal / $500 high-conf (≥2 family)",
             "- Long-only: every strategy's SELL intent is dropped pre-gate",
             "- Cross-asset context-only bindings (MES/MNQ/MCL/SIL) also long-only",
             "- Filter stack: ContextFilter + LevelConfluenceFilter + ConfluenceGate\n",
             "## Net $ grid\n",
             "| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |",
             "|---------------------|----:|----:|----:|"]
    for u in granularities:
        cells = [grid[(u, rr)]["net"] for rr in rrs]
        lines.append(f"| {u}m | ${cells[0]:+,.2f} | ${cells[1]:+,.2f} | ${cells[2]:+,.2f} |")

    lines.append("\n## Trade count per cell\n")
    lines.append("| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |")
    lines.append("|---------------------|----:|----:|----:|")
    for u in granularities:
        cells = [grid[(u, rr)]["n"] for rr in rrs]
        lines.append(f"| {u}m | {cells[0]} | {cells[1]} | {cells[2]} |")

    lines.append("\n## Win rate per cell\n")
    lines.append("| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |")
    lines.append("|---------------------|----:|----:|----:|")
    for u in granularities:
        cells = []
        for rr in rrs:
            c = grid[(u, rr)]
            cells.append(f"{c['wins']/c['n']*100:.0f}%" if c["n"] else "—")
        lines.append(f"| {u}m | {cells[0]} | {cells[1]} | {cells[2]} |")

    lines.append("\n## Cap-hit days (5 trades reached) per cell\n")
    lines.append("| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |")
    lines.append("|---------------------|----:|----:|----:|")
    for u in granularities:
        cells = [grid[(u, rr)]["cap_hit_days"] for rr in rrs]
        lines.append(f"| {u}m | {cells[0]} | {cells[1]} | {cells[2]} |")

    lines.append(f"\n## Best cell\n\n**{best['granularity']} bars × {best['rr']:.0f}:1 R:R** "
                 f"= **${best['net']:+,.2f} net**  (n={best['n']}, "
                 f"wr={best['wins']/best['n']*100 if best['n'] else 0:.0f}%, "
                 f"qty≥2={best['qty2plus']}, "
                 f"cap-hit-days={best['cap_hit_days']}/{best['trading_days']})")
    (OUT / "MGC_LONGS_GRID_3x3.md").write_text("\n".join(lines))
    print(f"\nwrote {OUT / 'MGC_LONGS_GRID_3x3.md'}")


if __name__ == "__main__":
    main()
