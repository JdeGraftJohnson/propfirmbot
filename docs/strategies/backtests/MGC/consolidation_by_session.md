# MGC Consolidation — session-segmented breakout backtest

- Contract: `CON.F.US.MGC.M26`  Bars: 48,090  Horizon: +30min

Each row = one A or S-tier zone breakout. Direction = sign of (break-bar close − zone mid). "TP" = price continued in that direction at +30 min; "SL" = reversed.


## 5-pt tracker — by killzone

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| A-tier-kz_asian | 1 | 1 | 0 | 0 | +3.10 | +3.10 | 100% |
| A-tier-kz_london | 1 | 1 | 0 | 0 | +46.70 | +46.70 | 100% |
| A-tier-outside_kz | 35 | 15 | 20 | 0 | +0.39 | +13.60 | 43% |
| S-tier-outside_kz | 4 | 1 | 3 | 0 | -0.30 | -1.20 | 25% |
| **TOTAL** | **41** | 18 | 23 | 0 | +1.52 | **+62.20** | 44% |

### 5-pt tracker — by broader session

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| A-tier-outside_session | 27 | 12 | 15 | 0 | +0.83 | +22.30 | 44% |
| A-tier-sess_london | 3 | 3 | 0 | 0 | +16.97 | +50.90 | 100% |
| A-tier-sess_new_york | 7 | 2 | 5 | 0 | -1.40 | -9.80 | 29% |
| S-tier-outside_session | 4 | 1 | 3 | 0 | -0.30 | -1.20 | 25% |
| **TOTAL** | **41** | 18 | 23 | 0 | +1.52 | **+62.20** | 44% |

## 7-pt tracker — by killzone

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| A-tier-kz_asian | 10 | 6 | 4 | 0 | +1.47 | +14.70 | 60% |
| A-tier-kz_london | 20 | 11 | 9 | 0 | +1.90 | +38.00 | 55% |
| A-tier-kz_london_close | 2 | 2 | 0 | 0 | +2.50 | +5.00 | 100% |
| A-tier-kz_new_york | 2 | 0 | 2 | 0 | -5.90 | -11.80 | 0% |
| A-tier-outside_kz | 131 | 62 | 69 | 0 | +0.58 | +76.10 | 47% |
| S-tier-kz_asian | 2 | 0 | 2 | 0 | -14.60 | -29.20 | 0% |
| S-tier-outside_kz | 15 | 9 | 6 | 0 | +1.01 | +15.10 | 60% |
| **TOTAL** | **182** | 90 | 92 | 0 | +0.59 | **+107.90** | 49% |

### 7-pt tracker — by broader session

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| A-tier-outside_session | 89 | 45 | 44 | 0 | +1.47 | +130.50 | 51% |
| A-tier-sess_london | 40 | 20 | 20 | 0 | +0.51 | +20.40 | 50% |
| A-tier-sess_new_york | 36 | 16 | 20 | 0 | -0.80 | -28.90 | 44% |
| S-tier-outside_session | 13 | 7 | 6 | 0 | -1.45 | -18.90 | 54% |
| S-tier-sess_london | 1 | 1 | 0 | 0 | +1.50 | +1.50 | 100% |
| S-tier-sess_new_york | 3 | 1 | 2 | 0 | +1.10 | +3.30 | 33% |
| **TOTAL** | **182** | 90 | 92 | 0 | +0.59 | **+107.90** | 49% |

## 10-pt tracker — by killzone

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| A-tier-kz_asian | 41 | 23 | 18 | 0 | +0.61 | +24.90 | 56% |
| A-tier-kz_london | 47 | 19 | 28 | 0 | -1.25 | -58.90 | 40% |
| A-tier-kz_london_close | 21 | 10 | 11 | 0 | +0.19 | +3.90 | 48% |
| A-tier-kz_new_york | 8 | 2 | 6 | 0 | -2.68 | -21.40 | 25% |
| A-tier-outside_kz | 166 | 96 | 70 | 0 | +1.35 | +224.30 | 58% |
| S-tier-kz_asian | 9 | 1 | 8 | 0 | -7.17 | -64.50 | 11% |
| S-tier-kz_london | 8 | 3 | 5 | 0 | -3.00 | -24.00 | 38% |
| S-tier-kz_new_york | 1 | 1 | 0 | 0 | +10.50 | +10.50 | 100% |
| S-tier-outside_kz | 67 | 31 | 36 | 0 | -0.59 | -39.30 | 46% |
| **TOTAL** | **368** | 186 | 182 | 0 | +0.15 | **+55.50** | 51% |

### 10-pt tracker — by broader session

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| A-tier-ldn_ny_overlap | 1 | 0 | 1 | 0 | -4.40 | -4.40 | 0% |
| A-tier-outside_session | 136 | 80 | 56 | 0 | +1.99 | +270.50 | 59% |
| A-tier-sess_london | 84 | 38 | 46 | 0 | -0.34 | -28.60 | 45% |
| A-tier-sess_new_york | 62 | 32 | 30 | 0 | -1.04 | -64.70 | 52% |
| S-tier-outside_session | 54 | 25 | 29 | 0 | -1.16 | -62.90 | 46% |
| S-tier-sess_london | 18 | 7 | 11 | 0 | -1.51 | -27.20 | 39% |
| S-tier-sess_new_york | 13 | 4 | 9 | 0 | -2.09 | -27.20 | 31% |
| **TOTAL** | **368** | 186 | 182 | 0 | +0.15 | **+55.50** | 51% |