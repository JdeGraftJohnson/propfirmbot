# SIL — `session_reversal` backtest

- Contract: `CON.F.US.SIL.N26`
- Tick: 0.005  /  $5.00 per tick
- Trades emitted: **34**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 34 |
| Wins / Losses / EOD | 13 / 9 / 12 |
| Win rate | 56% |
| Mean P/L (pts) | +0.022 |
| Total P/L (pts) | **+0.75** |
| Total P/L (USD, gross) | **$+745.00** |
| Net of commissions (~$0.74 RT) | **$+719.84** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 12 | 0 | 0 | 12 | +0.00 | +0.02 | 50% |
| kz_london | 11 | 6 | 5 | 0 | +0.06 | +0.68 | 55% |
| outside_kz | 11 | 7 | 4 | 0 | +0.00 | +0.05 | 64% |
| **TOTAL** | **34** | 13 | 9 | 12 | +0.02 | **+0.75** | 56% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| outside_session | 12 | 0 | 0 | 12 | +0.00 | +0.02 | 50% |
| sess_london | 22 | 13 | 9 | 0 | +0.03 | +0.73 | 59% |
| **TOTAL** | **34** | 13 | 9 | 12 | +0.02 | **+0.75** | 56% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 13 | 5 | 4 | 4 | -0.02 | -0.30 | 46% |
| SELL | 21 | 8 | 5 | 8 | +0.05 | +1.05 | 62% |
| **TOTAL** | **34** | 13 | 9 | 12 | +0.02 | **+0.75** | 56% |