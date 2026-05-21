"""Interactive Brokers reference adapter implementing `BrokerClient`.

Wraps `ib_insync` (BSD-2-Clause) over IB's TWS / IB Gateway socket API and
translates between the neutral dataclasses in `broker/base.py` and the
vendor SDK's objects.

Port conventions (TWS / IB Gateway):

    7497 — TWS paper trading
    7496 — TWS live trading
    4002 — IB Gateway paper trading
    4001 — IB Gateway live trading

Threading model
---------------
`ib_insync` runs an asyncio event loop and patches it to be re-entrant
(via `nest_asyncio`). The idiomatic invocation pattern is:

    from propfirmbot.broker.ibkr_adapter import IBKRAdapter
    with IBKRAdapter(port=7497, account_id="DU1234567") as broker:
        bars = broker.retrieve_bars(...)

All public methods on this class are synchronous; they wrap the
`ib_insync.IB` instance's blocking helpers (which themselves drive the
event loop via `util.run` under the hood). If you want to drive the
coordinator from inside an existing asyncio loop, instantiate this
adapter on the main thread and let `ib_insync` share the loop.

Optional dependency
-------------------
`ib_insync` is an optional dependency. Importing this module does not
require `ib_insync` to be installed; only instantiating `IBKRAdapter`
does. Install with::

    pip install propfirmbot[ibkr]

What's intentionally not implemented (TODO for a production adapter)
--------------------------------------------------------------------
- Automatic reconnection / heartbeat watchdog.
- Front-month → next-month contract roll (this adapter resolves to the
  front-month at startup; roll logic is the caller's responsibility).
- Market-data subscription assertions (IB silently returns delayed or
  no data if you lack the right subscription; we don't currently probe).
- Real-time bar feed throttling against IB's pacing limits.
- Multi-account fan-out (this adapter is scoped to a single account).
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from typing import Any, Callable

from .base import (
    Account,
    BarRecord,
    Contract,
    Fill,
    Order,
    OrderStatus,
    OrderType,
    PlacedOrder,
    Position,
    SideRequest,
)

log = logging.getLogger(__name__)

_IB_IMPORT_ERROR_HINT = (
    "ib_insync is not installed. Install the optional IBKR extra with "
    "`pip install propfirmbot[ibkr]` (or `pip install ib_insync`)."
)


def _require_ib_insync():
    """Import ib_insync lazily; raise a friendly ImportError if missing."""
    try:
        import ib_insync  # noqa: F401
    except ImportError as e:  # pragma: no cover — exercised via monkeypatch
        raise ImportError(_IB_IMPORT_ERROR_HINT) from e
    return ib_insync


# ---------------------------------------------------------------------------
# Translation helpers (pure — testable without a live TWS).
# ---------------------------------------------------------------------------


def _hash_account_str(ib_account: str) -> int:
    """Stable 32-bit int hash of an IB account string ("DU1234567" / "U1234567").

    `Account.id` in the neutral layer is `int`, but IB accounts are strings.
    We hash and keep a reverse lookup table on the adapter instance.
    """
    return int(hashlib.sha256(ib_account.encode()).hexdigest()[:8], 16)


# IB barSizeSetting strings — only the values we actually use.
_BAR_SIZE_BY_MINUTES: dict[int, str] = {
    1: "1 min",
    2: "2 mins",
    3: "3 mins",
    5: "5 mins",
    10: "10 mins",
    15: "15 mins",
    20: "20 mins",
    30: "30 mins",
    60: "1 hour",
    120: "2 hours",
    180: "3 hours",
    240: "4 hours",
    480: "8 hours",
    1440: "1 day",
}


def _bar_size_string(unit_minutes: int) -> str:
    try:
        return _BAR_SIZE_BY_MINUTES[unit_minutes]
    except KeyError as e:
        raise ValueError(
            f"Unsupported unit_minutes={unit_minutes}; "
            f"IB supports {sorted(_BAR_SIZE_BY_MINUTES)}."
        ) from e


def _duration_string(start_time: datetime, end_time: datetime) -> str:
    """Compute IB's `durationStr` from a [start, end] window.

    IB requires one of: `N S` (seconds), `N D` (days), `N W` (weeks),
    `N M` (months), `N Y` (years), with caps (e.g., 1 Y for daily bars).
    We pick the smallest unit that covers the range with integer count.
    """
    delta = end_time - start_time
    secs = int(max(delta.total_seconds(), 1))
    if secs <= 86400:
        # IB caps the seconds form at 86400.
        return f"{secs} S"
    days = (secs + 86400 - 1) // 86400  # ceil-div
    if days <= 30:
        return f"{days} D"
    weeks = (days + 6) // 7
    if weeks <= 52:
        return f"{weeks} W"
    months = (days + 29) // 30
    if months <= 11:
        return f"{months} M"
    years = (days + 364) // 365
    return f"{years} Y"


_IB_TO_NEUTRAL_STATUS: dict[str, OrderStatus] = {
    "PendingSubmit": OrderStatus.NEW,
    "PendingCancel": OrderStatus.WORKING,
    "PreSubmitted": OrderStatus.NEW,
    "Submitted": OrderStatus.WORKING,
    "ApiPending": OrderStatus.NEW,
    "ApiCancelled": OrderStatus.CANCELLED,
    "Cancelled": OrderStatus.CANCELLED,
    "Filled": OrderStatus.FILLED,
    "Inactive": OrderStatus.REJECTED,
}


def _map_status(ib_status: str) -> OrderStatus:
    return _IB_TO_NEUTRAL_STATUS.get(ib_status, OrderStatus.NEW)


def _side_to_action(side: SideRequest) -> str:
    return "BUY" if side == SideRequest.BUY else "SELL"


def _opposing_action(qty: int) -> str:
    """For close: if currently long (qty>0), SELL; if short (qty<0), BUY."""
    return "SELL" if qty > 0 else "BUY"


def _to_utc(dt: datetime | None) -> datetime | None:
    """Normalize a possibly-naive IB datetime to UTC.

    IB returns datetimes in TWS's configured timezone (usually exchange
    local); for historical bars they're typically tz-aware already.
    """
    if dt is None:
        return None
    if dt.tzinfo is None:
        # Best-effort: treat naive as UTC. The caller can override by
        # configuring TWS to emit UTC timestamps (recommended).
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


# ---------------------------------------------------------------------------
# IBKRAdapter
# ---------------------------------------------------------------------------


class IBKRAdapter:
    """Concrete `BrokerClient` over `ib_insync`.

    Structurally implements the `BrokerClient` Protocol — no inheritance
    required, but `isinstance(adapter, BrokerClient)` returns True due to
    `@runtime_checkable`.
    """

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 7497,
        client_id: int = 1,
        account_id: str | None = None,
        paper: bool = True,
        *,
        connect: bool = True,
    ) -> None:
        """Initialise the adapter.

        Parameters
        ----------
        host : str
            TWS / IB Gateway host. Default `127.0.0.1`.
        port : int
            TWS / IB Gateway socket port. See module docstring for the
            paper/live × TWS/Gateway port matrix.
        client_id : int
            Unique client id. Each concurrent connection from the same
            machine needs a distinct id; collisions cause IB to reject
            the connection silently.
        account_id : str | None
            IB account string (e.g. `"DU1234567"` for paper). If `None`,
            the first account returned by `ib.managedAccounts()` is used.
        paper : bool
            Informational flag. Does not change wire behaviour — port
            and account id determine paper vs live.
        connect : bool
            If True (default), open the socket connection immediately.
            Pass `connect=False` to build the object for unit tests
            without touching the network.
        """
        self._ib_insync = _require_ib_insync()
        self.host = host
        self.port = port
        self.client_id = client_id
        self._account_id_str = account_id
        self.paper = paper

        self._ib = self._ib_insync.IB()
        # Account-id translation tables.
        self._int_to_ib: dict[int, str] = {}
        self._ib_to_int: dict[str, int] = {}
        # Contract cache: neutral contract_id (== str(conId)) -> ib_insync Contract.
        self._contract_cache: dict[str, Any] = {}
        # Live bar subscriptions: (contract_id, unit_minutes) -> ib_insync BarDataList.
        self._bar_subs: dict[tuple[str, int], Any] = {}

        if connect:
            self.connect()

    # -- Connection lifecycle ---------------------------------------------

    def connect(self) -> None:
        """Open the TWS / Gateway socket and warm caches."""
        if self._ib.isConnected():
            return
        self._ib.connect(self.host, self.port, clientId=self.client_id)
        # Discover managed accounts and seed translation tables.
        accounts = list(self._ib.managedAccounts())
        if self._account_id_str is None and accounts:
            self._account_id_str = accounts[0]
        for acct in accounts:
            self._register_account(acct)
        log.info(
            "IBKR connected: host=%s port=%s clientId=%s accounts=%s",
            self.host, self.port, self.client_id, accounts,
        )

    def disconnect(self) -> None:
        if self._ib.isConnected():
            self._ib.disconnect()

    def __enter__(self) -> "IBKRAdapter":
        if not self._ib.isConnected():
            self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.disconnect()

    # -- Account-id translation -------------------------------------------

    def _register_account(self, ib_account: str) -> int:
        if ib_account in self._ib_to_int:
            return self._ib_to_int[ib_account]
        as_int = _hash_account_str(ib_account)
        # Pathological collisions shouldn't happen with 32-bit space and ≤
        # a handful of accounts; if they do, perturb deterministically.
        while as_int in self._int_to_ib:
            as_int = (as_int + 1) & 0xFFFFFFFF
        self._int_to_ib[as_int] = ib_account
        self._ib_to_int[ib_account] = as_int
        return as_int

    def _int_to_ib_account(self, account_id: int) -> str:
        try:
            return self._int_to_ib[account_id]
        except KeyError as e:
            raise ValueError(
                f"Unknown neutral account_id={account_id}; "
                f"known: {list(self._int_to_ib)}"
            ) from e

    # -- BrokerClient: accounts -------------------------------------------

    def search_accounts(self, only_active: bool = True) -> list[Account]:
        accounts: list[Account] = []
        for ib_acct in self._ib.managedAccounts():
            aid = self._register_account(ib_acct)
            accounts.append(Account(id=aid, name=ib_acct, can_trade=True))
        return accounts

    # -- BrokerClient: contracts ------------------------------------------

    def search_contracts(self, search_text: str, live: bool) -> list[Contract]:
        """Search for matching contracts via IB's symbol-matcher.

        Note: IB does not have a contract-level sim/live split; the `live`
        flag is currently a no-op for this adapter.
        """
        ib = self._ib_insync
        matches = self._ib.reqMatchingSymbols(search_text) or []
        out: list[Contract] = []
        for m in matches:
            c = m.contract
            # Restrict to futures (secType FUT) — the primary use case.
            if getattr(c, "secType", "") != "FUT":
                continue
            try:
                details = self._ib.reqContractDetails(c)
            except Exception:  # pragma: no cover — TWS exception surface
                continue
            if not details:
                continue
            d = details[0]
            neutral = self._neutral_contract_from_details(d)
            self._contract_cache[neutral.id] = d.contract
            out.append(neutral)
        return out

    def search_contract_by_id(self, contract_id: str) -> Contract | None:
        ib = self._ib_insync
        cached = self._contract_cache.get(contract_id)
        if cached is not None:
            # Re-fetch details for tick metadata (cheap, IB caches).
            details = self._ib.reqContractDetails(cached) or []
        else:
            stub = ib.Contract(conId=int(contract_id))
            details = self._ib.reqContractDetails(stub) or []
        if not details:
            return None
        d = details[0]
        self._contract_cache[str(d.contract.conId)] = d.contract
        return self._neutral_contract_from_details(d)

    def resolve_future(self, symbol: str, exchange: str = "COMEX") -> Contract:
        """Resolve a futures root symbol (e.g. "MGC") to its front-month contract.

        Not part of the BrokerClient Protocol — exposed as a convenience
        for setup code that wants to seed the contract cache from a root.
        """
        ib = self._ib_insync
        cont = ib.ContFuture(symbol, exchange=exchange)
        details = self._ib.reqContractDetails(cont) or []
        if not details:
            raise LookupError(f"No futures contract found for symbol={symbol!r}")
        # Pick the front-month: details come back sorted by expiry ascending.
        front = details[0]
        # Re-resolve as a concrete Future (not ContFuture) so trading works.
        fut = ib.Future(symbol, lastTradeDateOrContractMonth=front.contract.lastTradeDateOrContractMonth,
                        exchange=exchange)
        more = self._ib.reqContractDetails(fut) or [front]
        d = more[0]
        self._contract_cache[str(d.contract.conId)] = d.contract
        return self._neutral_contract_from_details(d)

    def _neutral_contract_from_details(self, d: Any) -> Contract:
        c = d.contract
        return Contract(
            id=str(c.conId),
            symbol=getattr(c, "localSymbol", None) or c.symbol,
            tick_size=float(getattr(d, "minTick", 0.0) or 0.0),
            # `tick_value` = $ value of one tick. IB doesn't surface this
            # directly; for futures it's `minTick * multiplier`.
            tick_value=float(
                (getattr(d, "minTick", 0.0) or 0.0)
                * float(getattr(c, "multiplier", "1") or 1)
            ),
            description=getattr(d, "longName", "") or getattr(c, "symbol", ""),
        )

    # -- BrokerClient: historical bars ------------------------------------

    def retrieve_bars(
        self,
        *,
        contract_id: str,
        live: bool,
        start_time: datetime,
        end_time: datetime,
        unit_minutes: int,
        limit: int = 20_000,
        include_partial_bar: bool = False,
    ) -> list[BarRecord]:
        contract = self._contract_cache.get(contract_id)
        if contract is None:
            # Hydrate from IB.
            stub_resolved = self.search_contract_by_id(contract_id)
            if stub_resolved is None:
                raise LookupError(f"Unknown contract_id={contract_id!r}")
            contract = self._contract_cache[contract_id]

        duration = _duration_string(start_time, end_time)
        bar_size = _bar_size_string(unit_minutes)
        end_dt = end_time.astimezone(timezone.utc).strftime("%Y%m%d %H:%M:%S UTC")
        bars = self._ib.reqHistoricalData(
            contract,
            endDateTime=end_dt,
            durationStr=duration,
            barSizeSetting=bar_size,
            whatToShow="TRADES",
            useRTH=False,
            formatDate=2,  # epoch seconds
            keepUpToDate=False,
        ) or []
        out: list[BarRecord] = []
        for b in bars:
            ts = b.date
            if isinstance(ts, (int, float)):
                ts = datetime.fromtimestamp(ts, tz=timezone.utc)
            else:
                ts = _to_utc(ts) or datetime.now(tz=timezone.utc)
            if ts < start_time.astimezone(timezone.utc):
                continue
            out.append(BarRecord(
                timestamp=ts,
                open=float(b.open),
                high=float(b.high),
                low=float(b.low),
                close=float(b.close),
                volume=int(b.volume or 0),
            ))
            if len(out) >= limit:
                break
        return out

    # -- BrokerClient: orders ---------------------------------------------

    def _to_ib_order(self, order: Order) -> Any:
        """Translate a neutral Order to an `ib_insync` order object.

        Bracket orders are handled separately in `place_order` via
        `ib.bracketOrder` since they produce a parent + 2 children.
        """
        ib = self._ib_insync
        action = _side_to_action(order.side)
        qty = int(order.qty)
        if order.order_type == OrderType.MARKET:
            return ib.MarketOrder(action, qty)
        if order.order_type == OrderType.LIMIT:
            if order.limit_price is None:
                raise ValueError("LIMIT order requires limit_price")
            return ib.LimitOrder(action, qty, float(order.limit_price))
        if order.order_type == OrderType.STOP:
            if order.stop_price is None:
                raise ValueError("STOP order requires stop_price")
            return ib.StopOrder(action, qty, float(order.stop_price))
        raise ValueError(f"Unsupported order_type={order.order_type}")

    def place_order(self, order: Order) -> PlacedOrder:
        ib = self._ib_insync
        contract = self._contract_cache.get(order.contract_id)
        if contract is None:
            self.search_contract_by_id(order.contract_id)
            contract = self._contract_cache.get(order.contract_id)
        if contract is None:
            raise LookupError(f"Unknown contract_id={order.contract_id!r}")

        has_bracket = (order.stop_loss_ticks is not None
                       or order.take_profit_ticks is not None)
        if has_bracket:
            # Need an anchor price for SL/TP. Prefer the explicit limit;
            # fall back to a market-data snapshot for MARKET parents.
            anchor = order.limit_price
            if anchor is None:
                # MARKET parent: snapshot the bid/ask midpoint.
                ticker = self._ib.reqMktData(contract, "", snapshot=True, regulatorySnapshot=False)
                self._ib.sleep(0.25)
                bid = getattr(ticker, "bid", None) or 0.0
                ask = getattr(ticker, "ask", None) or 0.0
                anchor = (bid + ask) / 2.0 if bid and ask else getattr(ticker, "last", None) or 0.0
                if not anchor:
                    raise RuntimeError(
                        "Could not snapshot a market price for bracket anchor; "
                        "consider passing limit_price on the neutral Order."
                    )
            tick = self._neutral_contract_from_details(
                self._ib.reqContractDetails(contract)[0]
            ).tick_size or 0.01
            sl_ticks = order.stop_loss_ticks or 0
            tp_ticks = order.take_profit_ticks or 0
            sign = 1 if order.side == SideRequest.BUY else -1
            tp_price = anchor + sign * tp_ticks * tick if tp_ticks else anchor
            sl_price = anchor - sign * sl_ticks * tick if sl_ticks else anchor
            bracket = ib.bracketOrder(
                _side_to_action(order.side),
                int(order.qty),
                float(anchor),
                float(tp_price),
                float(sl_price),
            )
            parent_trade = None
            for o in bracket:
                t = self._ib.placeOrder(contract, o)
                if o is bracket.parent:
                    parent_trade = t
            assert parent_trade is not None
            return PlacedOrder(
                order_id=int(parent_trade.order.orderId),
                status=_map_status(parent_trade.orderStatus.status),
                raw={"bracket": [int(o.orderId) for o in bracket]},
            )

        ib_order = self._to_ib_order(order)
        trade = self._ib.placeOrder(contract, ib_order)
        return PlacedOrder(
            order_id=int(trade.order.orderId),
            status=_map_status(trade.orderStatus.status),
            raw={},
        )

    def _find_trade(self, order_id: int) -> Any | None:
        for t in self._ib.trades():
            if int(t.order.orderId) == int(order_id):
                return t
        return None

    def cancel_order(self, account_id: int, order_id: int) -> None:
        # account_id is informational here — IB cancels by orderId alone.
        _ = self._int_to_ib_account(account_id)
        trade = self._find_trade(order_id)
        if trade is None:
            raise LookupError(f"No open trade with orderId={order_id}")
        self._ib.cancelOrder(trade.order)

    def modify_order(
        self,
        *,
        account_id: int,
        order_id: int,
        limit_price: float | None = None,
        stop_price: float | None = None,
        qty: int | None = None,
    ) -> None:
        _ = self._int_to_ib_account(account_id)
        trade = self._find_trade(order_id)
        if trade is None:
            raise LookupError(f"No open trade with orderId={order_id}")
        if limit_price is not None:
            trade.order.lmtPrice = float(limit_price)
        if stop_price is not None:
            trade.order.auxPrice = float(stop_price)
        if qty is not None:
            trade.order.totalQuantity = int(qty)
        # IB's idiomatic modify: re-place the same orderId.
        self._ib.placeOrder(trade.contract, trade.order)

    def search_orders(
        self, account_id: int, start: datetime, end: datetime
    ) -> list[dict[str, Any]]:
        ib_acct = self._int_to_ib_account(account_id)
        completed = self._ib.reqCompletedOrders(apiOnly=False) or []
        out: list[dict[str, Any]] = []
        for t in completed:
            if getattr(t.order, "account", None) and t.order.account != ib_acct:
                continue
            out.append({
                "order_id": int(t.order.orderId),
                "perm_id": int(getattr(t.order, "permId", 0) or 0),
                "account": getattr(t.order, "account", ib_acct),
                "action": t.order.action,
                "qty": int(t.order.totalQuantity),
                "status": t.orderStatus.status,
                "contract_id": str(t.contract.conId),
            })
        return out

    def search_open_orders(self, account_id: int) -> list[dict[str, Any]]:
        ib_acct = self._int_to_ib_account(account_id)
        out: list[dict[str, Any]] = []
        for o in self._ib.openOrders():
            if getattr(o, "account", None) and o.account != ib_acct:
                continue
            out.append({
                "order_id": int(o.orderId),
                "perm_id": int(getattr(o, "permId", 0) or 0),
                "account": getattr(o, "account", ib_acct),
                "action": o.action,
                "qty": int(o.totalQuantity),
                "type": o.orderType,
                "lmt_price": float(getattr(o, "lmtPrice", 0.0) or 0.0),
                "aux_price": float(getattr(o, "auxPrice", 0.0) or 0.0),
            })
        return out

    # -- BrokerClient: positions ------------------------------------------

    def search_open_positions(self, account_id: int) -> list[Position]:
        ib_acct = self._int_to_ib_account(account_id)
        positions: list[Position] = []
        for p in self._ib.positions(account=ib_acct):
            if not p.position:
                continue
            positions.append(Position(
                account_id=account_id,
                contract_id=str(p.contract.conId),
                qty=int(p.position),
                average_price=float(p.avgCost or 0.0),
            ))
        return positions

    def close_position(self, account_id: int, contract_id: str) -> None:
        self._close_position_impl(account_id, contract_id, size=None)

    def close_position_partial(
        self, account_id: int, contract_id: str, size: int
    ) -> None:
        if size <= 0:
            raise ValueError("close_position_partial requires size > 0")
        self._close_position_impl(account_id, contract_id, size=int(size))

    def _close_position_impl(
        self, account_id: int, contract_id: str, size: int | None
    ) -> None:
        ib = self._ib_insync
        ib_acct = self._int_to_ib_account(account_id)
        existing = next(
            (p for p in self._ib.positions(account=ib_acct)
             if str(p.contract.conId) == str(contract_id) and p.position),
            None,
        )
        if existing is None:
            return  # nothing to close
        qty = int(existing.position)
        close_qty = abs(qty) if size is None else min(abs(qty), size)
        action = _opposing_action(qty)
        order = ib.MarketOrder(action, close_qty)
        self._ib.placeOrder(existing.contract, order)

    # -- BrokerClient: stream callbacks -----------------------------------

    def on_fill(self, handler: Callable[[Fill], None]) -> None:
        def _dispatch(trade, fill):  # ib_insync signature: (Trade, Fill)
            ex = fill.execution
            try:
                contract_id = str(trade.contract.conId)
                ib_acct = getattr(ex, "acctNumber", None) or self._account_id_str or ""
                neutral_acct = self._ib_to_int.get(ib_acct, 0)
                side = SideRequest.BUY if ex.side.upper().startswith("B") else SideRequest.SELL
                handler(Fill(
                    account_id=neutral_acct,
                    contract_id=contract_id,
                    order_id=int(trade.order.orderId),
                    side=side,
                    qty=int(ex.shares),
                    price=float(ex.price),
                    timestamp=_to_utc(ex.time) or datetime.now(timezone.utc),
                ))
            except Exception:  # pragma: no cover — handler safety net
                log.exception("on_fill handler failed")
        self._ib.execDetailsEvent += _dispatch

    def on_position_update(self, handler: Callable[[Position], None]) -> None:
        def _dispatch(p):
            try:
                ib_acct = getattr(p, "account", None) or self._account_id_str or ""
                neutral_acct = self._ib_to_int.get(ib_acct, 0)
                handler(Position(
                    account_id=neutral_acct,
                    contract_id=str(p.contract.conId),
                    qty=int(p.position),
                    average_price=float(p.avgCost or 0.0),
                ))
            except Exception:  # pragma: no cover
                log.exception("on_position_update handler failed")
        self._ib.positionEvent += _dispatch

    def on_bar(
        self, contract_id: str, unit_minutes: int, handler: Callable[[BarRecord], None]
    ) -> None:
        contract = self._contract_cache.get(contract_id)
        if contract is None:
            self.search_contract_by_id(contract_id)
            contract = self._contract_cache.get(contract_id)
        if contract is None:
            raise LookupError(f"Unknown contract_id={contract_id!r}")
        bar_size = _bar_size_string(unit_minutes)
        bars = self._ib.reqHistoricalData(
            contract,
            endDateTime="",
            durationStr="1 D",
            barSizeSetting=bar_size,
            whatToShow="TRADES",
            useRTH=False,
            formatDate=2,
            keepUpToDate=True,
        )
        self._bar_subs[(contract_id, unit_minutes)] = bars

        def _dispatch(bars_list, has_new_bar: bool):
            if not has_new_bar or not bars_list:
                return
            b = bars_list[-1]
            ts = b.date
            if isinstance(ts, (int, float)):
                ts = datetime.fromtimestamp(ts, tz=timezone.utc)
            else:
                ts = _to_utc(ts) or datetime.now(timezone.utc)
            try:
                handler(BarRecord(
                    timestamp=ts,
                    open=float(b.open),
                    high=float(b.high),
                    low=float(b.low),
                    close=float(b.close),
                    volume=int(b.volume or 0),
                ))
            except Exception:  # pragma: no cover
                log.exception("on_bar handler failed")
        bars.updateEvent += _dispatch

    # -- BrokerClient: session --------------------------------------------

    def validate_session(self) -> bool:
        return bool(self._ib.isConnected())
