"""Per-strategy cross-asset context filters.

Sits *between* the strategy's `on_bar` emit and the ConfluenceGate.
Each strategy has at most one ContextFilter that decides whether a fresh
intent should be forwarded to the gate, based on what other futures are
doing.

Two filter modes (sourced from the MGC-context backtest):

  - **same_strategy_confluence**: require the *same strategy* to have
    fired same-direction on the named partner asset within ±window_min.
    Example: VCP × MGC requires MES VCP to also be long-side within 30min.

  - **lead_direction**: require the partner asset's price to be moving
    in the trade's direction over the last N minutes. Example:
    Fibonacci × MGC requires SIL up in the prior 15 min for a long.

A None registry entry = no filter (let everything through; the confluence gate
still applies downstream).

Defaults below come from `scripts/build_mgc_context_report.py` run on
~50 days of single-front-month data. Re-tune after roll-stitched data
or live experience.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Iterable

from ..strategy.base import Bar, OrderIntent, Side


class FilterMode(str, Enum):
    SAME_STRATEGY_CONFLUENCE = "same_strategy_confluence"
    LEAD_DIRECTION = "lead_direction"
    LEAD_DIRECTION_OPPOSITE = "lead_direction_opposite"


@dataclass(frozen=True)
class ContextFilter:
    """ContextFilter — partner_symbols is a frozenset; ANY partner confirming
    satisfies the filter (OR semantics). Use a single-element frozenset for
    legacy "needs exactly this asset" behavior.
    """
    partner_symbols: frozenset[str]   # e.g. frozenset({"MES", "MNQ"}) — any of them suffices
    mode: FilterMode
    window_min: int = 30       # for same_strategy_confluence
    lookback_min: int = 15     # for lead_direction
    min_pct_move: float = 0.001
    require_no_conflict: bool = True

    @property
    def partner_label(self) -> str:
        return "/".join(sorted(self.partner_symbols))


@dataclass(frozen=True)
class SignalRecord:
    strategy_name: str
    asset_symbol: str
    side: Side
    ts: datetime


# Default registry — keyed by strategy.name. None = no filter.
# Sourced from MGC-only context backtest (R:R=3:1, ~50 days).
# Partners are frozensets; ANY partner same-direction within window suffices.
DEFAULT_REGISTRY: dict[str, ContextFilter | None] = {
    # 2026-05-14 update: dropped MES/MNQ partners (low correlation in live data);
    # MCL inverted to OPPOSITE-direction lead, 5min lookback (oil-vs-gold risk-off
    # tell — when crude is selling and gold is breaking up, the macro setup is
    # higher conviction).
    "mgc_vcp":              None,   # was MES/MNQ — partners dropped
    "mgc_consolidation":    None,   # was MES/MNQ — partners dropped
    "mgc_liquidity_sweep":  ContextFilter(frozenset({"MCL"}),
                                            FilterMode.LEAD_DIRECTION_OPPOSITE,
                                            lookback_min=5),
    "mgc_fibonacci":        ContextFilter(frozenset({"SIL"}),
                                            FilterMode.LEAD_DIRECTION, lookback_min=15),
    "mgc_session_reversal": None,
    "bdm_orb":              None,
}


def _binary_search_le(bars: list[Bar], ts: datetime) -> int | None:
    if not bars:
        return None
    lo, hi = 0, len(bars) - 1
    res = None
    while lo <= hi:
        mid = (lo + hi) // 2
        if bars[mid].timestamp <= ts:
            res = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return res


def _direction_over(bars: list[Bar], ts: datetime, lookback_min: int,
                    min_pct: float) -> str:
    end_idx = _binary_search_le(bars, ts)
    if end_idx is None or end_idx < 1:
        return "unknown"
    start_idx = max(0, end_idx - lookback_min)
    if start_idx == end_idx:
        return "flat"
    base = bars[start_idx].close
    if base == 0:
        return "unknown"
    pct = (bars[end_idx].close - base) / base
    if pct > min_pct:
        return "up"
    if pct < -min_pct:
        return "down"
    return "flat"


def _intent_dir(intent: OrderIntent) -> str:
    return "up" if intent.side is Side.BUY else "down"


def passes(
    intent: OrderIntent,
    strategy_name: str,
    now: datetime,
    *,
    registry: dict[str, ContextFilter | None],
    multi_symbol_bars: dict[str, list[Bar]],
    recent_signals: Iterable[SignalRecord],
) -> tuple[bool, str]:
    """Return (allowed, reason). Reason explains why filter blocked / allowed."""
    f = registry.get(strategy_name, None)
    if f is None:
        return True, "no-filter-configured"

    if f.mode is FilterMode.SAME_STRATEGY_CONFLUENCE:
        half = timedelta(minutes=f.window_min)
        confirmed: list = []
        conflicted: list = []
        for s in recent_signals:
            if s.strategy_name != strategy_name or s.asset_symbol not in f.partner_symbols:
                continue
            if abs(s.ts - now) > half:
                continue
            (confirmed if s.side is intent.side else conflicted).append(s)
        if confirmed:
            partners_hit = sorted({s.asset_symbol for s in confirmed})
            return True, f"confirmed by {'/'.join(partners_hit)} ({len(confirmed)} sigs in ±{f.window_min}m)"
        if conflicted and f.require_no_conflict:
            partners_hit = sorted({s.asset_symbol for s in conflicted})
            return False, f"conflicted by {'/'.join(partners_hit)} (opposite-side signal in ±{f.window_min}m)"
        return False, f"silent: no {f.partner_label} {strategy_name} signal in ±{f.window_min}m"

    if f.mode is FilterMode.LEAD_DIRECTION:
        # OR semantics: any partner trending the right way passes.
        want = _intent_dir(intent)
        for partner in sorted(f.partner_symbols):
            partner_bars = multi_symbol_bars.get(partner, [])
            d = _direction_over(partner_bars, now, f.lookback_min, f.min_pct_move)
            if d == want:
                return True, f"{partner} trending {d} in last {f.lookback_min}m"
        return False, f"none of {f.partner_label} trending {want} in last {f.lookback_min}m"

    if f.mode is FilterMode.LEAD_DIRECTION_OPPOSITE:
        # Pass when ANY partner is trending OPPOSITE the intent direction
        # (risk-off divergence tell — e.g. MCL down while MGC long).
        want_opp = "down" if intent.side is Side.BUY else "up"
        for partner in sorted(f.partner_symbols):
            partner_bars = multi_symbol_bars.get(partner, [])
            d = _direction_over(partner_bars, now, f.lookback_min, f.min_pct_move)
            if d == want_opp:
                return True, f"{partner} trending {d} (opposite to intent) in last {f.lookback_min}m"
        return False, f"none of {f.partner_label} trending {want_opp} (opposite) in last {f.lookback_min}m"

    return True, "unknown-mode"


class SignalCache:
    """Bounded cache of recent OrderIntents per (asset, strategy). Used by
    same_strategy_confluence filters."""

    def __init__(self, ttl_minutes: int = 60, maxlen: int = 5000) -> None:
        self.ttl = timedelta(minutes=ttl_minutes)
        self.records: deque[SignalRecord] = deque(maxlen=maxlen)

    def add(self, strategy_name: str, asset_symbol: str, intent: OrderIntent, ts: datetime) -> None:
        self.records.append(SignalRecord(strategy_name, asset_symbol, intent.side, ts))

    def expire(self, now: datetime) -> None:
        cutoff = now - self.ttl
        while self.records and self.records[0].ts < cutoff:
            self.records.popleft()

    def __iter__(self):
        return iter(self.records)
