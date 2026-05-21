# MNQ — `liquidity_sweep` backtest

- Contract: `CON.F.US.MNQ.M26`
- Tick: 0.25  /  $0.50 per tick
- Trades emitted: **288**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 288 |
| Wins / Losses / EOD | 120 / 112 / 56 |
| Win rate | 52% |
| Mean P/L (pts) | -1.099 |
| Total P/L (pts) | **-316.50** |
| Total P/L (USD, gross) | **$-633.00** |
| Net of commissions (~$0.74 RT) | **$-846.12** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 19 | 0 | 0 | 19 | +4.00 | +76.00 | 63% |
| kz_london | 29 | 10 | 19 | 0 | -4.73 | -137.25 | 34% |
| kz_london_close | 37 | 18 | 19 | 0 | -3.49 | -129.00 | 49% |
| kz_new_york | 83 | 48 | 35 | 0 | +0.88 | +73.00 | 58% |
| outside_kz | 120 | 44 | 39 | 37 | -1.66 | -199.25 | 51% |
| **TOTAL** | **288** | 120 | 112 | 56 | -1.10 | **-316.50** | 52% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 53 | 31 | 22 | 0 | +2.51 | +133.25 | 58% |
| outside_session | 65 | 7 | 3 | 55 | -2.04 | -132.75 | 55% |
| sess_london | 79 | 36 | 43 | 0 | -4.24 | -334.75 | 46% |
| sess_new_york | 91 | 46 | 44 | 1 | +0.20 | +17.75 | 51% |
| **TOTAL** | **288** | 120 | 112 | 56 | -1.10 | **-316.50** | 52% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 150 | 66 | 55 | 29 | +0.98 | +147.75 | 55% |
| SELL | 138 | 54 | 57 | 27 | -3.36 | -464.25 | 49% |
| **TOTAL** | **288** | 120 | 112 | 56 | -1.10 | **-316.50** | 52% |