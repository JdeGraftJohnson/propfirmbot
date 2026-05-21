# MGC — backtest summary

- Contract: `CON.F.US.MGC.M26`
- Tick: 0.1  /  $1.00 per tick
- Bars used: 48,090 1-min  (2026-03-252026-05-14 ET)

## Per-strategy headline

| Strategy | N | Win % | Pts | $ gross | $ net (≈$0.74 RT comm) |
|----------|---|-------|-----|---------|------------------------|
| bdm_orb | 66 | 41% | -68.95 | $-689.50 | **$-738.34** |
| consolidation | 17 | 35% | -4.05 | $-40.50 | **$-53.08** |
| session_reversal | 51 | 57% | +134.10 | $+1,341.00 | **$+1,303.26** |
| liquidity_sweep | 613 | 50% | +3.90 | $+39.00 | **$-414.62** |
| fibonacci | 34 | 41% | -14.70 | $-147.00 | **$-172.16** |
| vcp | 666 | 48% | -42.30 | $-423.00 | **$-915.84** |

## Strategy parameters (this asset)

- Consolidation `range_pts`: 7.0
- Liquidity sweep `min_pts`: 1.0
- Session reversal `rev_pts`: 5.0
- Fibonacci `touch_pts`: 1.0