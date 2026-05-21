# SIL — backtest summary

- Contract: `CON.F.US.SIL.N26`
- Tick: 0.005  /  $5.00 per tick
- Bars used: 27,147 1-min  (2026-04-122026-05-14 ET)

## Per-strategy headline

| Strategy | N | Win % | Pts | $ gross | $ net (≈$0.74 RT comm) |
|----------|---|-------|-----|---------|------------------------|
| bdm_orb | 44 | 48% | -0.67 | $-667.50 | **$-700.06** |
| consolidation | 2 | 50% | -0.20 | $-200.00 | **$-201.48** |
| session_reversal | 34 | 56% | +0.75 | $+745.00 | **$+719.84** |
| liquidity_sweep | 269 | 42% | -5.53 | $-5,535.00 | **$-5,734.06** |
| fibonacci | 9 | 56% | +0.10 | $+100.00 | **$+93.34** |
| vcp | 53 | 42% | -0.22 | $-220.00 | **$-259.22** |

## Strategy parameters (this asset)

- Consolidation `range_pts`: 0.1
- Liquidity sweep `min_pts`: 0.03
- Session reversal `rev_pts`: 0.05
- Fibonacci `touch_pts`: 0.02