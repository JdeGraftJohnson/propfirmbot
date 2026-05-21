"""Backtest the DXY-confluence ORB on MGC.

Replays 15-minute bars through `strategy.dxy_orb.DxyConfluenceORB`:

  * MGC is the traded leg.
  * A synthetic DXY bar is built each timestamp from the five CME currency
    futures (6E/6J/6B/6C/6S) and fed as the reference leg — exactly the feed
    the live runner must provide.

Each emitted play is resolved forward bar-by-bar against its bracket
(stop / take-profit); a bar that touches both in the same candle is scored
conservatively as a stop. Prints a per-play log and a summary table.

Usage:
    python scripts/backtest_dxy_orb.py [--no-dxy-filter] [--rr N]

`--no-dxy-filter` disables the DXY veto (A/B the confluence gate).
"""

from __future__ import annotations

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(level=logging.WARNING)

from _broker_helpers import build_http_client
from _broker_helpers import PropFirmClient
from propfirmbot.indicators.synthetic_dxy import CME_DXY_CONTRACTS, synthetic_dxy_bar
from propfirmbot.strategy.base import Side
from propfirmbot.strategy.dxy_orb import DxyConfluenceORB

from backtest_lib import load_bars

FLOOR = datetime(2026, 3, 1, tzinfo=timezone.utc)
BAR_MINUTES = 15
MGC_ID = "CON.F.US.MGC.M26"
MGC_POINT_VALUE = 10.0   # USD per 1.0 MGC point (micro gold, 10 oz)
ACCOUNT_ID = 1           # placeholder — backtest never routes


def resolve(bars, entry_idx, side, entry, stop, tp):
    """Forward-scan a bracket. Returns (outcome, exit_price, exit_idx)."""
    is_long = side is Side.BUY
    for j in range(entry_idx + 1, len(bars)):
        b = bars[j]
        if is_long:
            if b.low <= stop:
                return "sl", stop, j
            if b.high >= tp:
                return "tp", tp, j
        else:
            if b.high >= stop:
                return "sl", stop, j
            if b.low <= tp:
                return "tp", tp, j
    return "open", bars[-1].close, len(bars) - 1


def main() -> None:
    no_filter = "--no-dxy-filter" in sys.argv
    rr = 2.0
    if "--rr" in sys.argv:
        rr = float(sys.argv[sys.argv.index("--rr") + 1])

    client = PropFirmClient(build_http_client())

    print("Loading MGC bars…")
    mgc = load_bars(client, MGC_ID, live=False, floor_utc=FLOOR, unit_number=BAR_MINUTES)

    ccy_bars: dict[str, dict] = {}
    for code, cid in CME_DXY_CONTRACTS.items():
        print(f"Loading {code} ({cid})…")
        rows = load_bars(client, cid, live=False, floor_utc=FLOOR, unit_number=BAR_MINUTES)
        ccy_bars[code] = {b.timestamp: b for b in rows}

    # Synthetic DXY bar wherever all five legs printed the same timestamp.
    dxy: dict = {}
    for ts in ccy_bars["EUR"]:
        legs = {c: ccy_bars[c][ts] for c in ccy_bars if ts in ccy_bars[c]}
        if len(legs) == len(CME_DXY_CONTRACTS):
            dxy[ts] = synthetic_dxy_bar(legs)
    print(f"\nMGC bars: {len(mgc)}   synthetic-DXY bars: {len(dxy)}\n")

    strat = DxyConfluenceORB(
        account_id=ACCOUNT_ID, contract_id=MGC_ID, rr=rr,
        dxy_filter=not no_filter,
    )

    plays: list[tuple[int, object]] = []
    for i, bar in enumerate(mgc):
        ref = dxy.get(bar.timestamp)
        if ref is not None:
            strat.on_reference_bar(ref)
        intent = strat.on_bar("15m", bar)
        if intent is not None:
            plays.append((i, intent))

    print(f"DXY filter: {'OFF' if no_filter else 'ON'}   RR: {rr}:1")
    print(f"Plays emitted: {len(plays)}\n")
    if not plays:
        print("No plays — widen FLOOR or check the contract month suffix.")
        return

    n_tp = n_sl = n_open = 0
    pnl_pts = 0.0
    print("| # | Entry time (ET) | Side | Entry | Stop | TP | Outcome | Pts |")
    print("|---|-----------------|------|-------|------|----|---------|-----|")
    for k, (idx, intent) in enumerate(plays, 1):
        entry = mgc[idx].close
        stop = intent.stop_loss_price
        tp = intent.take_profit_price
        outcome, exit_px, _ = resolve(mgc, idx, intent.side, entry, stop, tp)
        pts = (exit_px - entry) if intent.side is Side.BUY else (entry - exit_px)
        pnl_pts += pts
        n_tp += outcome == "tp"
        n_sl += outcome == "sl"
        n_open += outcome == "open"
        et = mgc[idx].timestamp.astimezone(__import__("backtest_lib").ET)
        print(f"| {k} | {et:%Y-%m-%d %H:%M} | {intent.side.value} | "
              f"{entry:.1f} | {stop:.1f} | {tp:.1f} | {outcome} | {pts:+.1f} |")

    n = len(plays)
    print(f"\nTP {n_tp}  SL {n_sl}  open {n_open}   "
          f"win% {n_tp / n * 100:.0f}")
    print(f"Total: {pnl_pts:+.1f} pts  ≈ ${pnl_pts * MGC_POINT_VALUE:+.0f} "
          f"(1 contract/play, ${MGC_POINT_VALUE:.0f}/pt)")


if __name__ == "__main__":
    main()
