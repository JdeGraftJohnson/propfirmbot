# MGC LONGS-only — 3×3 granularity × R:R grid

Live-rules config:
- DLL = $350 / Globex day (18:00 ET → 17:00 ET, reset at 18:00)
- Max 5 trades / Globex day (manual reset enforced — but auto-reset at day boundary in this backtest)
- Per-trade caps: $300 normal / $500 high-conf (≥2 family)
- Long-only: every strategy's SELL intent is dropped pre-gate
- Cross-asset context-only bindings (MES/MNQ/MCL/SIL) also long-only
- Filter stack: ContextFilter + LevelConfluenceFilter + ConfluenceGate

## Net $ grid

| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |
|---------------------|----:|----:|----:|
| 3m | $+2,011.02 | $+917.02 | $+917.02 |
| 5m | $+2,120.28 | $+1,670.78 | $+859.28 |
| 15m | $+1,263.78 | $+2,166.78 | $+1,998.78 |

## Trade count per cell

| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |
|---------------------|----:|----:|----:|
| 3m | 2 | 2 | 2 |
| 5m | 3 | 3 | 3 |
| 15m | 3 | 3 | 3 |

## Win rate per cell

| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |
|---------------------|----:|----:|----:|
| 3m | 100% | 50% | 50% |
| 5m | 100% | 67% | 33% |
| 15m | 67% | 67% | 67% |

## Cap-hit days (5 trades reached) per cell

| Granularity ↓ / RR → | 1:1 | 2:1 | 3:1 |
|---------------------|----:|----:|----:|
| 3m | 0 | 0 | 0 |
| 5m | 0 | 0 | 0 |
| 15m | 0 | 0 | 0 |

## Best cell

**15m bars × 2:1 R:R** = **$+2,166.78 net**  (n=3, wr=67%, qty≥2=2, cap-hit-days=0/3)