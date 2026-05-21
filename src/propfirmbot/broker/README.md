# Broker abstraction

This package defines the only boundary between the strategy / risk /
confluence / execution layers above and any real broker SDK below.

## What's in here

- `base.py` — the `BrokerClient` Protocol and neutral dataclasses
  (`Order`, `Position`, `Fill`, `BarRecord`, `Account`, `Contract`,
  `PlacedOrder`).
- `stub_adapter.py` — `StubBrokerClient`, which raises
  `NotImplementedError` on every method. Useful as the starting point
  for a new adapter, for tests that mock individual methods, and for
  backtests that read entirely from a local bar cache without ever
  touching the network.
- `ibkr_adapter.py` — `IBKRAdapter`, the reference concrete adapter,
  built on `ib_insync` (BSD-2-Clause) against Interactive Brokers'
  TWS / IB Gateway socket API.
- `ibkr_setup.md` — paper-trading setup guide (open the account,
  install TWS / Gateway, enable the API, wire it into the coordinator).

## Adapters

| Adapter             | Venue / SDK                  | Status     | Notes                              |
|---------------------|------------------------------|------------|------------------------------------|
| `StubBrokerClient`  | none                         | inert      | template for new adapters          |
| `IBKRAdapter`       | Interactive Brokers / `ib_insync` | reference  | futures-first; see `ibkr_setup.md` |

## What's *not* in here

No vendor SDKs, no JWT plumbing, no SignalR hub wiring, no payload
shapes, no numeric side/type enums, no hostnames. The layers above this
package never see any of that.

## Writing your own adapter

Subclass `BrokerClient` (or implement it structurally — it's a
`Protocol`) and translate between the neutral dataclasses in `base.py`
and your vendor SDK. The minimum surface the execution coordinator and
the backtest harness actually call:

- `retrieve_bars(...)` — historical OHLCV; the only method the backtest
  scripts care about (and even then only on a cache miss).
- `place_order(order: Order)` — the live coordinator's only write path.
- `search_accounts`, `search_open_positions`, `search_open_orders` —
  used by the startup account-isolation audit and by operator CLIs.
- `cancel_order`, `modify_order`, `close_position` — used by ad-hoc
  operator flows; safe to leave unimplemented at first.

If your venue exposes a streaming feed (fills / position updates / live
bars), wire it into the optional `on_fill`, `on_position_update`,
`on_bar` callbacks. The coordinator does not require them — it can be
driven by polling alone in development.

## License-clean venue candidates

This is *guidance*, not endorsement. Read each venue's terms of service
yourself before redistributing an adapter.

- **Interactive Brokers via `ib_insync`** (BSD-2-Clause). The most
  permissive of the mature options. IBKR's TWS / IB Gateway is
  redistributable in the sense that nothing in the IBKR API license bars
  an open-source wrapper from existing; `ib_insync` is the canonical
  example.
- **Alpaca** — their REST + WebSocket API has a developer-friendly TOS
  and an official Python SDK (`alpaca-py`, Apache-2.0). Futures support
  is limited; equities and crypto are first-class.
- **Tradovate** — read their developer TOS first; their API is closed
  enough that you should treat a community adapter as your work, not
  theirs, and keep the adapter package separate from this repo if you
  publish it.

## What does *not* belong in an adapter contributed back here

- Scraped or transcribed vendor documentation.
- Re-distributed vendor JSON schemas or OpenAPI specs whose license
  does not permit redistribution.
- Any account numbers, API keys, or sample payloads that aren't
  obviously synthetic.

If you contribute an adapter, the PR template (`CONTRIBUTING.md`) asks
you to confirm the venue's TOS permits it.
