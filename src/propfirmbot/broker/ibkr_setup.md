# Interactive Brokers — paper-trading setup

The `IBKRAdapter` in `ibkr_adapter.py` is the reference `BrokerClient`
implementation. It talks to a local TWS (Trader Workstation) or IB
Gateway process over the socket API via the BSD-2-Clause
[`ib_insync`](https://github.com/erdewit/ib_insync) wrapper.

## 1. Open a free IBKR paper account

- Go to <https://www.interactivebrokers.com/en/trading/free-demo.php>
  and request a free paper-trading account. No funding required.
- You will get a paper account id of the form `DU1234567`. (Live
  accounts are `U1234567`; the leading `D` denotes "demo".)

## 2. Install TWS or IB Gateway

Pick one — they expose the same socket API:

- **TWS** (full trading UI) — <https://www.interactivebrokers.com/en/trading/tws.php>
- **IB Gateway** (headless, lighter, better for servers) —
  <https://www.interactivebrokers.com/en/trading/ibgateway-stable.php>

Sign in with your paper credentials.

## 3. Enable the API

In TWS: **File → Global Configuration → API → Settings**
In IB Gateway: **Configure → Settings → API → Settings**

Then:

- Check **Enable ActiveX and Socket Clients**.
- Uncheck **Read-Only API** (otherwise `place_order` will fail silently).
- Set **Socket port** to match what you'll pass to `IBKRAdapter`:
  - `7497` — TWS paper
  - `7496` — TWS live
  - `4002` — IB Gateway paper
  - `4001` — IB Gateway live
- Add `127.0.0.1` to **Trusted IPs** if running locally.
- (Recommended) Check **Allow connections from localhost only** for
  development.
- (Recommended) Under **Precautions**, uncheck
  "Bypass Order Precautions for API Orders" *only* if you have a
  separate kill switch — leaving it checked is safer.

## 4. Install the optional `ibkr` extra

```bash
pip install propfirmbot[ibkr]
# or directly:
pip install ib_insync
```

## 5. Wire it up

```python
from propfirmbot.broker.ibkr_adapter import IBKRAdapter

with IBKRAdapter(host="127.0.0.1", port=7497,
                 account_id="DU1234567", paper=True) as broker:
    # Resolve the front-month MGC future and cache it.
    mgc = broker.resolve_future("MGC", exchange="COMEX")
    print("Trading", mgc.symbol, "tick_size=", mgc.tick_size)

    accounts = broker.search_accounts()
    print("Accounts:", accounts)
```

To drive the existing execution coordinator, pass the adapter where
`StubBrokerClient` would otherwise sit:

```python
from propfirmbot.execution.coordinator import ExecutionCoordinator
from propfirmbot.execution.order_router import OrderRouter
from propfirmbot.risk.prop_firm import PropFirmRisk

risk = PropFirmRisk(...)
broker = IBKRAdapter(port=7497, account_id="DU1234567")
router = OrderRouter(broker, risk, allowed_account_id=broker.search_accounts()[0].id)
coord = ExecutionCoordinator(..., client=broker)
```

## Cost to run

- **Paper account**: free. Delayed market data only.
- **Real-time CME futures data** (required for live MGC trading): one
  CME bundle is roughly **$10–11 / month** at retail; check IBKR's
  current market-data fee schedule.
- **Commissions** apply only when going live: MGC is currently around
  **$0.85 / round-turn** under the tiered schedule. Paper is $0.

## Troubleshooting

- **`API connection failed`** — TWS / Gateway not running, wrong port,
  or "Enable ActiveX and Socket Clients" unchecked.
- **Connection accepted but no data** — `clientId` collision with
  another process holding the same id; pass a different `client_id`.
- **`No security definition has been found`** — futures front-month
  rolled and your cached `conId` is stale; call `resolve_future(...)`
  again to refresh.
- **`HMDS query returned no data`** — you don't have the market-data
  subscription for that exchange (CME for MGC). Either subscribe, use
  delayed data (`ib.reqMarketDataType(3)` before `retrieve_bars`), or
  stay in paper.
- **Bar timestamps look off by hours** — TWS emits bars in its
  configured time zone. The adapter normalises to UTC, but if you see
  wall-clock drift, set TWS to UTC under
  **Configure → Settings → Display → Time Zone**.
- **`Order rejected — read-only API`** — uncheck "Read-Only API" in
  the API settings panel.

## What this adapter does *not* do (yet)

- Reconnect automatically if TWS drops the socket.
- Roll the front-month future as expiry approaches.
- Assert that the connected account has the necessary market-data
  subscriptions before issuing `reqHistoricalData`.

These are reasonable extensions for a production-grade adapter.
