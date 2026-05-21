# MCL — `liquidity_sweep` backtest

- Contract: `CON.F.US.MCLE.M26`
- Tick: 0.01  /  $1.00 per tick
- Trades emitted: **401**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 401 |
| Wins / Losses / EOD | 159 / 158 / 84 |
| Win rate | 49% |
| Mean P/L (pts) | -0.008 |
| Total P/L (pts) | **-3.11** |
| Total P/L (USD, gross) | **$-311.00** |
| Net of commissions (~$0.74 RT) | **$-607.74** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 37 | 0 | 0 | 37 | -0.02 | -0.74 | 38% |
| kz_london | 59 | 33 | 26 | 0 | +0.00 | +0.23 | 56% |
| kz_london_close | 47 | 27 | 20 | 0 | -0.00 | -0.17 | 57% |
| kz_new_york | 75 | 37 | 38 | 0 | +0.01 | +0.54 | 49% |
| outside_kz | 183 | 62 | 74 | 47 | -0.02 | -2.97 | 46% |
| **TOTAL** | **401** | 159 | 158 | 84 | -0.01 | **-3.11** | 49% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 38 | 23 | 15 | 0 | +0.07 | +2.72 | 61% |
| outside_session | 120 | 18 | 21 | 81 | -0.00 | -0.52 | 43% |
| sess_london | 138 | 67 | 71 | 0 | -0.03 | -3.97 | 49% |
| sess_new_york | 105 | 51 | 51 | 3 | -0.01 | -1.34 | 51% |
| **TOTAL** | **401** | 159 | 158 | 84 | -0.01 | **-3.11** | 49% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 216 | 85 | 87 | 44 | -0.01 | -2.30 | 49% |
| SELL | 185 | 74 | 71 | 40 | -0.00 | -0.81 | 49% |
| **TOTAL** | **401** | 159 | 158 | 84 | -0.01 | **-3.11** | 49% |