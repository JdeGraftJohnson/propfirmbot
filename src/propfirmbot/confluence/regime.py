"""RegimeSensor — frozen-rule mapping (now, recent_bars, risk_state) → Regime.

No learning. The thresholds are tuned operator-side and live in this file so
they are auditable. See src/propfirmbot/confluence/gate.py for the reasoning.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from ..indicators.killzones import (
    ASIAN, FUTURES_OPEN, LONDON, LONDON_CLOSE, NEW_YORK,
)
from ..risk.prop_firm import PropFirmRisk
from ..risk.stops import atr
from ..strategy.base import Bar
from .primitives import Inhibitor, Regime, Substrate

# Per-killzone baseline k_eff. NY = highest-quality flow → easiest to fire.
# Outside any killzone the gate is closed.
KILLZONE_K_EFF: dict[str, float] = {
    NEW_YORK.name:     1.0,
    LONDON.name:       0.9,
    LONDON_CLOSE.name: 0.8,
    FUTURES_OPEN.name: 0.7,   # Globex re-open — added after BDM backtest beat ny_open WR
    ASIAN.name:        0.6,
}
NO_KILLZONE_K_EFF = 0.0   # hard gate — never trade outside a killzone

# News blackouts are handled manually by the operator for now (e.g. by
# pausing the bot before NFP / FOMC). The gate has no calendar awareness;
# add one here later if you want auto-blackouts.


class RegimeSensor:
    def __init__(
        self,
        risk: PropFirmRisk,
        *,
        atr_window: int = 14,
        atr_percentile_window: int = 20,
    ) -> None:
        self.risk = risk
        self.atr_window = atr_window
        self.atr_pct_window = atr_percentile_window

    def snapshot(self, now: datetime, recent_bars: Sequence[Bar]) -> Regime:
        return Regime(
            substrate=self._substrate(recent_bars),
            inhibitor=self._inhibitor(now),
            k_eff=self._k_eff(now),
            killzone_name=self._killzone(now),
        )

    # ---- Substrate ----
    def _substrate(self, bars: Sequence[Bar]) -> Substrate:
        # Need atr_window+1 bars for ATR, plus history for percentile rank.
        if len(bars) < self.atr_window + 1:
            return Substrate(value=0.5, atr_percentile=0.5, note="insufficient bars")
        highs = [b.high for b in bars]
        lows = [b.low for b in bars]
        closes = [b.close for b in bars]
        try:
            current_atr = atr(highs, lows, closes, n=self.atr_window)
        except ValueError:
            return Substrate(value=0.5, atr_percentile=0.5, note="atr error")

        # Percentile of current ATR vs the trailing-window of past ATRs.
        past_atrs: list[float] = []
        for end in range(self.atr_window + 1, len(bars) + 1):
            try:
                past_atrs.append(atr(highs[:end], lows[:end], closes[:end], n=self.atr_window))
            except ValueError:
                continue
        if not past_atrs:
            return Substrate(value=0.5, atr_percentile=0.5, note="no past atrs")
        rank = sum(1 for a in past_atrs if a <= current_atr) / len(past_atrs)
        # Sweet-spot ATR: too low = no movement, too high = chop. Map to a
        # tent function peaking at the 70th percentile.
        # (Plain triangular response; tweak in operator-tuning later.)
        if rank <= 0.7:
            value = rank / 0.7
        else:
            value = max(0.0, 1.0 - (rank - 0.7) / 0.3)
        return Substrate(value=value, atr_percentile=rank, note=f"atr={current_atr:.2f}")

    # ---- Inhibitor ----
    def _inhibitor(self, now: datetime) -> Inhibitor:
        rules = self.risk.rules
        loss = max(0.0, -self.risk.session_pnl)
        dll_pressure = min(1.0, loss / max(1.0, rules.daily_loss_limit))
        drawdown = max(0.0, self.risk.high_water_mark - self.risk.equity)
        mll_pressure = min(1.0, drawdown / max(1.0, rules.trailing_max_drawdown))
        return Inhibitor(dll_pressure=dll_pressure, mll_pressure=mll_pressure)

    # ---- k_eff (hard gate when outside a killzone) ----
    def _k_eff(self, now: datetime) -> float:
        kz = self._killzone(now)
        return KILLZONE_K_EFF.get(kz, NO_KILLZONE_K_EFF) if kz else NO_KILLZONE_K_EFF

    def _killzone(self, now: datetime) -> str | None:
        for kz in (NEW_YORK, LONDON, LONDON_CLOSE, ASIAN):
            if kz.contains(now):
                return kz.name
        return None
