"""ConfluenceGate — streaming streaming confluence rate equation.

Each strategy's OrderIntent is fed in immediately via `submit()`. The gate
decides on the spot:
  - Old buffered intents (older than `decay_seconds`) age out.
  - The rate equation runs against everything still alive.
  - If `rate >= 1.0`, the gate emits a consolidated intent and clears the
    contributing families from the buffer (so we don't double-fire).
  - If `rate < 1.0`, the new intent stays buffered, waiting for either
    additional confirming families or a regime shift that lowers I.

The router (downstream) still applies the account-whitelist and prop-firm
risk veto on whatever the gate emits.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from ..strategy.base import OrderIntent, Side
from .cohorts import SignalClass, classify, tightest_class
from .primitives import Regime

# Cap on the sweep amplifier — see "0.8 sweet spot" lesson in the plan.
MAX_AMPLIFIED_FAMILIES = 3
PER_FAMILY_AMPLIFIER = 0.25
ENZYME_PER_FAMILY = 1.5     # tuned so 1 family in a clean NY regime fires
SIZE_CLAMP_LO, SIZE_CLAMP_HI = 0.5, 1.5

DEFAULT_DECAY = timedelta(seconds=60)


@dataclass
class _Buffered:
    intent: OrderIntent
    cls: SignalClass
    strategy_name: str
    received_at: datetime


@dataclass
class GateDecision:
    intent: OrderIntent | None
    rate: float
    families: list[str]
    note: str


@dataclass
class ConfluenceGate:
    """Streaming gate. One instance per bot."""

    decay: timedelta = DEFAULT_DECAY
    buffer: list[_Buffered] = field(default_factory=list)

    def submit(
        self,
        intent: OrderIntent,
        strategy_name: str,
        now: datetime,
        regime: Regime,
    ) -> GateDecision:
        """Collect + decide in one call. Streaming mode."""
        self._expire(now)
        self.buffer.append(
            _Buffered(
                intent=intent,
                cls=classify(intent, strategy_name),
                strategy_name=strategy_name,
                received_at=now,
            )
        )
        return self._decide(now, regime)

    def reset(self) -> None:
        self.buffer.clear()

    # ---- internals -------------------------------------------------------
    def _expire(self, now: datetime) -> None:
        cutoff = now - self.decay
        self.buffer = [b for b in self.buffer if b.received_at >= cutoff]

    def _decide(self, now: datetime, regime: Regime) -> GateDecision:
        if not self.buffer:
            return GateDecision(intent=None, rate=0.0, families=[], note="empty buffer")

        by_family_side = tightest_class([b.cls for b in self.buffer])
        long_families = {fam for (fam, side) in by_family_side if side is Side.BUY}
        short_families = {fam for (fam, side) in by_family_side if side is Side.SELL}

        if not long_families and not short_families:
            return GateDecision(intent=None, rate=0.0, families=[], note="no directional consensus")

        if len(long_families) > len(short_families):
            side = Side.BUY
            chosen_families = sorted(long_families - short_families)
        elif len(short_families) > len(long_families):
            side = Side.SELL
            chosen_families = sorted(short_families - long_families)
        else:
            # Tie on family count → conflict. Stand down without firing,
            # but keep the buffer so the next arrival can break the tie.
            return GateDecision(
                intent=None, rate=0.0, families=[],
                note="conflicting directions (tied family count)",
            )

        n = min(len(chosen_families), MAX_AMPLIFIED_FAMILIES)
        enzyme = n * ENZYME_PER_FAMILY
        amplifier = 1.0 + PER_FAMILY_AMPLIFIER * (n - 1)

        s = regime.substrate.value
        i = regime.inhibitor.value
        k = regime.k_eff
        rate = k * s * enzyme * amplifier / (1.0 + i)

        if rate < 1.0:
            return GateDecision(
                intent=None, rate=rate, families=chosen_families,
                note=(
                    f"hold — rate {rate:.2f} < 1.0 "
                    f"(k={k:.2f} s={s:.2f} e={enzyme:.2f} amp={amplifier:.2f} i={i:.2f}); "
                    f"families={chosen_families}"
                ),
            )

        # Pick the buffered intent with the tightest stop for a conservative size base.
        candidates = [
            b for b in self.buffer
            if b.cls.side is side and b.cls.family in chosen_families
        ]
        def stop_dist(b: _Buffered) -> float:
            sl = b.intent.stop_loss_price
            if sl is None:
                return float("inf")
            ref = b.intent.limit_price or b.intent.stop_price or sl
            return abs(ref - sl)
        candidates.sort(key=stop_dist)
        base = candidates[0].intent

        size_mult = max(SIZE_CLAMP_LO, min(SIZE_CLAMP_HI, rate))
        sized_qty = max(1, int(round(base.qty * size_mult)))

        consolidated = OrderIntent(
            account_id=base.account_id,
            contract_id=base.contract_id,
            side=side,
            qty=sized_qty,
            order_type=base.order_type,
            limit_price=base.limit_price,
            stop_price=base.stop_price,
            stop_loss_price=base.stop_loss_price,
            take_profit_price=base.take_profit_price,
            note=f"confluence({','.join(chosen_families)}) rate={rate:.2f} kz={regime.killzone_name}",
        )

        # Clear the families that fired so they don't re-fire on the next
        # incoming intent. Opposite-side and unfired families stay buffered.
        self.buffer = [
            b for b in self.buffer
            if not (b.cls.side is side and b.cls.family in chosen_families)
        ]

        return GateDecision(
            intent=consolidated, rate=rate, families=chosen_families,
            note=consolidated.note,
        )
