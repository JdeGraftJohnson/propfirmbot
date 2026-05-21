# MCL — `session_reversal` backtest

- Contract: `CON.F.US.MCLE.M26`
- Tick: 0.01  /  $1.00 per tick
- Trades emitted: **31**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 31 |
| Wins / Losses / EOD | 9 / 12 / 10 |
| Win rate | 42% |
| Mean P/L (pts) | -0.034 |
| Total P/L (pts) | **-1.06** |
| Total P/L (USD, gross) | **$-106.00** |
| Net of commissions (~$0.74 RT) | **$-128.94** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 10 | 0 | 0 | 10 | -0.02 | -0.19 | 40% |
| kz_london | 10 | 2 | 8 | 0 | -0.46 | -4.63 | 20% |
| outside_kz | 11 | 7 | 4 | 0 | +0.34 | +3.76 | 64% |
| **TOTAL** | **31** | 9 | 12 | 10 | -0.03 | **-1.06** | 42% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| outside_session | 10 | 0 | 0 | 10 | -0.02 | -0.19 | 40% |
| sess_london | 21 | 9 | 12 | 0 | -0.04 | -0.87 | 43% |
| **TOTAL** | **31** | 9 | 12 | 10 | -0.03 | **-1.06** | 42% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 13 | 4 | 5 | 4 | -0.06 | -0.77 | 54% |
| SELL | 18 | 5 | 7 | 6 | -0.02 | -0.29 | 33% |
| **TOTAL** | **31** | 9 | 12 | 10 | -0.03 | **-1.06** | 42% |