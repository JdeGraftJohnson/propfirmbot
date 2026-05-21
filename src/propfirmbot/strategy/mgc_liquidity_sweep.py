"""MGC Liquidity Sweep — wired entry policy.

Source: Strategy Scripts (Pine Editor)/MGC_Liquidity_Sweep_Probability.pine

Detect a wick beyond the prior N-bar high/low, then a close back inside.
ICT calls this a sweep / liquidity grab. Enter opposite direction.

  stop = the swept extreme (wick high for shorts, wick low for longs)
  tp   = 1R from entry

Cooldown: ignore further sweeps within `cooldown_bars` of one that fired.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from .base import Bar, OrderIntent, Side, Strategy


class MGCLiquiditySweep(Strategy):
    name = "mgc_liquidity_sweep"

    def __init__(self, *, account_id: int, contract_id: str, qty: int = 1,
                 rr: float = 3.0, lookback: int = 20, min_pts: float = 1.0,
                 cooldown_bars: int = 30) -> None:
        self.account_id = account_id
        self.contract_id = contract_id
        self.qty = qty
        self.rr = rr
        self.lookback = lookback
        self.min_pts = min_pts
        self.cooldown_bars = cooldown_bars
        self._highs: deque[float] = deque(maxlen=lookback)
        self._lows: deque[float] = deque(maxlen=lookback)
        self._cooldown = 0

    def warmup_bars(self) -> int:
        return self.lookback

    def on_bar(self, timeframe: str, bar: Bar) -> OrderIntent | None:
        intent: OrderIntent | None = None
        if self._cooldown > 0:
            self._cooldown -= 1
        elif len(self._highs) == self.lookback:
            rec_hi = max(self._highs)
            rec_lo = min(self._lows)
            # Bull sweep: low pierced rec_lo by min_pts, close back above rec_lo
            if bar.low < rec_lo - self.min_pts and bar.close > rec_lo:
                stop = bar.low
                entry = bar.close
                risk = entry - stop
                if risk > 0:
                    intent = OrderIntent(
                        account_id=self.account_id, contract_id=self.contract_id,
                        side=Side.BUY, qty=self.qty, order_type="MARKET",
                        stop_loss_price=stop,
                        take_profit_price=entry + risk * self.rr,
                        note=f"bull liquidity sweep (lookback={self.lookback})",
                    )
                    self._cooldown = self.cooldown_bars
            # Bear sweep: high pierced rec_hi by min_pts, close back below
            elif bar.high > rec_hi + self.min_pts and bar.close < rec_hi:
                stop = bar.high
                entry = bar.close
                risk = stop - entry
                if risk > 0:
                    intent = OrderIntent(
                        account_id=self.account_id, contract_id=self.contract_id,
                        side=Side.SELL, qty=self.qty, order_type="MARKET",
                        stop_loss_price=stop,
                        take_profit_price=entry - risk * self.rr,
                        note=f"bear liquidity sweep (lookback={self.lookback})",
                    )
                    self._cooldown = self.cooldown_bars
        # Update lookback after evaluation (so the current bar isn't its own ref)
        self._highs.append(bar.high)
        self._lows.append(bar.low)
        return intent
