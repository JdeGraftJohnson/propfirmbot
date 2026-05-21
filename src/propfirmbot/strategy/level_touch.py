"""LevelTouchMeanReversion — entries fire at PDH/PDL/PWH/PWL/PMH/PML touches
when the consolidation-tracker is active AND the EMA short-bias agrees.

  At HIGH levels (pdh/pwh/pmh): SELL on rejection (fade the touch from below)
                                requires ema9 < ema21 + active consolidation
  At LOW  levels (pdl/pwl/pml): BUY  on bounce (fade the touch from above)
                                requires ema9 > ema21 + active consolidation

  stop = bar's swept extreme + 1 near_pts (small buffer)
  tp   = entry ± (stop_distance × rr)

Cooldown: one fire per (level, side) per Globex day.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from ..indicators.ema import EMATracker
from ..indicators.levels import LevelTracker
from ..indicators.zones import ConsolidationTracker
from .base import Bar, OrderIntent, Side, Strategy


@dataclass
class LevelTouchMeanReversion(Strategy):
    name: str = "level_touch_mr"

    account_id: int = 0
    contract_id: str = ""
    qty: int = 1
    rr: float = 3.0
    near_pts: float = 5.0
    consolidation_range_pts: float = 7.0   # ConsolidationTracker threshold
    require_consolidation: bool = True
    require_ema_alignment: bool = True

    levels: LevelTracker = field(default_factory=LevelTracker)
    cons: ConsolidationTracker = field(init=False)
    ema: EMATracker = field(default_factory=EMATracker)

    _fired: set[tuple[date, str, Side]] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.cons = ConsolidationTracker(range_pts=self.consolidation_range_pts)

    # Strategy hooks
    def warmup_bars(self) -> int:
        return 50  # for the EMA50 to warm

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        # Update internal trackers
        self.levels.on_bar(bar)
        self.ema.on_bar(bar)
        self.cons.on_bar(bar)
        snap = self.levels.snapshot()

        # Skip if EMA hasn't warmed up
        if self.ema.bars_seen < self.ema.period_long:
            return None

        # Build the level pool
        high_levels = [("pdh", snap["pdh"]), ("pwh", snap["pwh"]), ("pmh", snap["pmh"])]
        low_levels  = [("pdl", snap["pdl"]), ("pwl", snap["pwl"]), ("pml", snap["pml"])]

        from datetime import timedelta
        from zoneinfo import ZoneInfo
        ET = ZoneInfo("America/New_York")
        local = bar.timestamp.astimezone(ET)
        session_d = local.date() + timedelta(days=1) if local.hour >= 18 else local.date()

        # Confluence checks (consolidation active, EMA aligned per direction)
        cons_active = self.cons.zone is not None
        if self.require_consolidation and not cons_active:
            return None

        bias = self.ema.short_bias  # "bull" / "bear" / "mixed" / "unknown"

        # Try high levels first → SELL setup
        for label, lvl in high_levels:
            if lvl is None: continue
            # Touch = bar's high pierced level (within near_pts above), bar closed back below
            if bar.high >= lvl - self.near_pts and bar.close < lvl:
                key = (session_d, label, Side.SELL)
                if key in self._fired: continue
                if self.require_ema_alignment and bias != "bear":
                    continue
                stop = bar.high + 1.0  # 1 pt buffer past the swept high
                entry = bar.close
                risk = stop - entry
                if risk <= 0: continue
                tp = entry - risk * self.rr
                self._fired.add(key)
                return OrderIntent(
                    account_id=self.account_id, contract_id=self.contract_id,
                    side=Side.SELL, qty=self.qty, order_type="MARKET",
                    stop_loss_price=stop, take_profit_price=tp,
                    note=f"level-touch SELL @ {label}={lvl:.2f}",
                )

        # Then low levels → BUY setup
        for label, lvl in low_levels:
            if lvl is None: continue
            if bar.low <= lvl + self.near_pts and bar.close > lvl:
                key = (session_d, label, Side.BUY)
                if key in self._fired: continue
                if self.require_ema_alignment and bias != "bull":
                    continue
                stop = bar.low - 1.0
                entry = bar.close
                risk = entry - stop
                if risk <= 0: continue
                tp = entry + risk * self.rr
                self._fired.add(key)
                return OrderIntent(
                    account_id=self.account_id, contract_id=self.contract_id,
                    side=Side.BUY, qty=self.qty, order_type="MARKET",
                    stop_loss_price=stop, take_profit_price=tp,
                    note=f"level-touch BUY @ {label}={lvl:.2f}",
                )

        return None
