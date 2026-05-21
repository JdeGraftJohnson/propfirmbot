# MGC — `session_reversal` backtest

- Contract: `CON.F.US.MGC.M26`
- Tick: 0.1  /  $1.00 per tick
- Trades emitted: **51**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 51 |
| Wins / Losses / EOD | 22 / 13 / 16 |
| Win rate | 57% |
| Mean P/L (pts) | +2.629 |
| Total P/L (pts) | **+134.10** |
| Total P/L (USD, gross) | **$+1,341.00** |
| Net of commissions (~$0.74 RT) | **$+1,303.26** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 16 | 0 | 0 | 16 | +1.47 | +23.50 | 44% |
| kz_london | 19 | 12 | 7 | 0 | +0.98 | +18.60 | 63% |
| outside_kz | 16 | 10 | 6 | 0 | +5.75 | +92.00 | 62% |
| **TOTAL** | **51** | 22 | 13 | 16 | +2.63 | **+134.10** | 57% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| outside_session | 16 | 0 | 0 | 16 | +1.47 | +23.50 | 44% |
| sess_london | 35 | 22 | 13 | 0 | +3.16 | +110.60 | 63% |
| **TOTAL** | **51** | 22 | 13 | 16 | +2.63 | **+134.10** | 57% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 26 | 10 | 9 | 7 | +2.47 | +64.30 | 50% |
| SELL | 25 | 12 | 4 | 9 | +2.79 | +69.80 | 64% |
| **TOTAL** | **51** | 22 | 13 | 16 | +2.63 | **+134.10** | 57% |