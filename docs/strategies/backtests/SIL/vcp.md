# SIL — `vcp` backtest

- Contract: `CON.F.US.SIL.N26`
- Tick: 0.005  /  $5.00 per tick
- Trades emitted: **53**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 53 |
| Wins / Losses / EOD | 14 / 14 / 25 |
| Win rate | 42% |
| Mean P/L (pts) | -0.004 |
| Total P/L (pts) | **-0.22** |
| Total P/L (USD, gross) | **$-220.00** |
| Net of commissions (~$0.74 RT) | **$-259.22** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 2 | 0 | 0 | 2 | +0.00 | +0.00 | 50% |
| kz_london | 3 | 2 | 1 | 0 | +0.00 | +0.00 | 67% |
| kz_london_close | 1 | 1 | 0 | 0 | +0.11 | +0.11 | 100% |
| outside_kz | 47 | 11 | 13 | 23 | -0.01 | -0.34 | 38% |
| **TOTAL** | **53** | 14 | 14 | 25 | -0.00 | **-0.22** | 42% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| outside_session | 35 | 5 | 5 | 25 | -0.00 | -0.05 | 37% |
| sess_london | 6 | 3 | 3 | 0 | -0.02 | -0.12 | 50% |
| sess_new_york | 12 | 6 | 6 | 0 | -0.00 | -0.05 | 50% |
| **TOTAL** | **53** | 14 | 14 | 25 | -0.00 | **-0.22** | 42% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 29 | 6 | 10 | 13 | -0.02 | -0.56 | 41% |
| SELL | 24 | 8 | 4 | 12 | +0.01 | +0.34 | 42% |
| **TOTAL** | **53** | 14 | 14 | 25 | -0.00 | **-0.22** | 42% |