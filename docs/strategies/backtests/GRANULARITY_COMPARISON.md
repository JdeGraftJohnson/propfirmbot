# Granularity comparison — live-rules backtest at 1m / 3m / 5m / 15m

Operator config: DLL=$500, per-trade $300/$500, unlimited trades. Filter stack on (Context + Level + Gate). EMA tracking but not filtering.

## Results

| Granularity | Bars | Fires | WR | TP | SL | EOD | qty≥2 | Days w/ fires | Max fires/day | Net $ |
|------------|-----:|------:|---:|----|----|----|------:|---------------:|--------------:|------:|
| 1m | 233,213 | 8 | 12% | 0 | 7 | 1 | 2 | 2 | 7 | $+298.58 |
| 3m | 78,951 | 5 | 20% | 0 | 4 | 1 | 2 | 2 | 4 | $-70.20 |
| 5m | 47,605 | 4 | 50% | 1 | 2 | 1 | 1 | 2 | 3 | $+1,251.54 |
| 15m | 15,942 | 22 | 14% | 0 | 17 | 5 | 2 | 17 | 3 | $-1,712.28 |

## Caveats

- Strategies are tuned for 1-min bars. Coarser timeframes degrade pattern detection: BDM ORB's 09:30–09:45 window is 5 bars at 3m, 3 bars at 5m, **1 bar at 15m** (degenerate).
- ConsolidationTracker tier promotion is time-based (minutes elapsed), so it works across granularities. But mgc_liquidity_sweep `lookback=20` is bar-count, so 20×N min scales: 20m→60m→100m→300m of lookback respectively.
- Forward-scan TP/SL precision degrades on coarser bars; same-bar TP+SL ambiguity widens.