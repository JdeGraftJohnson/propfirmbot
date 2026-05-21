# SIL — `liquidity_sweep` backtest

- Contract: `CON.F.US.SIL.N26`
- Tick: 0.005  /  $5.00 per tick
- Trades emitted: **269**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 269 |
| Wins / Losses / EOD | 85 / 115 / 69 |
| Win rate | 42% |
| Mean P/L (pts) | -0.021 |
| Total P/L (pts) | **-5.53** |
| Total P/L (USD, gross) | **$-5,535.00** |
| Net of commissions (~$0.74 RT) | **$-5,734.06** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 36 | 0 | 0 | 36 | -0.01 | -0.41 | 42% |
| kz_london | 32 | 11 | 21 | 0 | -0.03 | -1.10 | 34% |
| kz_london_close | 29 | 9 | 20 | 0 | -0.04 | -1.20 | 31% |
| kz_new_york | 61 | 29 | 32 | 0 | -0.01 | -0.65 | 48% |
| outside_kz | 111 | 36 | 42 | 33 | -0.02 | -2.17 | 44% |
| **TOTAL** | **269** | 85 | 115 | 69 | -0.02 | **-5.53** | 42% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 29 | 14 | 15 | 0 | -0.00 | -0.12 | 48% |
| outside_session | 99 | 14 | 17 | 68 | -0.01 | -1.41 | 42% |
| sess_london | 83 | 33 | 50 | 0 | -0.03 | -2.76 | 40% |
| sess_new_york | 58 | 24 | 33 | 1 | -0.02 | -1.23 | 41% |
| **TOTAL** | **269** | 85 | 115 | 69 | -0.02 | **-5.53** | 42% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 146 | 48 | 58 | 40 | -0.02 | -2.53 | 43% |
| SELL | 123 | 37 | 57 | 29 | -0.02 | -3.00 | 41% |
| **TOTAL** | **269** | 85 | 115 | 69 | -0.02 | **-5.53** | 42% |