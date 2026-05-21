# MES — `consolidation` backtest

- Contract: `CON.F.US.MES.M26`
- Tick: 0.25  /  $1.25 per tick
- Trades emitted: **170**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 170 |
| Wins / Losses / EOD | 55 / 47 / 68 |
| Win rate | 50% |
| Mean P/L (pts) | +0.268 |
| Total P/L (pts) | **+45.62** |
| Total P/L (USD, gross) | **$+228.12** |
| Net of commissions (~$0.74 RT) | **$+102.33** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 27 | 0 | 0 | 27 | +0.36 | +9.75 | 33% |
| kz_london | 25 | 12 | 13 | 0 | -0.45 | -11.12 | 48% |
| kz_london_close | 3 | 0 | 3 | 0 | -5.92 | -17.75 | 0% |
| kz_new_york | 8 | 5 | 3 | 0 | +1.42 | +11.38 | 62% |
| outside_kz | 107 | 38 | 28 | 41 | +0.50 | +53.38 | 55% |
| **TOTAL** | **170** | 55 | 47 | 68 | +0.27 | **+45.62** | 50% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 1 | 1 | 0 | 0 | +4.25 | +4.25 | 100% |
| outside_session | 116 | 28 | 20 | 68 | +0.46 | +53.88 | 50% |
| sess_london | 45 | 22 | 23 | 0 | -0.17 | -7.75 | 49% |
| sess_new_york | 8 | 4 | 4 | 0 | -0.59 | -4.75 | 50% |
| **TOTAL** | **170** | 55 | 47 | 68 | +0.27 | **+45.62** | 50% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 85 | 25 | 25 | 35 | -0.06 | -4.75 | 46% |
| SELL | 85 | 30 | 22 | 33 | +0.59 | +50.38 | 54% |
| **TOTAL** | **170** | 55 | 47 | 68 | +0.27 | **+45.62** | 50% |