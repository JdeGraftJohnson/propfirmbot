# MNQ — `consolidation` backtest

- Contract: `CON.F.US.MNQ.M26`
- Tick: 0.25  /  $0.50 per tick
- Trades emitted: **79**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 79 |
| Wins / Losses / EOD | 19 / 21 / 39 |
| Win rate | 46% |
| Mean P/L (pts) | +0.038 |
| Total P/L (pts) | **+3.00** |
| Total P/L (USD, gross) | **$+6.00** |
| Net of commissions (~$0.74 RT) | **$-52.46** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 13 | 0 | 0 | 13 | +3.88 | +50.50 | 69% |
| kz_london | 6 | 2 | 4 | 0 | -4.02 | -24.12 | 33% |
| outside_kz | 60 | 17 | 17 | 26 | -0.39 | -23.38 | 42% |
| **TOTAL** | **79** | 19 | 21 | 39 | +0.04 | **+3.00** | 46% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| outside_session | 67 | 15 | 13 | 39 | +0.70 | +47.00 | 48% |
| sess_london | 11 | 3 | 8 | 0 | -5.41 | -59.50 | 27% |
| sess_new_york | 1 | 1 | 0 | 0 | +15.50 | +15.50 | 100% |
| **TOTAL** | **79** | 19 | 21 | 39 | +0.04 | **+3.00** | 46% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 46 | 11 | 11 | 24 | +0.22 | +10.00 | 43% |
| SELL | 33 | 8 | 10 | 15 | -0.21 | -7.00 | 48% |
| **TOTAL** | **79** | 19 | 21 | 39 | +0.04 | **+3.00** | 46% |