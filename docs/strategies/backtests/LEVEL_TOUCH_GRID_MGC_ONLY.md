# LevelTouchMeanReversion — MGC standalone, 16-cell grid

## Spec
- Strategy: enter at PDH/PDL/PWH/PWL/PMH/PML touches with consolidation+EMA confluence
- SELL at high levels (rejection wick), BUY at low levels (bounce)
- Confluence: ConsolidationTracker active + EMA9/21 bias matches direction
- DLL=$400/23h, max 5 trades, per-trade $300/$500 high-conf, RR=3:1
- MGC standalone — no MES/SIL context

## Results matrix

| Mode | Pattern | Entry | Lookback | N | Wins | WR | TP | SL | EOD | WC | Days | Cap | Net $ |
|------|--------|-------|----------|---|------|----|----|----|----|----|------|-----|-------|
| custom_3w | 5m | 1m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 5m | 1m | 45d | 1 | 0 | 0% | 0 | 1 | 0 | 0 | 1 | 0 | $-26.74 |
| custom_3w | 5m | 5m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 5m | 5m | 45d | 1 | 0 | 0% | 0 | 1 | 0 | 0 | 1 | 0 | $-111.74 |
| custom_3w | 15m | 1m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 15m | 1m | 45d | 1 | 0 | 0% | 0 | 1 | 0 | 0 | 1 | 0 | $-243.74 |
| custom_3w | 15m | 5m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 15m | 5m | 45d | 1 | 0 | 0% | 0 | 1 | 0 | 0 | 1 | 0 | $-90.74 |
| ict_kz_only | 5m | 1m | 30d | 2 | 1 | 50% | 1 | 1 | 0 | 0 | 2 | 0 | $+188.52 |
| ict_kz_only | 5m | 1m | 45d | 2 | 1 | 50% | 1 | 1 | 0 | 0 | 2 | 0 | $+188.52 |
| ict_kz_only | 5m | 5m | 30d | 2 | 1 | 50% | 1 | 1 | 0 | 0 | 2 | 0 | $+145.52 |
| ict_kz_only | 5m | 5m | 45d | 2 | 1 | 50% | 1 | 1 | 0 | 0 | 2 | 0 | $+145.52 |
| ict_kz_only | 15m | 1m | 30d | 2 | 0 | 0% | 0 | 2 | 0 | 0 | 2 | 0 | $-268.48 |
| ict_kz_only | 15m | 1m | 45d | 1 | 0 | 0% | 0 | 1 | 0 | 0 | 1 | 0 | $-243.74 |
| ict_kz_only | 15m | 5m | 30d | 2 | 0 | 0% | 0 | 2 | 0 | 0 | 2 | 0 | $-174.48 |
| ict_kz_only | 15m | 5m | 45d | 1 | 0 | 0% | 0 | 1 | 0 | 0 | 1 | 0 | $-90.74 |

## Aggregate by time-mode

- **custom_3w**: 4 fires, 0 wins (0% WR), net **$-472.96** across 8 cells
- **ict_kz_only**: 14 fires, 4 wins (29% WR), net **$-109.36** across 8 cells

## Best cell

**ict_kz_only** pattern=5m entry=1m lookback=30d → **$+188.52** (n=2, wr=50%)
