# propfirmbot

An open-source futures-trading **strategy framework** with pluggable
broker adapters. The strategy, risk, indicator, and confluence layers
are broker-agnostic; the broker boundary is a single Protocol
(`BrokerClient`) that you implement against the SDK of your choice.

The framework ships with:

- A multi-strategy execution coordinator with per-strategy context and
  level filters, a multi-family **streaming confluence rate equation**
  gate, and a structured per-play audit log.
- A multi-tier risk module (`PropFirmRisk`) modelled on common prop-firm
  evaluation rules (daily loss cap, trailing drawdown, per-trade max
  loss, per-session trade-count throttle).
- A library of strategies — DXY-confluence ORB, BDM ORB, level-touch,
  EMA-aligned trend, regime-conditioned consolidation breakout,
  Fibonacci golden-zone retracements, liquidity-sweep reversals, VCP
  continuations, inverse-gold confluence — plus the matching Pine
  Editor scripts under `Strategy Scripts (Pine Editor)/`.
- A pure-Python backtest harness (`scripts/backtest_*.py`) that scores
  every emitted intent forward bar-by-bar against its bracket, with
  cached bars on disk so a single fetch supports unlimited replay.
- Reference indicators: daily/weekly H/L tracker, EMA tracker, ATR /
  ATR-percentile, ICT killzones, synthetic-DXY aggregator, regime
  sensor.

## Architecture

```
                   +-------------------------------------+
                   |    strategy/* (pure, broker-free)   |
                   |   indicators/*    risk/*            |
                   |   confluence/*    audit/*  state/*  |
                   +------------------+------------------+
                                      |
                                      v
                   +-------------------------------------+
                   |   execution/ coordinator + router   |
                   |   (account whitelist, risk veto,    |
                   |    confluence gate, audit log)      |
                   +------------------+------------------+
                                      |   speaks neutral dataclasses:
                                      |   Order, Position, Fill, BarRecord
                                      v
                   +-------------------------------------+
                   |   broker/ BrokerClient Protocol     |  <-- you implement
                   +------------------+------------------+
                                      |
                                      v
                            your broker's SDK
```

Everything above the `broker/` package is broker-agnostic and is what
this repository ships. The `broker/` package itself ships the
`BrokerClient` Protocol, the neutral dataclasses crossing the
boundary, an inert `StubBrokerClient`, and `IBKRAdapter` — a reference
adapter built on `ib_insync` against Interactive Brokers' TWS /
IB Gateway. See `src/propfirmbot/broker/ibkr_setup.md` for the
paper-trading walkthrough; wire any other venue's SDK against
`BrokerClient` the same way.

### Cost to run

- **Paper trading via IBKR**: $0 — paper account is free, includes
  delayed market data.
- **Live CME futures data** (required to trade MGC / ES / NQ / CL
  intraday with real-time bars): roughly $10/month per exchange bundle,
  set on your IBKR account.
- **Commissions**: paper is $0; live MGC is ~$0.85 / round-turn under
  IBKR's tiered schedule. Always audit the current schedule yourself
  before going live.

## Implementing a broker adapter

See `src/propfirmbot/broker/README.md` for full guidance. The short
version:

1. Pick a venue whose terms of service permit redistribution and
   derivative works — Interactive Brokers via
   [`ib_insync`](https://github.com/erdewit/ib_insync) (BSD-2-Clause) is
   the canonical license-clean choice. Alpaca's official SDK
   (Apache-2.0) is another option for equities and crypto. Read the
   TOS of any other venue before publishing an adapter.
2. Subclass `propfirmbot.broker.BrokerClient` (or implement the
   Protocol structurally) and translate between the neutral dataclasses
   (`Order`, `Position`, `Fill`, `BarRecord`, ...) and your vendor SDK.
3. Pass an instance into `OrderRouter(client, risk, allowed_account_id=...)`
   and into `ExecutionCoordinator(..., client=...)`. That's it — the
   strategy and risk layers don't change.

## Running the tests

```bash
PYTHONPATH=src python3 -m pytest -q
```

## Running a backtest

The backtest harness reads cached bars from `scripts/.bar_cache/`. With
the cache populated, no broker is required:

```bash
PYTHONPATH=src python3 scripts/backtest_dxy_orb.py
```

On a cache miss the scripts call into a `PropFirmClient` shim
(`scripts/_broker_helpers.py`) that raises `NotImplementedError` — replace
that shim with a thin wrapper around your `BrokerClient` adapter to pull
fresh history.

## Layout

```
src/propfirmbot/
  strategy/          # strategy abstractions + concrete strategies
  indicators/        # EMA, levels, ATR, killzones, synthetic-DXY
  risk/              # PropFirmRisk + sizing + stops
  confluence/        # streaming-rate gate, context/level filters, regime
  state/             # durable level snapshots
  audit/             # per-play JSONL log
  execution/         # coordinator, router, backfiller, isolation audit
  broker/            # BrokerClient Protocol + neutral dataclasses + stub
  cli.py             # operator CLI stubs
tests/               # pytest suite
scripts/             # backtest harness + report generators
Strategy Scripts (Pine Editor)/   # TradingView Pine scripts
docs/                # strategy specs, backtest reports, runbooks
```

## Status

The strategy and risk layers are exercised by a pytest suite and a
multi-symbol backtest harness; the broker abstraction is new and ships
with no concrete adapter. Run any of this against real money only after
you have audited your adapter and the risk parameters in
`risk/prop_firm.py` against your venue and account.

## License

MIT — see `LICENSE`. See `PROVENANCE.md` for what is and is not the
authors' original work.
