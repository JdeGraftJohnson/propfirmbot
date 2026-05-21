# MCL — backtest summary

- Contract: `CON.F.US.MCLE.M26`
- Tick: 0.01  /  $1.00 per tick
- Bars used: 32,970 1-min  (2026-04-122026-05-14 ET)

## Per-strategy headline

| Strategy | N | Win % | Pts | $ gross | $ net (≈$0.74 RT comm) |
|----------|---|-------|-----|---------|------------------------|
| bdm_orb | 42 | 48% | -1.61 | $-160.50 | **$-191.58** |
| consolidation | 0 | 0% | +0.00 | $+0.00 | **$+0.00** |
| session_reversal | 31 | 42% | -1.06 | $-106.00 | **$-128.94** |
| liquidity_sweep | 401 | 49% | -3.11 | $-311.00 | **$-607.74** |
| fibonacci | 12 | 33% | -1.14 | $-114.00 | **$-122.88** |
| vcp | 16 | 31% | -0.57 | $-57.00 | **$-68.84** |

## Strategy parameters (this asset)

- Consolidation `range_pts`: 0.1
- Liquidity sweep `min_pts`: 0.05
- Session reversal `rev_pts`: 0.1
- Fibonacci `touch_pts`: 0.02