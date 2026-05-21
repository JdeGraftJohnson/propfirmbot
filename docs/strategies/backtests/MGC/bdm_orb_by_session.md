# BDM ORB — session-segmented backtest

- Contract: `CON.F.US.MGC.M26`  Bars: 48,090  Trades: 66
- Entry-side trades only (EOD-flat exits excluded).

## By ICT killzone (of entry bar)

ICT killzones are sequential, not overlapping (Asian 20–23, London 03–06, NY 08–11, London Close 11–13 EDT).

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| kz_new_york | 66 | 27 | 39 | 0 | -1.04 | -68.95 | 41% |
| **TOTAL** | **66** | 27 | 39 | 0 | -1.04 | **-68.95** | 41% |

## By broader session window (London full + NY full + their overlap)

London-full = 03:00–11:00 EDT, NY-full = 09:30–16:00 EDT, **overlap = 09:30–11:00**.

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| ldn_ny_overlap | 66 | 27 | 39 | 0 | -1.04 | -68.95 | 41% |
| **TOTAL** | **66** | 27 | 39 | 0 | -1.04 | **-68.95** | 41% |

## By kind × side × killzone (the full breakdown)

| Group | N | TP | SL | EOD | Mean (pts) | Total (pts) | Win % |
|-------|---|----|----|-----|------------|-------------|-------|
| continuation-BUY-kz_new_york | 18 | 6 | 12 | 0 | -2.49 | -44.75 | 33% |
| continuation-SELL-kz_new_york | 17 | 7 | 10 | 0 | -1.70 | -28.90 | 41% |
| reversal-BUY-kz_new_york | 16 | 8 | 8 | 0 | +1.69 | +27.00 | 50% |
| reversal-SELL-kz_new_york | 15 | 6 | 9 | 0 | -1.49 | -22.30 | 40% |
| **TOTAL** | **66** | 27 | 39 | 0 | -1.04 | **-68.95** | 41% |