# MES — `vcp` backtest

- Contract: `CON.F.US.MES.M26`
- Tick: 0.25  /  $1.25 per tick
- Trades emitted: **954**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 954 |
| Wins / Losses / EOD | 343 / 314 / 296 |
| Win rate | 49% |
| Mean P/L (pts) | +0.292 |
| Total P/L (pts) | **+278.25** |
| Total P/L (USD, gross) | **$+1,391.25** |
| Net of commissions (~$0.74 RT) | **$+685.29** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 133 | 0 | 0 | 133 | -0.04 | -5.25 | 38% |
| kz_london | 141 | 61 | 80 | 0 | -0.92 | -129.50 | 43% |
| kz_london_close | 74 | 38 | 35 | 1 | +0.31 | +23.00 | 53% |
| kz_new_york | 105 | 60 | 45 | 0 | +0.77 | +81.00 | 57% |
| outside_kz | 501 | 184 | 154 | 162 | +0.62 | +309.00 | 50% |
| **TOTAL** | **954** | 343 | 314 | 296 | +0.29 | **+278.25** | 49% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 39 | 22 | 17 | 0 | +0.72 | +28.25 | 56% |
| outside_session | 397 | 77 | 50 | 270 | +0.57 | +226.50 | 46% |
| sess_london | 316 | 157 | 159 | 0 | -0.02 | -6.00 | 50% |
| sess_new_york | 202 | 87 | 88 | 26 | +0.15 | +29.50 | 51% |
| **TOTAL** | **954** | 343 | 314 | 296 | +0.29 | **+278.25** | 49% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 516 | 194 | 154 | 167 | +0.66 | +342.50 | 51% |
| SELL | 438 | 149 | 160 | 129 | -0.15 | -64.25 | 45% |
| **TOTAL** | **954** | 343 | 314 | 296 | +0.29 | **+278.25** | 49% |