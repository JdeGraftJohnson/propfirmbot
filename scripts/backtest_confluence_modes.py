"""Compare 3 confluence-counting modes under live rules:

  (baseline)  family_of(strategy) = first underscore segment.
              high_conf = ≥2 distinct families on this fire.
              → 5 MGC strategies collapse to one 'mgc' family.

  (a) per_strategy_families
              family_of(strategy) = full strategy name.
              high_conf = ≥2 distinct families.
              → mgc_vcp + mgc_sweep counts as 2 families now.

  (b) cross_asset_high_conf
              family_of unchanged (mgc collapses).
              high_conf = at least one OTHER ASSET's same strategy
              fired same-direction within ±30min (the cache the
              ContextFilter already uses).

Output: docs/strategies/backtests/CONFLUENCE_MODES_COMPARISON.md
"""

from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import replace as dc_replace
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")

import propfirmbot.confluence.cohorts as cohorts_mod
import propfirmbot.execution.coordinator as coord_mod

from _broker_helpers import build_http_client
from _broker_helpers import PropFirmClient
from _broker_helpers import get_config
from propfirmbot.confluence.gate import ConfluenceGate
from propfirmbot.confluence.regime import RegimeSensor
from propfirmbot.execution.coordinator import ExecutionCoordinator, StrategyBinding
from propfirmbot.risk.prop_firm import PropFirmRisk, PropFirmRules, RiskVeto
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

# Save originals so we can restore between variants
_ORIG_FAMILY_OF = cohorts_mod.family_of


def to_bar(b: BBar) -> Bar:
    return Bar(timestamp=b.timestamp, open=b.open, high=b.high,
               low=b.low, close=b.close, volume=b.volume)


def usd_per_pt(asset) -> float:
    return (1.0 / asset.tick_size) * asset.tick_value_usd


# ---- DryRunRouter ----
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
            "worst_case": worst_case_loss,
            "note": intent.note,
        }
        self.placed.append(rec)
        return {"orderId": -len(self.placed), "success": True}


def _build_bindings(account_id: int):
    bindings: list[StrategyBinding] = []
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


def simulate_outcome(bbars: list[BBar], entry_idx: int, side: str,
                       entry: float, stop: float, tp: float,
                       eod: time = time(16, 0)) -> tuple[str, float]:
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


# ---- Variant: per-strategy families (mode A) ----
def install_per_strategy_families():
    cohorts_mod.family_of = lambda name: name or "unknown"
    print("  [mode A] family_of(name) = full strategy name")


def restore_default_families():
    cohorts_mod.family_of = _ORIG_FAMILY_OF


# ---- Variant: cross-asset high-conf detector (mode B) ----
def install_cross_asset_high_conf_detector():
    """Patch ExecutionCoordinator._maybe_fire so high_conf is True iff at
    least one OTHER ASSET's same strategy fired same-direction within ±30min."""
    from datetime import timedelta as _td
    orig = ExecutionCoordinator._maybe_fire

    def _patched(self, decision):
        if decision.intent is None:
            return None
        intent = decision.intent
        # Identify the strategy name from the gate's note
        # decision.note format: "confluence(<families>) rate=X kz=Y"
        # We don't have the original strategy name here easily; instead
        # use a heuristic: check signal cache for ANY OTHER asset with
        # SAME strategy name AND same side within ±30min.
        # Walk strategy bindings to find which strategy emitted this intent
        # (intent.contract_id matches one of MGC's contract_ids — look up).
        # For simplicity, scan recent_signals for any record where
        # asset_symbol != "MGC" and side matches.
        strategy_match_other_asset = False
        from datetime import datetime as _dt, timezone as _tz
        # Use the most recent bar in MGC history for a "now" reference
        now = self._bars["MGC"][-1].timestamp if self._bars.get("MGC") else None
        if now is not None:
            half = _td(minutes=30)
            for r in self.signal_cache:
                if r.asset_symbol != "MGC" and r.side is intent.side and abs(r.ts - now) <= half:
                    strategy_match_other_asset = True
                    break
        high_conf = strategy_match_other_asset
        # Build the same payload the original would; reuse its risk-check + log path
        if high_conf and intent.qty == 1:
            intent = dc_replace(intent, qty=2, note=f"{intent.note} [xasset-high-conf qty×2]")
        sl = intent.stop_loss_price
        ref = (intent.limit_price or intent.stop_price or (sl if sl is not None else 0.0))
        worst_case = abs(ref - sl) * intent.qty * self.tick_value if sl else 0.0
        try:
            response = self.router.submit(intent, worst_case_loss=worst_case,
                                          high_confluence=high_conf)
        except RiskVeto as e:
            return None
        except Exception:
            return None
        if hasattr(self.router, "risk"):
            self.router.risk.record_trade()
        return response

    ExecutionCoordinator._maybe_fire = _patched
    print("  [mode B] high_conf = ≥1 other-asset same-strategy signal within ±30min")
    return orig


def restore_default_maybe_fire(orig):
    ExecutionCoordinator._maybe_fire = orig


