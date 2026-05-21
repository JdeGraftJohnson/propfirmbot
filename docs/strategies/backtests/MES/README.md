# MES — backtest summary

- Contract: `CON.F.US.MES.M26`
- Tick: 0.25  /  $1.25 per tick
- Bars used: 60,171 1-min  (2026-03-152026-05-14 ET)

## Per-strategy headline

| Strategy | N | Win % | Pts | $ gross | $ net (≈$0.74 RT comm) |
|----------|---|-------|-----|---------|------------------------|
| bdm_orb | 77 | 53% | -20.12 | $-100.62 | **$-157.60** |
| consolidation | 170 | 50% | +45.62 | $+228.12 | **$+102.33** |
| session_reversal | 48 | 69% | +107.50 | $+537.50 | **$+501.98** |
| liquidity_sweep | 294 | 48% | -44.00 | $-220.00 | **$-437.56** |
| fibonacci | 35 | 69% | +46.25 | $+231.25 | **$+205.35** |
| vcp | 954 | 49% | +278.25 | $+1,391.25 | **$+685.29** |

## Strategy parameters (this asset)

- Consolidation `range_pts`: 8.0
- Liquidity sweep `min_pts`: 1.5
- Session reversal `rev_pts`: 5.0
- Fibonacci `touch_pts`: 1.0