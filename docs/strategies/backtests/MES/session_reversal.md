# MES — `session_reversal` backtest

- Contract: `CON.F.US.MES.M26`
- Tick: 0.25  /  $1.25 per tick
- Trades emitted: **48**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 48 |
| Wins / Losses / EOD | 25 / 14 / 9 |
| Win rate | 69% |
| Mean P/L (pts) | +2.240 |
| Total P/L (pts) | **+107.50** |
| Total P/L (USD, gross) | **$+537.50** |
| Net of commissions (~$0.74 RT) | **$+501.98** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 9 | 0 | 0 | 9 | +1.33 | +12.00 | 89% |
| kz_london | 24 | 16 | 8 | 0 | +4.78 | +114.75 | 67% |
| outside_kz | 15 | 9 | 6 | 0 | -1.28 | -19.25 | 60% |
| **TOTAL** | **48** | 25 | 14 | 9 | +2.24 | **+107.50** | 69% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| outside_session | 9 | 0 | 0 | 9 | +1.33 | +12.00 | 89% |
| sess_london | 39 | 25 | 14 | 0 | +2.45 | +95.50 | 64% |
| **TOTAL** | **48** | 25 | 14 | 9 | +2.24 | **+107.50** | 69% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 26 | 12 | 7 | 7 | +0.11 | +2.75 | 69% |
| SELL | 22 | 13 | 7 | 2 | +4.76 | +104.75 | 68% |
| **TOTAL** | **48** | 25 | 14 | 9 | +2.24 | **+107.50** | 69% |