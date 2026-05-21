# MCL — `vcp` backtest

- Contract: `CON.F.US.MCLE.M26`
- Tick: 0.01  /  $1.00 per tick
- Trades emitted: **16**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 16 |
| Wins / Losses / EOD | 1 / 7 / 8 |
| Win rate | 31% |
| Mean P/L (pts) | -0.036 |
| Total P/L (pts) | **-0.57** |
| Total P/L (USD, gross) | **$-57.00** |
| Net of commissions (~$0.74 RT) | **$-68.84** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 1 | 0 | 0 | 1 | -0.01 | -0.01 | 0% |
| outside_kz | 15 | 1 | 7 | 7 | -0.04 | -0.56 | 33% |
| **TOTAL** | **16** | 1 | 7 | 8 | -0.04 | **-0.57** | 31% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| outside_session | 16 | 1 | 7 | 8 | -0.04 | -0.57 | 31% |
| **TOTAL** | **16** | 1 | 7 | 8 | -0.04 | **-0.57** | 31% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 8 | 1 | 4 | 3 | -0.05 | -0.38 | 38% |
| SELL | 8 | 0 | 3 | 5 | -0.02 | -0.19 | 25% |
| **TOTAL** | **16** | 1 | 7 | 8 | -0.04 | **-0.57** | 31% |