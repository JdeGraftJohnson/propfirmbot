"""ExecutionCoordinator — multi-symbol streaming glue:

  Strategy.on_bar  →  ContextFilter  →  ConfluenceGate  →  OrderRouter

Each strategy is bound to a specific asset (`StrategyBinding.asset_symbol`)
and marked either as a **trading** strategy (its intents reach the router)
or **context-only** (its intents only feed the SignalCache that other
trading strategies' ContextFilters consult).

For an MGC-only live bot you typically want:
  trading      = MGC strategies
  context-only = same strategies on MES, MNQ, MCL, SIL
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass

from ..audit import play_log
from ..broker.base import BrokerClient
from ..confluence.context_filters import (
    DEFAULT_REGISTRY, ContextFilter, SignalCache, passes as context_passes,
)
from ..confluence.gate import ConfluenceGate, GateDecision
from ..confluence.level_filters import (
    DEFAULT_LEVEL_REGISTRY, LevelFilter, passes as level_passes,
)
from ..confluence.regime import RegimeSensor
from ..indicators.ema import EMATracker
from ..indicators.levels import LevelTracker
from ..indicators.synthetic_dxy import SyntheticDxyAggregator
from ..strategy.base import Bar, Strategy
from .audit import verify_account_isolation
from .backfiller import BarBackfiller
from .order_router import OrderRouter

log = logging.getLogger(__name__)


@dataclass
class StrategyBinding:
    strategy: Strategy
    asset_symbol: str        # e.g. "MGC", "MES" — not the contract_id
    is_trading: bool = True  # False → context-only (feeds SignalCache, never routes)
    bypass_gate: bool = False  # True → skip the multi-strategy ConfluenceGate
    #                            (the strategy supplies its own confluence;
    #                             the router's risk veto still applies)


class ExecutionCoordinator:
    def __init__(
        self,
        bindings: Iterable[StrategyBinding | Strategy],
        gate: ConfluenceGate,
        sensor: RegimeSensor,
        router: OrderRouter,
        *,
        tick_value_per_contract: float,
        client: BrokerClient | None = None,
        skip_startup_audit: bool = False,
        context_filter_registry: dict[str, ContextFilter | None] | None = None,
        level_filter_registry: dict[str, LevelFilter] | None = None,
        signal_cache_ttl_min: int = 60,
        primary_symbol: str = "MGC",
        reference_aggregator: "SyntheticDxyAggregator | None" = None,
    ) -> None:
        # Back-compat: bare Strategy objects → wrap as trading bindings on primary_symbol.
        self.bindings: list[StrategyBinding] = []
        for b in bindings:
            if isinstance(b, StrategyBinding):
                self.bindings.append(b)
            else:
                self.bindings.append(StrategyBinding(strategy=b, asset_symbol=primary_symbol, is_trading=True))

        self.gate = gate
        self.sensor = sensor
        self.router = router
        self.tick_value = tick_value_per_contract
        # Optional reference-feed aggregator (e.g. DXY currency basket → a
        # synthetic-DXY bar). When set, bars for its `feed_symbols` are folded
        # into a reference bar dispatched via `on_reference_bar` — see on_bar.
        self.reference_aggregator = reference_aggregator
        self.context_filter_registry = (
            context_filter_registry if context_filter_registry is not None else DEFAULT_REGISTRY
        )
        self.level_filter_registry = (
            level_filter_registry if level_filter_registry is not None else DEFAULT_LEVEL_REGISTRY
        )
        self.signal_cache = SignalCache(ttl_minutes=signal_cache_ttl_min)
        # Per-symbol bar history.
        self._bars: dict[str, list[Bar]] = {}
        # Per-symbol price-level tracker (daily/weekly H/L). Strategies and the
        # operator dashboard consult `coord.levels[symbol]` for PDH/PDL/PWH/PWL.
        self.levels: dict[str, LevelTracker] = {}
        # Per-symbol EMA tracker (9/21/50 on closes). Consulted by the
        # LevelConfluenceFilter for trend-alignment gating.
        self.emas: dict[str, EMATracker] = {}
        # Audit log of every fire's (side, ema_stack) — feeds the
        # `propfirmbot ema-stats` command. Used to promote per-strategy
        # ema_whitelist values from real live performance.
        self.ema_fire_log: list[dict] = []
        # Audit log of every dropped intent (filter chain or gate hold/expire).
        # Each record: ts, asset, strategy, side, qty, layer, reason.
        # Bounded to last 5000 entries to cap memory.
        from collections import deque
        self.dropped_intents: deque[dict] = deque(maxlen=5000)

        if not skip_startup_audit:
            if client is None:
                raise ValueError(
                    "ExecutionCoordinator requires `client` for the startup "
                    "account-isolation audit. Pass skip_startup_audit=True only in tests."
                )
            report = verify_account_isolation(client, router.allowed_account_id)
            log.info(
                "account isolation OK — whitelisted=%d, other accounts checked=%d",
                report.whitelisted_id, report.other_account_count,
            )

    def _record_drop(self, record: dict) -> None:
        """Append to the in-memory deque and mirror to the durable play log."""
        self.dropped_intents.append(record)
        play_log.log_event("dropped", **record)

    def warmup(
        self,
        contract_id: str,
        asset_symbol: str,
        *,
        client: BrokerClient,
        timeframe_minutes: int = 5,
        timeframe_label: str = "5m",
    ) -> int:
        """Pre-seed strategies bound to `asset_symbol` from /api/History/retrieveBars.
        Discards any OrderIntents emitted during replay. Returns # bars warmed.
        """
        relevant = [b.strategy for b in self.bindings if b.asset_symbol == asset_symbol]
        if not relevant:
            return 0
        bars = BarBackfiller(client).warm(
            relevant, contract_id,
            timeframe_minutes=timeframe_minutes,
            timeframe_label=timeframe_label,
        )
        self._bars.setdefault(asset_symbol, []).extend(bars)
        return len(bars)

    def on_bar(self, asset_symbol: str, timeframe: str, bar: Bar) -> list[dict]:
        """Drive every strategy bound to `asset_symbol`. Returns router responses
        for any orders that fired (only trading bindings can fire)."""
        # Reference-feed aggregation. A bar for a reference-only symbol (e.g. a
        # DXY currency-basket leg) is folded into a synthetic reference bar and
        # pushed to every strategy exposing `on_reference_bar`. The bar then
        # stops here — a reference symbol never drives a binding or routes.
        if (self.reference_aggregator is not None
                and asset_symbol in self.reference_aggregator.feed_symbols):
            ref_bar = self.reference_aggregator.feed(asset_symbol, bar)
            if ref_bar is not None:
                for b in self.bindings:
                    fn = getattr(b.strategy, "on_reference_bar", None)
                    if callable(fn):
                        fn(ref_bar)
            return []

        history = self._bars.setdefault(asset_symbol, [])
        history.append(bar)
        if len(history) > 1000:
            del history[:-1000]
        # Update price-level tracker for this symbol.
        tracker = self.levels.setdefault(asset_symbol, LevelTracker())
        tracker.on_bar(bar)
        ema = self.emas.setdefault(asset_symbol, EMATracker())
        ema.on_bar(bar)

        responses: list[dict] = []
        self.signal_cache.expire(bar.timestamp)
        regime = None  # lazily computed only if needed

        for b in self.bindings:
            if b.asset_symbol != asset_symbol:
                continue
            intent = b.strategy.on_bar(timeframe, bar)
            if intent is None:
                continue

            # Always cache the signal — context-only strategies feed downstream filters here.
            self.signal_cache.add(b.strategy.name, b.asset_symbol, intent, bar.timestamp)

            if not b.is_trading:
                log.debug("context-only %s/%s emitted %s — cached, not routed",
                          b.asset_symbol, b.strategy.name, intent.side.value)
                continue

            # Trading binding: apply ContextFilter, LevelFilter, then ConfluenceGate.
            allowed, reason = context_passes(
                intent, b.strategy.name, bar.timestamp,
                registry=self.context_filter_registry,
                multi_symbol_bars=self._bars,
                recent_signals=self.signal_cache,
            )
            if not allowed:
                log.info("context-filter dropped %s/%s — %s",
                         b.asset_symbol, b.strategy.name, reason)
                self._record_drop({
                    "ts": bar.timestamp, "asset": b.asset_symbol,
                    "strategy": b.strategy.name, "side": intent.side.value,
                    "qty": intent.qty, "layer": "context_filter", "reason": reason,
                    "stop_loss_price": intent.stop_loss_price,
                    "take_profit_price": intent.take_profit_price,
                })
                continue
            level_ok, level_reason = level_passes(
                intent, b.strategy.name,
                self.levels.get(b.asset_symbol),
                registry=self.level_filter_registry,
                ema=None,   # EMA disabled as confluence (2026-05-14)
            )
            if not level_ok:
                log.info("level-filter dropped %s/%s — %s",
                         b.asset_symbol, b.strategy.name, level_reason)
                self._record_drop({
                    "ts": bar.timestamp, "asset": b.asset_symbol,
                    "strategy": b.strategy.name, "side": intent.side.value,
                    "qty": intent.qty, "layer": "level_filter", "reason": level_reason,
                    "stop_loss_price": intent.stop_loss_price,
                    "take_profit_price": intent.take_profit_price,
                })
                continue

            if b.bypass_gate:
                # Strategy supplies its own confluence — fire as-is, single
                # family so _maybe_fire applies no high-confluence upsize.
                decision = GateDecision(intent=intent, rate=1.0,
                                        families=[b.strategy.name],
                                        note=f"{b.strategy.name} (gate bypassed)")
            else:
                if regime is None:
                    regime = self.sensor.snapshot(bar.timestamp, history)
                decision = self.gate.submit(intent, b.strategy.name, bar.timestamp, regime)
            response = self._maybe_fire(decision, bar)
            if response is not None:
                responses.append(response)
            elif decision.intent is None:
                # Gate held the intent (rate < 1.0) or rejected (conflict/etc).
                # Capture so the operator sees what got buffered.
                self._record_drop({
                    "ts": bar.timestamp, "asset": b.asset_symbol,
                    "strategy": b.strategy.name, "side": intent.side.value,
                    "qty": intent.qty, "layer": "gate",
                    "reason": decision.note,
                    "stop_loss_price": intent.stop_loss_price,
                    "take_profit_price": intent.take_profit_price,
                })
        return responses

    def _maybe_fire(self, decision: GateDecision, bar: Bar) -> dict | None:
        if decision.intent is None:
            log.debug("gate: hold — %s", decision.note)
            return None

        # High-confluence signal = ≥2 distinct strategy families agreeing.
        high_conf = len(decision.families) >= 2

        # Upsize on high confluence: qty × 2 (subject to risk veto downstream).
        intent = decision.intent
        if high_conf and intent.qty == 1:
            from dataclasses import replace
            intent = replace(intent, qty=2,
                              note=f"{intent.note} [high-conf qty×2]")

        # Worst-case loss anchors on the entry reference. A MARKET intent has
        # no limit/stop price, so fall back to the current bar close — NOT to
        # the stop itself (that would zero the risk and void the prop-firm
        # per-trade veto).
        sl = intent.stop_loss_price
        ref = intent.limit_price or intent.stop_price or bar.close
        worst_case = abs(ref - sl) * intent.qty * self.tick_value if sl else 0.0

        log.info("gate: fire — %s  (qty=%d, high_conf=%s, worst=$%.2f)",
                 decision.note, intent.qty, high_conf, worst_case)

        # Submit. RiskVeto is a soft block — log and continue, don't crash
        # the whole on_bar loop (would skip every later strategy on this bar).
        from ..risk.prop_firm import RiskVeto
        try:
            response = self.router.submit(intent, worst_case_loss=worst_case,
                                          high_confluence=high_conf)
        except RiskVeto as e:
            log.warning("risk veto: %s", e)
            self._record_drop({
                "ts": getattr(intent, "_ts", None) or "n/a",
                "asset": "MGC",  # primary; refined per strategy in the future
                "strategy": "(consolidated)", "side": intent.side.value,
                "qty": intent.qty, "layer": "risk_veto",
                "reason": str(e),
                "stop_loss_price": intent.stop_loss_price,
                "take_profit_price": intent.take_profit_price,
            })
            return None
        except Exception as e:
            log.exception("router rejected fire")
            self._record_drop({
                "ts": "n/a", "asset": "MGC",
                "strategy": "(consolidated)", "side": intent.side.value,
                "qty": intent.qty, "layer": "router_error",
                "reason": str(e),
                "stop_loss_price": intent.stop_loss_price,
                "take_profit_price": intent.take_profit_price,
            })
            return None
        # Submission accepted by the router — record as a durable "fired".
        play_log.log_event(
            "fired", strategy=getattr(decision, "families", ["?"])[0],
            side=intent.side, qty=intent.qty,
            stop_loss_price=intent.stop_loss_price,
            take_profit_price=intent.take_profit_price,
            worst_case_loss=round(worst_case, 2),
            high_confluence=high_conf, note=intent.note,
            response=response,
        )

        # Increment the session trade counter — unless this intent is exempt
        # from the trade-count throttle (the level-reclaim reversal).
        if hasattr(self.router, "risk") and not intent.exempt_trade_count:
            self.router.risk.record_trade()

        # Audit: capture EMA stack at fire-time for later whitelist promotion.
        for sym, ema_t in self.emas.items():
            if intent.contract_id and sym in intent.contract_id:
                snap = ema_t.snapshot()
                self.ema_fire_log.append({
                    "asset_symbol": sym,
                    "side": intent.side.value,
                    "stack": snap["stack"],
                    "qty": intent.qty,
                    "stop_loss_price": intent.stop_loss_price,
                    "take_profit_price": intent.take_profit_price,
                    "families": list(decision.families),
                })
                break

        return response
        try:
            response = self.router.submit(intent, worst_case_loss=worst_case,
                                          high_confluence=high_conf)
        except Exception:
            log.exception("router rejected fire")
            raise
        # Track the trade against the per-session cap.
        self.router.risk.record_trade() if hasattr(self.router, "risk") else None
        return response
