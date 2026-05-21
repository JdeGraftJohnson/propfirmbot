# MNQ — backtest summary

- Contract: `CON.F.US.MNQ.M26`
- Tick: 0.25  /  $0.50 per tick
- Bars used: 60,171 1-min  (2026-03-152026-05-14 ET)

## Per-strategy headline

| Strategy | N | Win % | Pts | $ gross | $ net (≈$0.74 RT comm) |
|----------|---|-------|-----|---------|------------------------|
| bdm_orb | 83 | 47% | -190.25 | $-380.50 | **$-441.92** |
| consolidation | 79 | 46% | +3.00 | $+6.00 | **$-52.46** |
| session_reversal | 52 | 65% | +832.25 | $+1,664.50 | **$+1,626.02** |
| liquidity_sweep | 288 | 52% | -316.50 | $-633.00 | **$-846.12** |
| fibonacci | 40 | 42% | -125.50 | $-251.00 | **$-280.60** |
| vcp | 951 | 48% | +737.00 | $+1,474.00 | **$+770.26** |

## Strategy parameters (this asset)

- Consolidation `range_pts`: 30.0
- Liquidity sweep `min_pts`: 8.0
- Session reversal `rev_pts`: 25.0
- Fibonacci `touch_pts`: 4.0