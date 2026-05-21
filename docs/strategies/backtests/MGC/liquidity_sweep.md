# MGC — `liquidity_sweep` backtest

- Contract: `CON.F.US.MGC.M26`
- Tick: 0.1  /  $1.00 per tick
- Trades emitted: **613**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 613 |
| Wins / Losses / EOD | 214 / 219 / 180 |
| Win rate | 50% |
| Mean P/L (pts) | +0.006 |
| Total P/L (pts) | **+3.90** |
| Total P/L (USD, gross) | **$+39.00** |
| Net of commissions (~$0.74 RT) | **$-414.62** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 89 | 0 | 0 | 89 | +0.37 | +32.70 | 57% |
| kz_london | 82 | 40 | 42 | 0 | -0.13 | -10.80 | 49% |
| kz_london_close | 61 | 32 | 29 | 0 | -0.15 | -9.10 | 52% |
| kz_new_york | 108 | 57 | 51 | 0 | +0.48 | +51.40 | 53% |
| outside_kz | 273 | 85 | 97 | 91 | -0.22 | -60.30 | 47% |
| **TOTAL** | **613** | 214 | 219 | 180 | +0.01 | **+3.90** | 50% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 58 | 26 | 32 | 0 | -0.14 | -8.40 | 45% |
| outside_session | 243 | 29 | 36 | 178 | +0.05 | +12.90 | 50% |
| sess_london | 179 | 91 | 88 | 0 | -0.00 | -0.30 | 51% |
| sess_new_york | 133 | 68 | 63 | 2 | -0.00 | -0.30 | 53% |
| **TOTAL** | **613** | 214 | 219 | 180 | +0.01 | **+3.90** | 50% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 330 | 103 | 119 | 108 | -0.09 | -29.20 | 48% |
| SELL | 283 | 111 | 100 | 72 | +0.12 | +33.10 | 53% |
| **TOTAL** | **613** | 214 | 219 | 180 | +0.01 | **+3.90** | 50% |