# MGC — `vcp` backtest

- Contract: `CON.F.US.MGC.M26`
- Tick: 0.1  /  $1.00 per tick
- Trades emitted: **666**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 666 |
| Wins / Losses / EOD | 207 / 217 / 241 |
| Win rate | 48% |
| Mean P/L (pts) | -0.064 |
| Total P/L (pts) | **-42.30** |
| Total P/L (USD, gross) | **$-423.00** |
| Net of commissions (~$0.74 RT) | **$-915.84** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 75 | 0 | 0 | 75 | +0.29 | +21.60 | 48% |
| kz_london | 97 | 40 | 57 | 0 | -1.21 | -117.40 | 41% |
| kz_london_close | 55 | 27 | 27 | 1 | +0.15 | +8.30 | 51% |
| kz_new_york | 23 | 8 | 15 | 0 | -2.35 | -54.10 | 35% |
| outside_kz | 416 | 132 | 118 | 165 | +0.24 | +99.30 | 50% |
| **TOTAL** | **666** | 207 | 217 | 241 | -0.06 | **-42.30** | 48% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 5 | 4 | 1 | 0 | +3.82 | +19.10 | 80% |
| outside_session | 329 | 64 | 57 | 208 | +0.23 | +77.20 | 49% |
| sess_london | 179 | 78 | 101 | 0 | -1.02 | -182.90 | 44% |
| sess_new_york | 153 | 61 | 58 | 33 | +0.29 | +44.30 | 50% |
| **TOTAL** | **666** | 207 | 217 | 241 | -0.06 | **-42.30** | 48% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 340 | 100 | 126 | 114 | -0.58 | -197.30 | 46% |
| SELL | 326 | 107 | 91 | 127 | +0.48 | +155.00 | 51% |
| **TOTAL** | **666** | 207 | 217 | 241 | -0.06 | **-42.30** | 48% |