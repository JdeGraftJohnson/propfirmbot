# MNQ — `session_reversal` backtest

- Contract: `CON.F.US.MNQ.M26`
- Tick: 0.25  /  $0.50 per tick
- Trades emitted: **52**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 52 |
| Wins / Losses / EOD | 29 / 11 / 12 |
| Win rate | 65% |
| Mean P/L (pts) | +16.005 |
| Total P/L (pts) | **+832.25** |
| Total P/L (USD, gross) | **$+1,664.50** |
| Net of commissions (~$0.74 RT) | **$+1,626.02** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 12 | 0 | 0 | 12 | +2.46 | +29.50 | 42% |
| kz_london | 24 | 19 | 5 | 0 | +26.20 | +628.75 | 79% |
| outside_kz | 16 | 10 | 6 | 0 | +10.88 | +174.00 | 62% |
| **TOTAL** | **52** | 29 | 11 | 12 | +16.00 | **+832.25** | 65% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| outside_session | 12 | 0 | 0 | 12 | +2.46 | +29.50 | 42% |
| sess_london | 40 | 29 | 11 | 0 | +20.07 | +802.75 | 72% |
| **TOTAL** | **52** | 29 | 11 | 12 | +16.00 | **+832.25** | 65% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 23 | 12 | 5 | 6 | +9.87 | +227.00 | 70% |
| SELL | 29 | 17 | 6 | 6 | +20.87 | +605.25 | 62% |
| **TOTAL** | **52** | 29 | 11 | 12 | +16.00 | **+832.25** | 65% |