# MNQ — `vcp` backtest

- Contract: `CON.F.US.MNQ.M26`
- Tick: 0.25  /  $0.50 per tick
- Trades emitted: **951**

## Headline

| Metric | Value |
|--------|-------|
| N trades | 951 |
| Wins / Losses / EOD | 317 / 296 / 338 |
| Win rate | 48% |
| Mean P/L (pts) | +0.775 |
| Total P/L (pts) | **+737.00** |
| Total P/L (USD, gross) | **$+1,474.00** |
| Net of commissions (~$0.74 RT) | **$+770.26** |

## By ICT killzone (entry bar)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_asian | 147 | 0 | 0 | 147 | +0.69 | +101.00 | 46% |
| kz_london | 160 | 76 | 84 | 0 | -1.57 | -251.75 | 48% |
| kz_london_close | 22 | 11 | 11 | 0 | +0.10 | +2.25 | 50% |
| kz_new_york | 69 | 42 | 27 | 0 | +7.76 | +535.50 | 61% |
| outside_kz | 553 | 188 | 174 | 191 | +0.63 | +350.00 | 48% |
| **TOTAL** | **951** | 317 | 296 | 338 | +0.77 | **+737.00** | 48% |

## By session (London/NY full + overlap)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 4 | 4 | 0 | 0 | +45.12 | +180.50 | 100% |
| outside_session | 497 | 95 | 76 | 326 | +1.31 | +650.25 | 47% |
| sess_london | 326 | 158 | 168 | 0 | -1.07 | -347.75 | 48% |
| sess_new_york | 124 | 60 | 52 | 12 | +2.05 | +254.00 | 52% |
| **TOTAL** | **951** | 317 | 296 | 338 | +0.77 | **+737.00** | 48% |

## By side

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| BUY | 515 | 176 | 152 | 187 | +1.72 | +883.25 | 50% |
| SELL | 436 | 141 | 144 | 151 | -0.34 | -146.25 | 46% |
| **TOTAL** | **951** | 317 | 296 | 338 | +0.77 | **+737.00** | 48% |