# MES — `liquidity_sweep` backtest

- Contract: `CON.F.US.MES.M26`
- Tick: 0.25  /  $1.25 per tick
- Trades emitted: **294**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 294 |
| Wins / Losses / EOD | 119 / 126 / 49 |
| Win rate | 48% |
| Mean P/L (pts) | -0.150 |
| Total P/L (pts) | **-44.00** |
| Total P/L (USD, gross) | **$-220.00** |
| Net of commissions (~$0.74 RT) | **$-437.56** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 13 | 0 | 0 | 13 | +1.62 | +21.00 | 62% |
| kz_london | 32 | 11 | 21 | 0 | -1.49 | -47.75 | 34% |
| kz_london_close | 46 | 23 | 23 | 0 | -0.31 | -14.25 | 50% |
| kz_new_york | 86 | 44 | 42 | 0 | +0.14 | +12.00 | 51% |
| outside_kz | 117 | 41 | 40 | 36 | -0.13 | -15.00 | 48% |
| **TOTAL** | **294** | 119 | 126 | 49 | -0.15 | **-44.00** | 48% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 50 | 28 | 22 | 0 | +0.71 | +35.50 | 56% |
| outside_session | 54 | 6 | 3 | 45 | -0.41 | -22.00 | 50% |
| sess_london | 87 | 35 | 52 | 0 | -1.06 | -92.00 | 40% |
| sess_new_york | 103 | 50 | 49 | 4 | +0.33 | +34.50 | 50% |
| **TOTAL** | **294** | 119 | 126 | 49 | -0.15 | **-44.00** | 48% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 155 | 69 | 64 | 22 | +0.41 | +63.50 | 52% |
| SELL | 139 | 50 | 62 | 27 | -0.77 | -107.50 | 45% |
| **TOTAL** | **294** | 119 | 126 | 49 | -0.15 | **-44.00** | 48% |