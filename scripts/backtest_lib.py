"""Shared backtest harness — bar pagination, forward-scan TP/SL, session bucketing.

Used by every per-strategy backtest script under scripts/. Cached bars are
loaded once and reused across runs in the same process.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, time as dtime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
CACHE_DIR = Path(__file__).resolve().parent / ".bar_cache"
CACHE_DIR.mkdir(exist_ok=True)


@dataclass(frozen=True)
class BBar:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int


# ---- Killzone & session definitions (EDT-current per killzones.py) ----
KZ_ASIAN        = ("kz_asian",        dtime(20, 0), dtime(23, 0))
KZ_LONDON       = ("kz_london",       dtime( 3, 0), dtime( 6, 0))
KZ_NEW_YORK     = ("kz_new_york",     dtime( 8, 0), dtime(11, 0))
KZ_LONDON_CLOSE = ("kz_london_close", dtime(11, 0), dtime(13, 0))
KILLZONES = (KZ_ASIAN, KZ_LONDON, KZ_NEW_YORK, KZ_LONDON_CLOSE)

# Broader session windows (used to compute the "London/NY overlap")
SESS_LONDON_FULL = ("sess_london",     dtime( 3, 0), dtime(11, 0))   # London open → close
SESS_NY_FULL     = ("sess_new_york",   dtime( 9, 30), dtime(16, 0))  # NY cash session
SESS_OVERLAP     = ("sess_overlap_ldn_ny", dtime( 9, 30), dtime(11, 0))


def killzone_of(ts: datetime) -> str:
    local = ts.astimezone(ET).time()
    for name, start, end in KILLZONES:
        if start <= local < end:
            return name
    return "outside_kz"


def session_bucket(ts: datetime) -> str:
    """Returns the broadest matching session bucket including overlaps."""
    local = ts.astimezone(ET).time()
    if SESS_OVERLAP[1] <= local < SESS_OVERLAP[2]:
        return "ldn_ny_overlap"
    for name, start, end in (SESS_NY_FULL, SESS_LONDON_FULL):
        if start <= local < end:
            return name
    return "outside_session"


# ---- Bar loader (paginated + cached on disk) ----
def load_bars(client, contract_id: str, live: bool, *,
              floor_utc: datetime, page_days: int = 13,
              unit_number: int = 1, force_refresh: bool = False) -> list[BBar]:
    """unit_number = N for N-minute bars (1=1m, 3=3m, 5=5m, 15=15m, etc.)

    Cache strategy: once cached, never re-fetch unless `force_refresh=True`.
    Backtests want historical data; missing the last few bars is irrelevant
    and avoids Prop Firm API's 50req/30s rate limit on /api/History/retrieveBars.
    """
    suffix = "" if unit_number == 1 else f"_{unit_number}m"
    cache = CACHE_DIR / f"{contract_id.replace('.', '_')}{suffix}.json"
    if cache.exists() and not force_refresh:
        raw = json.loads(cache.read_text())
        bars = [BBar(timestamp=datetime.fromisoformat(b["t"]), **{k: v for k, v in b.items() if k != "t"}) for b in raw]
        if bars:
            print(f"  cache hit: {len(bars)} bars  ({cache.name})")
            return bars

    end = datetime.now(timezone.utc)
    cur_end = end
    all_bars: list[BBar] = []
    while cur_end > floor_utc:
        cur_start = max(floor_utc, cur_end - timedelta(days=page_days))
        raw = client.retrieve_bars(
            contract_id=contract_id, live=live,
            start_time=cur_start, end_time=cur_end,
            unit=2, unit_number=unit_number, limit=20000, include_partial_bar=False,
        )
        if not raw:
            break
        chunk = sorted(raw, key=lambda r: r.get("t") or r["timestamp"])
        bars = []
        for r in chunk:
            ts = datetime.fromisoformat((r.get("t") or r["timestamp"]).replace("Z", "+00:00"))
            bars.append(BBar(
                timestamp=ts,
                open=float(r.get("o", r.get("open"))),
                high=float(r.get("h", r.get("high"))),
                low=float(r.get("l", r.get("low"))),
                close=float(r.get("c", r.get("close"))),
                volume=int(r.get("v", r.get("volume", 0))),
            ))
        all_bars = bars + all_bars
        cur_end = bars[0].timestamp - timedelta(seconds=1)
        print(f"  pulled {len(bars):>5}  total={len(all_bars)}")

    seen = set()
    deduped = [b for b in all_bars if not (b.timestamp in seen or seen.add(b.timestamp))]
    deduped.sort(key=lambda b: b.timestamp)

    cache.write_text(json.dumps([
        {"t": b.timestamp.isoformat(), "open": b.open, "high": b.high,
         "low": b.low, "close": b.close, "volume": b.volume} for b in deduped
    ]))
    return deduped


# ---- Forward-scan TP/SL simulator ----
@dataclass
class TradeResult:
    ts: datetime
    side: str
    entry: float
    stop: float
    tp: float
    outcome: str   # "tp" | "sl" | "eod" | "open"
    pnl_pts: float
    note: str


def simulate_trade(bars: list[BBar], entry_idx: int, side: str,
                   entry_price: float, stop: float, tp: float,
                   eod_local: dtime = dtime(16, 0)) -> TradeResult:
    is_long = side == "BUY"
    entry_bar = bars[entry_idx]
    entry_date = entry_bar.timestamp.astimezone(ET).date()
    for j in range(entry_idx + 1, len(bars)):
        b = bars[j]
        local = b.timestamp.astimezone(ET)
        if local.date() != entry_date or local.time() >= eod_local:
            pnl = b.close - entry_price if is_long else entry_price - b.close
            return TradeResult(entry_bar.timestamp, side, entry_price, stop, tp, "eod", pnl, "")
        if is_long:
            if b.low <= stop:    return TradeResult(entry_bar.timestamp, side, entry_price, stop, tp, "sl", stop - entry_price, "")
            if b.high >= tp:     return TradeResult(entry_bar.timestamp, side, entry_price, stop, tp, "tp", tp - entry_price, "")
        else:
            if b.high >= stop:   return TradeResult(entry_bar.timestamp, side, entry_price, stop, tp, "sl", entry_price - stop, "")
            if b.low <= tp:      return TradeResult(entry_bar.timestamp, side, entry_price, stop, tp, "tp", entry_price - tp, "")
    last = bars[-1]
    pnl = last.close - entry_price if is_long else entry_price - last.close
    return TradeResult(entry_bar.timestamp, side, entry_price, stop, tp, "open", pnl, "")


# ---- Reporting helpers ----
def tabulate(results: list[TradeResult], grouper) -> str:
    """Group results, print a markdown table with N / TP / SL / EOD / mean / sum / win%."""
    from collections import defaultdict
    groups: dict[str, list[TradeResult]] = defaultdict(list)
    for r in results:
        groups[grouper(r)].append(r)
    rows = ["| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |",
            "|-------|---|----|----|-----|------------|-------------|-------|"]
    for key in sorted(groups.keys()):
        rs = groups[key]
        n = len(rs)
        tp = sum(1 for r in rs if r.outcome == "tp")
        sl = sum(1 for r in rs if r.outcome == "sl")
        eod = sum(1 for r in rs if r.outcome == "eod")
        mean = sum(r.pnl_pts for r in rs) / n
        total = sum(r.pnl_pts for r in rs)
        wins = sum(1 for r in rs if r.pnl_pts > 0)
        rows.append(f"| {key} | {n} | {tp} | {sl} | {eod} | {mean:+.2f} | {total:+.2f} | {wins/n*100:.0f}% |")
    n = len(results)
    if n:
        tp = sum(1 for r in results if r.outcome == "tp")
        sl = sum(1 for r in results if r.outcome == "sl")
        eod = sum(1 for r in results if r.outcome == "eod")
        total = sum(r.pnl_pts for r in results)
        wins = sum(1 for r in results if r.pnl_pts > 0)
        rows.append(f"| **TOTAL** | **{n}** | {tp} | {sl} | {eod} | {total/n:+.2f} | **{total:+.2f}** | {wins/n*100:.0f}% |")
    return "\n".join(rows)
