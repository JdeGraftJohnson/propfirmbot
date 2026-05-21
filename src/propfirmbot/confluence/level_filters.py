"""LevelConfluenceFilter — gate strategy intents by entry-price relation
to PDH/PDL/PWH/PWL plus swing high/low over a rolling N-day lookback.

Sits between cross-asset ContextFilter and the ConfluenceGate. Each
strategy has at most one LevelFilter that defines which entry-price
*positions* (relative to recent levels) are allowed to fire.

Bucket vocabulary (precedence top→bottom — first match wins):

  near_pwh / near_pwl       — within `near_pts` of prior-week high / low
  near_pdh / near_pdl       — within `near_pts` of prior-day high / low
  near_swing_high           — within `near_pts` of N-day swing high
  near_swing_low            — within `near_pts` of N-day swing low
  near_wk_swing_high        — within `near_pts` of M-week swing high
  near_wk_swing_low         — within `near_pts` of M-week swing low
  above_pwh / below_pwl     — extension beyond the prior week's range
  above_pdh / below_pdl     — broke prior-day extreme but still inside week
  mid_range                 — between PDH and PDL, not near any tracked level
  no_levels                 — insufficient history (cold-start)

Default registry parameters come from the MGC backtest at RR 3:1; re-tune
after roll-stitched data or live experience.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ..strategy.base import OrderIntent, Side

if TYPE_CHECKING:
    from ..indicators.ema import EMATracker
    from ..indicators.levels import LevelTracker


@dataclass(frozen=True)
class LevelFilter:
    allowed_buckets: frozenset[str] = frozenset()
    near_pts: float = 5.0
    # Lookback for the daily and weekly swing buckets.
    swing_days: int = 5
    swing_weeks: int = 4
    # EMA bias requirement (None = ignore EMAs):
    #   "9_21"        — BUY needs ema9 > ema21; SELL needs ema9 < ema21
    #   "full_stack"  — BUY needs full bull stack; SELL needs full bear stack
    #   "trend_or_mixed" — block only on the opposing full stack
    #   "side_stack_whitelist" — explicit whitelist of "{SIDE}+{stack}" tags
    #                            (e.g. {"BUY+bull", "SELL+mixed"}); anything
    #                            else blocked. Stack ∈ bull/mixed/bear.
    ema_alignment: str | None = None
    ema_whitelist: frozenset[str] = frozenset()  # only used when alignment="side_stack_whitelist"
    allow_ema_warmup: bool = True
    # If True, this filter passes everything (use when no positive bucket
    # was found in backtest — the filter is a no-op rather than a block-all).
    bypass: bool = False
    # If True, the "no_levels" bucket (cold-start, no PDH/PDL yet) passes
    # by default. Otherwise it blocks. Defaults to True so warmup periods
    # don't accidentally suppress all signals.
    allow_cold_start: bool = True


# Sourced from MGC level-confluence backtest — see
# docs/strategies/backtests/MGC/level_confluence_backtest.md
#
# Swing buckets (`near_swing_high`/`near_swing_low`/`near_wk_swing_*`) added
# 2026-05-14. They are valid ICT liquidity targets and naturally fit:
#   - liquidity_sweep — wicks should target swing extremes, not arbitrary 20-bar
#   - session_reversal — reversals at structural pivots are higher-conviction
# Re-run the backtest after a few weeks of data to refine the per-strategy set.
DEFAULT_LEVEL_REGISTRY: dict[str, LevelFilter] = {
    # Keys MUST match strategy.name verbatim. (Previous bug: registry used
    # short names like "vcp" but strategies are named "mgc_vcp".)
    "bdm_orb":              LevelFilter(frozenset({
        "above_pwh", "below_pwl", "mid_range",
        "near_swing_high", "near_swing_low",
    })),
    "mgc_session_reversal": LevelFilter(frozenset({
        "mid_range", "near_swing_high", "near_swing_low",
        "near_wk_swing_high", "near_wk_swing_low",
    })),
    "mgc_liquidity_sweep":  LevelFilter(frozenset({
        "near_pdh", "above_pwh", "above_pdh",
        "near_swing_high", "near_swing_low",
        "near_wk_swing_high", "near_wk_swing_low",
    })),
    "mgc_vcp":              LevelFilter(frozenset({
        "near_pdl", "above_pwh", "below_pwl", "mid_range",
        "near_swing_high", "near_swing_low",
    })),
    # Backtest found no positive bucket — bypass filter (no-op)
    "mgc_consolidation":    LevelFilter(bypass=True),
    "mgc_fibonacci":        LevelFilter(bypass=True),
}


def classify(entry_price: float, snap: dict, near_pts: float = 5.0) -> str:
    """Bucket the entry. Precedence: pwh/pwl → pdh/pdl → swings → extensions → mid."""
    pdh, pdl = snap.get("pdh"), snap.get("pdl")
    pwh, pwl = snap.get("pwh"), snap.get("pwl")
    if pdh is None or pdl is None:
        return "no_levels"
    if pwh is not None and abs(entry_price - pwh) <= near_pts:
        return "near_pwh"
    if pwl is not None and abs(entry_price - pwl) <= near_pts:
        return "near_pwl"
    if abs(entry_price - pdh) <= near_pts:
        return "near_pdh"
    if abs(entry_price - pdl) <= near_pts:
        return "near_pdl"
    # Swing buckets — checked after pdh/pdl/pwh/pwl since those are tighter.
    sh = snap.get("swing_high")
    sl = snap.get("swing_low")
    wsh = snap.get("wk_swing_high")
    wsl = snap.get("wk_swing_low")
    if sh is not None and abs(entry_price - sh) <= near_pts:
        return "near_swing_high"
    if sl is not None and abs(entry_price - sl) <= near_pts:
        return "near_swing_low"
    if wsh is not None and abs(entry_price - wsh) <= near_pts:
        return "near_wk_swing_high"
    if wsl is not None and abs(entry_price - wsl) <= near_pts:
        return "near_wk_swing_low"
    if pwh is not None and entry_price > pwh + near_pts:
        return "above_pwh"
    if pwl is not None and entry_price < pwl - near_pts:
        return "below_pwl"
    if entry_price > pdh + near_pts:
        return "above_pdh"
    if entry_price < pdl - near_pts:
        return "below_pdl"
    return "mid_range"


def _ema_passes(intent: OrderIntent, ema: "EMATracker | None",
                 mode: str | None, allow_warmup: bool,
                 whitelist: frozenset[str] = frozenset()) -> tuple[bool, str]:
    if mode is None:
        return True, ""
    if ema is None:
        return allow_warmup, "ema:no-tracker"
    snap = ema.snapshot()
    if snap["bars_seen"] < ema.period_long:
        return allow_warmup, f"ema:warmup ({snap['bars_seen']}/{ema.period_long})"

    want_bull = intent.side is Side.BUY
    if mode == "9_21":
        bias = snap["short_bias"]
        if want_bull and bias == "bull":  return True,  "ema9>ema21 ✓"
        if not want_bull and bias == "bear": return True, "ema9<ema21 ✓"
        return False, f"ema9/21 bias is {bias}; need {'bull' if want_bull else 'bear'}"

    if mode == "full_stack":
        stack = snap["stack"]
        if want_bull and stack == "bull": return True,  "ema bull-stack ✓"
        if not want_bull and stack == "bear": return True, "ema bear-stack ✓"
        return False, f"ema stack is {stack}; need {'bull' if want_bull else 'bear'} stack"

    if mode == "trend_or_mixed":
        # Block ONLY on the opposing full stack.
        stack = snap["stack"]
        if want_bull and stack == "bear": return False, "ema bear-stack blocks longs"
        if not want_bull and stack == "bull": return False, "ema bull-stack blocks shorts"
        return True, f"ema stack {stack} (acceptable)"

    if mode == "side_stack_whitelist":
        if not whitelist:
            return True, "ema:empty whitelist (no-op)"
        tag = f"{intent.side.value}+{snap['stack']}"
        if tag in whitelist:
            return True, f"ema:whitelist hit {tag}"
        return False, f"ema:tag {tag} not in {sorted(whitelist)}"

    return True, f"unknown ema mode {mode!r}"


def passes(
    intent: OrderIntent,
    strategy_name: str,
    levels: "LevelTracker | None",
    *,
    registry: dict[str, LevelFilter] | None = None,
    ema: "EMATracker | None" = None,
) -> tuple[bool, str]:
    """Return (allowed, reason). Per-strategy filter; missing strategy = pass."""
    reg = registry if registry is not None else DEFAULT_LEVEL_REGISTRY
    f = reg.get(strategy_name)
    if f is None:
        return True, "no-level-filter"
    if f.bypass:
        # Bypass also skips the EMA check — the filter is a complete no-op.
        return True, "bypass (no positive bucket in backtest)"
    if levels is None:
        return f.allow_cold_start, "no-tracker (cold start)"
    snap = levels.snapshot(swing_days=f.swing_days, swing_weeks=f.swing_weeks)
    entry = intent.limit_price or intent.stop_price or intent.stop_loss_price
    if entry is None:
        return True, "no-entry-price"
    bucket = classify(entry, snap, near_pts=f.near_pts)
    if bucket == "no_levels":
        return f.allow_cold_start, "cold-start"
    if bucket not in f.allowed_buckets:
        return False, f"in {bucket} (blocked — not in {sorted(f.allowed_buckets)})"
    # Bucket OK — also check EMA alignment if configured.
    ema_ok, ema_reason = _ema_passes(intent, ema, f.ema_alignment,
                                       f.allow_ema_warmup, f.ema_whitelist)
    if not ema_ok:
        return False, f"in {bucket} ALLOWED but {ema_reason}"
    return True, f"in {bucket} (allowed{(' + ' + ema_reason) if ema_reason else ''})"