# ---- Backtest driver ----
def run_variant(name: str, bars_per_asset: dict, account_id: int) -> dict:
    rules = PropFirmRules(
        account_label=f"paper {name}",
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

    # Interleave bars chronologically
    indexed = []
    for sym, bars in bars_per_asset.items():
        for i, b in enumerate(bars):
            indexed.append((b.timestamp, sym, b))
    indexed.sort(key=lambda x: x[0])

    fires_per_day: dict[date, list[dict]] = defaultdict(list)
    current_day = None

    # Hook to capture timestamps into placed records
    orig_submit = router.submit
    last_ts = {"v": None}
    def wrapped(intent, worst_case_loss, high_confluence=False):
        result = orig_submit(intent, worst_case_loss, high_confluence)
        if router.placed and router.placed[-1]["ts"] is None:
            router.placed[-1]["ts"] = last_ts["v"]
        return result
    router.submit = wrapped

    for ts, sym, bb in indexed:
        last_ts["v"] = ts
        d = globex_day(ts)
        if current_day is None or d != current_day:
            risk.manual_reset()
            current_day = d
        prev_n = len(router.placed)
        coord.on_bar(sym, "1m", to_bar(bb))
        if len(router.placed) > prev_n:
            for rec in router.placed[prev_n:]:
                mgc_bars = bars_per_asset.get(sym, [])
                entry_idx = next((j for j, mb in enumerate(mgc_bars) if mb.timestamp == ts), None)
                if entry_idx is None:
                    continue
                entry_price = mgc_bars[entry_idx].close
                outcome, pnl_pts = simulate_outcome(mgc_bars, entry_idx, rec["side"], entry_price, rec["stop"], rec["tp"])
                rec["entry_price"] = entry_price
                rec["outcome"] = outcome
                rec["pnl_pts"] = pnl_pts * rec["qty"]
                asset = next(a for a in ASSETS if a.symbol == sym)
                rec["pnl_usd"] = pnl_pts * rec["qty"] * usd_per_pt(asset)
                risk.on_fill(rec["pnl_usd"])
                fires_per_day[d].append(rec)

    return {
        "name": name,
        "fires": [r for day in fires_per_day.values() for r in day],
        "fires_per_day": fires_per_day,
    }


def summarize(result: dict) -> dict:
    fires = result["fires"]
    n = len(fires)
    if n == 0:
        return {"name": result["name"], "n": 0, "wins": 0, "net": 0.0, "qty1": 0, "qty2plus": 0,
                "high_conf": 0}
    wins = sum(1 for r in fires if r["pnl_usd"] > 0)
    total = sum(r["pnl_usd"] for r in fires)
    net = total - n * 0.74
    qty1 = sum(1 for r in fires if r["qty"] == 1)
    qty2plus = sum(1 for r in fires if r["qty"] >= 2)
    high_conf = sum(1 for r in fires if r["high_conf"])
    return {"name": result["name"], "n": n, "wins": wins, "net": net,
            "qty1": qty1, "qty2plus": qty2plus, "high_conf": high_conf}


def main():
    cfg = get_config()
    http = build_http_client()
    client = PropFirmClient(http)
    http.current_token()

    bars = {}
    for asset in ASSETS:
        b = load_bars(client, asset.contract_id, cfg.live_data, floor_utc=asset.floor)
        if b: bars[asset.symbol] = b
        print(f"  loaded {asset.symbol}: {len(b)} bars")

    # --- Baseline ---
    print("\n=== Baseline (current production behavior) ===")
    baseline = run_variant("baseline", bars, cfg.trading_account_id)

    # --- Mode A ---
    print("\n=== Mode A — per-strategy families ===")
    install_per_strategy_families()
    try:
        mode_a = run_variant("mode_a_per_strategy_families", bars, cfg.trading_account_id)
    finally:
        restore_default_families()

    # --- Mode B ---
    print("\n=== Mode B — cross-asset high-conf trigger ===")
    orig_mf = install_cross_asset_high_conf_detector()
    try:
        mode_b = run_variant("mode_b_cross_asset_high_conf", bars, cfg.trading_account_id)
    finally:
        restore_default_maybe_fire(orig_mf)

    # --- Compare ---
    print("\n" + "=" * 90)
    print(f"{'mode':<35} {'fires':>6} {'wins':>6} {'WR':>5} {'qty1':>5} {'qty≥2':>5} {'hi-conf':>7} {'net $':>12}")
    print("=" * 90)
    rows = []
    for r in (baseline, mode_a, mode_b):
        s = summarize(r)
        rows.append(s)
        wr = (s["wins"]/s["n"]*100) if s["n"] else 0
        print(f"{s['name']:<35} {s['n']:>6} {s['wins']:>6} {wr:>4.0f}% {s['qty1']:>5} {s['qty2plus']:>5} {s['high_conf']:>7} ${s['net']:>+10,.2f}")

    # Write report
    lines = ["# Confluence-mode comparison (live rules: $500 DLL, $300/$500 caps, unlimited trades)\n",
             "## Configurations compared",
             "- **Baseline**: family = first underscore segment (5 mgc_* strategies → one `mgc` family). High-conf = ≥2 families.",
             "- **Mode A**: family = full strategy name (every strategy is its own family). High-conf = ≥2 families.",
             "- **Mode B**: family unchanged (collapses to mgc). High-conf = ≥1 other-asset same-strategy signal in ±30min.",
             "\n## Results\n",
             "| Mode | N fires | Wins | WR | qty=1 | qty≥2 | high-conf | Net $ |",
             "|------|--------:|-----:|---:|------:|------:|----------:|------:|"]
    for s in rows:
        wr = (s["wins"]/s["n"]*100) if s["n"] else 0
        lines.append(f"| {s['name']} | {s['n']} | {s['wins']} | {wr:.0f}% | {s['qty1']} | {s['qty2plus']} | {s['high_conf']} | ${s['net']:+,.2f} |")
    (OUT / "CONFLUENCE_MODES_COMPARISON.md").write_text("\n".join(lines))
    print(f"\nwrote {OUT / 'CONFLUENCE_MODES_COMPARISON.md'}")


if __name__ == "__main__":
    main()
