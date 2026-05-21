# Granularity × R:R sweep (live rules)

12-cell grid. DLL=$500, per-trade $300/$500, unlimited trades. Filter stack on. EMA tracking but not filtering.

## Net $ (after $0.74 RT commission)

| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |
|---------------------|----:|----:|----:|
| 1m | $+656.58 | $+843.08 | $+298.58 |
| 3m | $+1,186.54 | $-70.20 | $-70.20 |
| 5m | $+2,063.28 | $+2,120.78 | $+1,251.54 |
| 15m | $-1,174.06 | $-1,120.10 | $-1,712.28 |

## Trade count (N) per cell

| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |
|---------------------|----:|----:|----:|
| 1m | 8 | 8 | 8 |
| 3m | 4 | 5 | 5 |
| 5m | 3 | 3 | 4 |
| 15m | 19 | 15 | 22 |

## Win rate per cell

| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |
|---------------------|----:|----:|----:|
| 1m | 50% | 38% | 12% |
| 3m | 50% | 20% | 20% |
| 5m | 100% | 100% | 50% |
| 15m | 16% | 13% | 14% |

## Best cell

**5m bars × 2:1 RR** = $+2,120.78 net (n=3, wins=3, qty≥2=0)

## Caveats
- Strategies tuned for 1m bars. 15m results are degenerate (BDM ORB window = 1 bar).
- Tiny samples per cell (N usually < 25). Single-day-luck risk dominates.
- Same single-front-month / 50-day window.
