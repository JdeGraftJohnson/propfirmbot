# MES — `fibonacci` backtest

- Contract: `CON.F.US.MES.M26`
- Tick: 0.25  /  $1.25 per tick
- Trades emitted: **35**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 35 |
| Wins / Losses / EOD | 23 / 9 / 3 |
| Win rate | 69% |
| Mean P/L (pts) | +1.321 |
| Total P/L (pts) | **+46.25** |
| Total P/L (USD, gross) | **$+231.25** |
| Net of commissions (~$0.74 RT) | **$+205.35** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_london_close | 7 | 5 | 2 | 0 | +2.07 | +14.50 | 71% |
| kz_new_york | 21 | 14 | 7 | 0 | +1.07 | +22.50 | 67% |
| outside_kz | 7 | 4 | 0 | 3 | +1.32 | +9.25 | 71% |
| **TOTAL** | **35** | 23 | 9 | 3 | +1.32 | **+46.25** | 69% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 21 | 14 | 7 | 0 | +1.07 | +22.50 | 67% |
| outside_session | 3 | 0 | 0 | 3 | -0.42 | -1.25 | 33% |
| sess_new_york | 11 | 9 | 2 | 0 | +2.27 | +25.00 | 82% |
| **TOTAL** | **35** | 23 | 9 | 3 | +1.32 | **+46.25** | 69% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 17 | 12 | 4 | 1 | +1.16 | +19.75 | 71% |
| SELL | 18 | 11 | 5 | 2 | +1.47 | +26.50 | 67% |
| **TOTAL** | **35** | 23 | 9 | 3 | +1.32 | **+46.25** | 69% |