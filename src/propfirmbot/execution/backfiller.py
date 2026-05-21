"""BarBackfiller — pulls recent bars via `BrokerClient.retrieve_bars` and
replays them through every strategy in warmup mode (no orders submitted).

Solves three cold-start problems documented in the audit:
  1. Strategies whose `warmup_bars()` > 0 start with empty state.
  2. RegimeSensor's ATR-percentile needs >= 35 bars to produce a
     non-default substrate value.
  3. Session-opening ORB strategies started after the open miss their
     own ORB window unless we replay the morning bars before the live
     feed begins.

The backfiller is read-only: strategies' `on_bar` runs but their
returned intents are discarded. Any side-effects on internal state
(rolling buffers, zone trackers, fib history) survive into live mode.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from datetime import datetime, timedelta, timezone

from ..broker.base import BrokerClient
from ..strategy.base import Bar, Strategy

log = logging.getLogger(__name__)


class BarBackfiller:
    def __init__(self, client: BrokerClient, *, live_data: bool = False) -> None:
        self.client = client
        self.live_data = live_data

    def warm(
        self,
        strategies: Iterable[Strategy],
        contract_id: str,
        *,
        timeframe_minutes: int = 5,
        timeframe_label: str = "5m",
        min_extra_bars: int = 35,
    ) -> list[Bar]:
        """Fetch enough recent bars to satisfy
        max(strategy.warmup_bars(), min_extra_bars), replay them, and return
        the bars (so the coordinator can also seed its `_recent_bars` history
        for the RegimeSensor).
        """
        strategies = list(strategies)
        needed = max(
            min_extra_bars,
            *(s.warmup_bars() for s in strategies) if strategies else (0,),
        )
        end_time = datetime.now(timezone.utc)
        # Pad slack — request a bit more than needed in case some bars are missing.
        start_time = end_time - timedelta(minutes=timeframe_minutes * (needed + 5))

        records = self.client.retrieve_bars(
            contract_id=contract_id,
            live=self.live_data,
            start_time=start_time,
            end_time=end_time,
            unit_minutes=timeframe_minutes,
            limit=needed + 50,
            include_partial_bar=False,
        )
        # Sort oldest-first for replay regardless of adapter ordering.
        records = sorted(records, key=lambda r: r.timestamp)
        bars: list[Bar] = [
            Bar(
                timestamp=r.timestamp,
                open=r.open,
                high=r.high,
                low=r.low,
                close=r.close,
                volume=r.volume,
            )
            for r in records
        ]

        emitted = 0
        for bar in bars:
            for s in strategies:
                intent = s.on_bar(timeframe_label, bar)
                if intent is not None:
                    emitted += 1
                    log.debug(
                        "warmup: dropped intent from %s @ %s (%s)",
                        s.name,
                        bar.timestamp,
                        intent.side,
                    )
        log.info(
            "warmed %d bars (%dm) for %s — %d intents discarded",
            len(bars),
            timeframe_minutes,
            contract_id,
            emitted,
        )
        return bars
