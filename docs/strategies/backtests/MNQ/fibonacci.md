# MNQ — `fibonacci` backtest

- Contract: `CON.F.US.MNQ.M26`
- Tick: 0.25  /  $0.50 per tick
- Trades emitted: **40**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 40 |
| Wins / Losses / EOD | 16 / 21 / 3 |
| Win rate | 42% |
| Mean P/L (pts) | -3.138 |
| Total P/L (pts) | **-125.50** |
| Total P/L (USD, gross) | **$-251.00** |
| Net of commissions (~$0.74 RT) | **$-280.60** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_london_close | 12 | 3 | 9 | 0 | -7.17 | -86.00 | 25% |
| kz_new_york | 20 | 9 | 11 | 0 | -2.67 | -53.50 | 45% |
| outside_kz | 8 | 4 | 1 | 3 | +1.75 | +14.00 | 62% |
| **TOTAL** | **40** | 16 | 21 | 3 | -3.14 | **-125.50** | 42% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 20 | 9 | 11 | 0 | -2.67 | -53.50 | 45% |
| outside_session | 3 | 0 | 0 | 3 | -16.42 | -49.25 | 33% |
| sess_new_york | 17 | 7 | 10 | 0 | -1.34 | -22.75 | 41% |
| **TOTAL** | **40** | 16 | 21 | 3 | -3.14 | **-125.50** | 42% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 15 | 6 | 9 | 0 | -0.68 | -10.25 | 40% |
| SELL | 25 | 10 | 12 | 3 | -4.61 | -115.25 | 44% |
| **TOTAL** | **40** | 16 | 21 | 3 | -3.14 | **-125.50** | 42% |