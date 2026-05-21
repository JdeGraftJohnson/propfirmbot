# MCL — `fibonacci` backtest

- Contract: `CON.F.US.MCLE.M26`
- Tick: 0.01  /  $1.00 per tick
- Trades emitted: **12**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 12 |
| Wins / Losses / EOD | 4 / 8 / 0 |
| Win rate | 33% |
| Mean P/L (pts) | -0.095 |
| Total P/L (pts) | **-1.14** |
| Total P/L (USD, gross) | **$-114.00** |
| Net of commissions (~$0.74 RT) | **$-122.88** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_london_close | 1 | 0 | 1 | 0 | -0.12 | -0.12 | 0% |
| kz_new_york | 9 | 4 | 5 | 0 | -0.02 | -0.16 | 44% |
| outside_kz | 2 | 0 | 2 | 0 | -0.43 | -0.86 | 0% |
| **TOTAL** | **12** | 4 | 8 | 0 | -0.09 | **-1.14** | 33% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 9 | 4 | 5 | 0 | -0.02 | -0.16 | 44% |
| sess_new_york | 3 | 0 | 3 | 0 | -0.33 | -0.98 | 0% |
| **TOTAL** | **12** | 4 | 8 | 0 | -0.09 | **-1.14** | 33% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 8 | 3 | 5 | 0 | -0.05 | -0.37 | 38% |
| SELL | 4 | 1 | 3 | 0 | -0.19 | -0.77 | 25% |
| **TOTAL** | **12** | 4 | 8 | 0 | -0.09 | **-1.14** | 33% |