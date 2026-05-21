"""16-cell windowed sweep on MGC, vcp-only with MES vcp confluence.

Dimensions:
  time_mode  ∈ {custom_3w, ict_kz_only}
  pattern_tf ∈ {5m, 15m}
  entry_tf   ∈ {1m, 5m}     # for forward-scan TP/SL precision
  lookback   ∈ {30d, 45d}

Active strategies:
  - MGC trading binding: mgc_vcp only
  - MES context-only:    mgc_vcp only (populates SignalCache for ContextFilter)

Operator caps:
  - DLL = $400 / 23h Globex day
  - Max 5 trades / 23h day
  - Per-trade $300 / $500 high-conf
  - RR = 3:1, long & short
  - Filter stack on (Context + Level + ConfluenceGate)

Output: docs/strategies/backtests/CUSTOM_WINDOWS_GRID.md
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
from propfirmbot.indicators.killzones import ALL_KILLZONES
from propfirmbot.risk.prop_firm import PropFirmRisk, PropFirmRules
from propfirmbot.strategy.base import Bar, OrderIntent, Side
from propfirmbot.strategy.mgc_vcp import MGCVCP

from backtest_lib import BBar, ET, load_bars
from backtest_all import ASSETS

OUT = Path(__file__).resolve().parent.parent / "docs" / "strategies" / "backtests"

# Custom 3-window definitions (ET)
CUSTOM_WINDOWS = [
    (time( 8, 0), time( 9, 0), "08-09"),
    (time(18, 0), time(19, 0), "18-19"),
    (time(21, 0), time(22, 0), "21-22"),
]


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

    def submit(self, intent, worst_case_loss, high_confluence=False):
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


def _build_bindings(account_id):
    """Only vcp on MGC (trading) + vcp on MES (context-only)."""
    mgc = next(a for a in ASSETS if a.symbol == "MGC")
    mes = next(a for a in ASSETS if a.symbol == "MES")
    return [
        StrategyBinding(
            MGCVCP(account_id=account_id, contract_id=mgc.contract_id, qty=1, rr=3.0,
                    range_pts=mgc.cons_range_pts),
            "MGC", is_trading=True),
        StrategyBinding(
            MGCVCP(account_id=0, contract_id=mes.contract_id, qty=1, rr=3.0,
                    range_pts=mes.cons_range_pts),
            "MES", is_trading=False),
    ]


def globex_day(ts):
    local = ts.astimezone(ET)
    return local.date() + timedelta(days=1) if local.hour >= 18 else local.date()


def in_custom_windows(ts: datetime) -> tuple[bool, time | None]:
    """Returns (in_window, window_end_time_for_force_flat)."""
    local = ts.astimezone(ET).time()
    for start, end, _ in CUSTOM_WINDOWS:
        if start <= local < end:
            return True, end
    return False, None


def in_ict_killzones(ts: datetime) -> tuple[bool, time | None]:
    for kz in ALL_KILLZONES:
        if kz.contains(ts):
            return True, kz.end
    return False, None


def simulate_outcome_with_window_close(
        bbars, entry_idx, side, entry, stop, tp,
        window_end: time | None,
        force_flat_at_kz_end: bool,
        eod=time(16, 0)):
    """Forward-scan TP/SL, force EOD at window_end if set, fall back to 16:00."""
    is_long = side == "BUY"
    entry_date = bbars[entry_idx].timestamp.astimezone(ET).date()
    for j in range(entry_idx + 1, len(bbars)):
        b = bbars[j]
        local = b.timestamp.astimezone(ET)
        if local.date() != entry_date or local.time() >= eod:
            return "eod", (b.close - entry) if is_long else (entry - b.close)
        if force_flat_at_kz_end and window_end is not None and local.time() >= window_end:
            return "window_close", (b.close - entry) if is_long else (entry - b.close)
        if is_long:
            if b.low <= stop:    return "sl", stop - entry
            if b.high >= tp:     return "tp", tp - entry
        else:
            if b.high >= stop:   return "sl", entry - stop
            if b.low <= tp:      return "tp", entry - tp
    last = bbars[-1]
    return "open", (last.close - entry) if is_long else (entry - last.close)


def filter_lookback(bars: list[BBar], days: int) -> list[BBar]:
    if not bars: return bars
    cutoff = bars[-1].timestamp - timedelta(days=days)
    return [b for b in bars if b.timestamp >= cutoff]


def run_cell(time_mode: str, pattern_tf: int, entry_tf: int, lookback_days: int,
              account_id: int, all_bars: dict[int, dict]) -> dict:
    rules = PropFirmRules(
        account_label=f"paper win {time_mode} p{pattern_tf}m e{entry_tf}m {lookback_days}d",
        daily_loss_limit=400.0,
        trailing_max_drawdown=2_000.0,
        max_contracts=5,
        eod_flat_required=False,
        starting_balance=50_000.0,
        max_loss_per_trade=300.0,
        max_loss_per_trade_high_conf=500.0,
        max_trades_per_session=5,
    )
    risk = PropFirmRisk(rules=rules)
    sensor = RegimeSensor(risk)
    gate = ConfluenceGate()
    router = DryRunRouter(risk=risk, allowed_account_id=account_id)
    coord = ExecutionCoordinator(
        bindings=_build_bindings(account_id),
        gate=gate, sensor=sensor, router=router,
        tick_value_per_contract=usd_per_pt(next(a for a in ASSETS if a.symbol == "MGC")),
        skip_startup_audit=True, primary_symbol="MGC",
    )

    pattern_bars = {sym: filter_lookback(all_bars[pattern_tf].get(sym, []), lookback_days)
                     for sym in ("MGC", "MES")}
    entry_bars   = {sym: filter_lookback(all_bars[entry_tf].get(sym, []), lookback_days)
                     for sym in ("MGC",)}  # only need MGC for the entry-tf simulator

    # Window predicate
    in_window = in_custom_windows if time_mode == "custom_3w" else in_ict_killzones

    # Drive on PATTERN-TF bars only, interleaved chronologically across MGC + MES
    indexed = []
    for sym, bars in pattern_bars.items():
        for b in bars:
            indexed.append((b.timestamp, sym, b))
    indexed.sort(key=lambda x: x[0])

    fires_per_day: dict[date, list[dict]] = defaultdict(list)
    current_day = None
    last_ts = {"v": None}
    orig_submit = router.submit
    def wrapped(intent, worst_case_loss, high_confluence=False):
        result = orig_submit(intent, worst_case_loss, high_confluence)
        if router.placed and router.placed[-1]["ts"] is None:
            router.placed[-1]["ts"] = last_ts["v"]
        return result
    router.submit = wrapped

    label = f"{pattern_tf}m"
    skipped_window = 0
    for ts, sym, bb in indexed:
        last_ts["v"] = ts
        d = globex_day(ts)
        if current_day is None or d != current_day:
            risk.manual_reset()
            current_day = d
        # Window gate: only allow strategy.on_bar inside the configured window.
        # (Tracker updates still happen — coordinator updates levels/ema regardless.)
        in_w, window_end = in_window(ts)
        if not in_w:
            # Update trackers so PDH/PDL/EMA stay current, but don't run strategies.
            history = coord._bars.setdefault(sym, [])
            history.append(to_bar(bb))
            if len(history) > 1000: del history[:-1000]
            from propfirmbot.indicators.levels import LevelTracker
            from propfirmbot.indicators.ema import EMATracker
            coord.levels.setdefault(sym, LevelTracker()).on_bar(to_bar(bb))
            coord.emas.setdefault(sym, EMATracker()).on_bar(to_bar(bb))
            skipped_window += 1
            continue
        prev_n = len(router.placed)
        coord.on_bar(sym, label, to_bar(bb))
        if len(router.placed) > prev_n:
            for rec in router.placed[prev_n:]:
                # Use entry-TF bars for forward-scan TP/SL.
                etf_bars = entry_bars.get(sym, [])
                if not etf_bars:
                    continue
                # Find entry bar in entry-tf bars at-or-after the pattern-tf bar's ts.
                entry_idx = next((j for j, mb in enumerate(etf_bars) if mb.timestamp >= ts), None)
                if entry_idx is None:
                    continue
                entry = etf_bars[entry_idx].close
                outcome, pnl_pts = simulate_outcome_with_window_close(
                    etf_bars, entry_idx, rec["side"], entry, rec["stop"], rec["tp"],
                    window_end=window_end,
                    force_flat_at_kz_end=True,  # both modes force-flat at window end
                )
                rec["entry"] = entry; rec["outcome"] = outcome
                rec["pnl_pts"] = pnl_pts * rec["qty"]
                asset = next(a for a in ASSETS if a.symbol == sym)
                rec["pnl_usd"] = pnl_pts * rec["qty"] * usd_per_pt(asset)
                risk.on_fill(rec["pnl_usd"])
                fires_per_day[d].append(rec)

    fires = [r for day in fires_per_day.values() for r in day]
    n = len(fires)
    if n == 0:
        return {"time_mode": time_mode, "pattern_tf": pattern_tf, "entry_tf": entry_tf,
                "lookback_days": lookback_days,
                "n": 0, "wins": 0, "tp": 0, "sl": 0, "eod": 0, "win_close": 0,
                "qty2plus": 0, "net": 0.0, "trading_days": 0, "max_per_day": 0,
                "cap_hit_days": 0, "skipped_window": skipped_window}
    wins = sum(1 for r in fires if r["pnl_usd"] > 0)
    tp = sum(1 for r in fires if r["outcome"] == "tp")
    sl = sum(1 for r in fires if r["outcome"] == "sl")
    eod = sum(1 for r in fires if r["outcome"] == "eod")
    win_close = sum(1 for r in fires if r["outcome"] == "window_close")
    qty2 = sum(1 for r in fires if r["qty"] >= 2)
    total = sum(r["pnl_usd"] for r in fires)
    return {
        "time_mode": time_mode, "pattern_tf": pattern_tf, "entry_tf": entry_tf,
        "lookback_days": lookback_days,
        "n": n, "wins": wins, "tp": tp, "sl": sl, "eod": eod, "win_close": win_close,
        "qty2plus": qty2, "net": total - n * 0.74,
        "trading_days": len(fires_per_day),
        "max_per_day": max(len(v) for v in fires_per_day.values()),
        "cap_hit_days": sum(1 for v in fires_per_day.values() if len(v) >= 5),
        "skipped_window": skipped_window,
    }


def main():
    cfg = get_config()
    http = build_http_client()
    client = PropFirmClient(http)
    http.current_token()

    needed_tfs = (1, 5, 15)
    all_bars: dict[int, dict] = {}
    for u in needed_tfs:
        all_bars[u] = {}
        for asset in ASSETS:
            if asset.symbol not in ("MGC", "MES"):
                continue
            b = load_bars(client, asset.contract_id, cfg.live_data,
                           floor_utc=asset.floor, unit_number=u)
            if b: all_bars[u][asset.symbol] = b
        print(f"  loaded {u}m bars: " +
              ", ".join(f"{sym}={len(v)}" for sym, v in all_bars[u].items()))

    cells = []
    for time_mode in ("custom_3w", "ict_kz_only"):
        for pattern_tf in (5, 15):
            for entry_tf in (1, 5):
                for lookback_days in (30, 45):
                    cells.append((time_mode, pattern_tf, entry_tf, lookback_days))

    print(f"\nrunning {len(cells)} cells (vcp-only with MES vcp confluence)...")
    results = []
    for c in cells:
        print(f"  {c[0]:<12}  pattern={c[1]}m  entry={c[2]}m  lookback={c[3]}d ...")
        results.append(run_cell(*c, cfg.trading_account_id, all_bars))

    print("\n" + "=" * 130)
    print(f"{'time_mode':<12} {'patt':<5} {'entry':<6} {'lookbk':<6} {'fires':>6} {'wins':>5} {'WR':>5} "
          f"{'TP':>3} {'SL':>3} {'EOD':>3} {'WC':>3} {'q≥2':>4} {'days':>5} {'cap':>4} {'net $':>10}")
    print("=" * 130)
    for s in results:
        wr = (s["wins"]/s["n"]*100) if s["n"] else 0
        print(f"{s['time_mode']:<12} {s['pattern_tf']}m{'':<3} {s['entry_tf']}m{'':<4} "
              f"{s['lookback_days']}d{'':<3} {s['n']:>6} {s['wins']:>5} {wr:>4.0f}% "
              f"{s['tp']:>3} {s['sl']:>3} {s['eod']:>3} {s['win_close']:>3} {s['qty2plus']:>4} "
              f"{s['trading_days']:>5} {s['cap_hit_days']:>4} ${s['net']:>+8,.2f}")

    # Aggregate by time_mode
    print("\n  --- aggregate by time_mode ---")
    for mode in ("custom_3w", "ict_kz_only"):
        sub = [r for r in results if r["time_mode"] == mode]
        n = sum(r["n"] for r in sub)
        wins = sum(r["wins"] for r in sub)
        net = sum(r["net"] for r in sub)
        print(f"    {mode:<14}  total fires={n}  wins={wins}  ({wins/n*100 if n else 0:.0f}% WR)  total net=${net:+,.2f}")

    # Best cell
    best = max(results, key=lambda r: r["net"])
    print(f"\n  best cell: {best['time_mode']} pattern={best['pattern_tf']}m entry={best['entry_tf']}m "
          f"lookback={best['lookback_days']}d → ${best['net']:+,.2f}")

    # Markdown
    lines = ["# Custom-windows × MES-vcp-confluence sweep (vcp-only)\n",
             "## Spec",
             "- Trading: only `mgc_vcp` on MGC. Context-only: `mgc_vcp` on MES.",
             "- ContextFilter for vcp = require MES vcp same-direction within ±30min.",
             "- DLL=$400/23h Globex day. Max 5 trades/day. Per-trade $300/$500. RR=3:1. Long+short.",
             "- Custom 3-window: 08:00-09:00, 18:00-19:00, 21:00-22:00 ET.",
             "- ICT killzones: Asian, London, NY, LondonClose, FuturesOpen.",
             "- Entries+exits forced into the active window via window_close outcome.",
             "- Pattern TF drives strategy.on_bar; Entry TF used for forward-scan TP/SL precision.\n",
             "## Results matrix\n",
             "| Mode | Pattern TF | Entry TF | Lookback | N | Wins | WR | TP | SL | EOD | WC | qty≥2 | Days | Cap-hit | Net $ |",
             "|------|-----------|----------|----------|---|------|----|----|----|----|----|------|------|---------|-------|"]
    for s in results:
        wr = (s["wins"]/s["n"]*100) if s["n"] else 0
        lines.append(f"| {s['time_mode']} | {s['pattern_tf']}m | {s['entry_tf']}m | {s['lookback_days']}d | "
                     f"{s['n']} | {s['wins']} | {wr:.0f}% | {s['tp']} | {s['sl']} | {s['eod']} | {s['win_close']} | "
                     f"{s['qty2plus']} | {s['trading_days']} | {s['cap_hit_days']} | ${s['net']:+,.2f} |")
    lines.append(f"\n## Aggregate by time-mode\n")
    for mode in ("custom_3w", "ict_kz_only"):
        sub = [r for r in results if r["time_mode"] == mode]
        n = sum(r["n"] for r in sub); wins = sum(r["wins"] for r in sub); net = sum(r["net"] for r in sub)
        lines.append(f"- **{mode}**: {n} total fires, {wins} wins ({wins/n*100 if n else 0:.0f}% WR), total net **${net:+,.2f}** (across 8 cells)")
    lines.append(f"\n## Best cell\n\n**{best['time_mode']}** pattern={best['pattern_tf']}m entry={best['entry_tf']}m lookback={best['lookback_days']}d → **${best['net']:+,.2f}** (n={best['n']}, wr={best['wins']/best['n']*100 if best['n'] else 0:.0f}%)\n")
    lines.append("## Caveats\n")
    lines.append("- VCP-only restricts the strategy universe. Trade volume will be much lower than the multi-strategy runs.")
    lines.append("- Custom 3-window mode (~3hr/day) vs ICT killzones (~14hr/day) — expect a 4-5× volume gap before this constraint.")
    lines.append("- MES vcp confluence requires MES vcp to fire same-direction within ±30min — additional ~50-70% reduction.")
    lines.append("- Entries+exits in 1-hour windows at 3:1 RR: most trades will exit by `window_close` rather than TP/SL.")
    lines.append("- Sample sizes will be small. N usually < 20 per cell.\n")
    (OUT / "CUSTOM_WINDOWS_GRID.md").write_text("\n".join(lines))
    print(f"\nwrote {OUT / 'CUSTOM_WINDOWS_GRID.md'}")


if __name__ == "__main__":
    main()
