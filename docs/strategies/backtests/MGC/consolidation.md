# MGC — `consolidation` backtest

- Contract: `CON.F.US.MGC.M26`
- Tick: 0.1  /  $1.00 per tick
- Trades emitted: **17**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 17 |
| Wins / Losses / EOD | 3 / 3 / 11 |
| Win rate | 35% |
| Mean P/L (pts) | -0.238 |
| Total P/L (pts) | **-4.05** |
| Total P/L (USD, gross) | **$-40.50** |
| Net of commissions (~$0.74 RT) | **$-53.08** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 2 | 0 | 0 | 2 | -1.40 | -2.80 | 0% |
| outside_kz | 15 | 3 | 3 | 9 | -0.08 | -1.25 | 40% |
| **TOTAL** | **17** | 3 | 3 | 11 | -0.24 | **-4.05** | 35% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| outside_session | 13 | 1 | 2 | 10 | -0.56 | -7.25 | 31% |
| sess_london | 1 | 1 | 0 | 0 | +5.10 | +5.10 | 100% |
| sess_new_york | 3 | 1 | 1 | 1 | -0.63 | -1.90 | 33% |
| **TOTAL** | **17** | 3 | 3 | 11 | -0.24 | **-4.05** | 35% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 11 | 2 | 2 | 7 | -0.41 | -4.55 | 36% |
| SELL | 6 | 1 | 1 | 4 | +0.08 | +0.50 | 33% |
| **TOTAL** | **17** | 3 | 3 | 11 | -0.24 | **-4.05** | 35% |