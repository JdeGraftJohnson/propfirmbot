# MGC level-confluence backtest

- Contract: `CON.F.US.MGC.M26`
- Bars: 52,412
- RR: 3:1
- Buckets defined by entry-price relation to PDH/PDL/PWH/PWL + daily/weekly swing (5pt 'near' band).


## bdm_orb

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwl | 1 | 0% | -1.40 | $-14.74 |
| near_pdh | 3 | 33% | -7.13 | $-216.22 |
| near_pdl | 4 | 50% | +0.31 | $+9.54 |
| near_swing_high | 2 | 50% | +0.75 | $+13.52 |
| above_pwh | 11 | 55% | +8.40 | $+916.36 |
| below_pwl | 12 | 33% | +1.46 | $+166.62 |
| above_pdh | 12 | 33% | -3.41 | $-418.38 |
| below_pdl | 5 | 40% | -2.23 | $-115.20 |
| mid_range | 91 | 37% | +0.67 | $+541.66 |
| no_levels | 4 | 50% | -11.51 | $-463.46 |

## consolidation

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| below_pwl | 3 | 0% | -1.13 | $-36.22 |
| above_pdh | 1 | 0% | -4.50 | $-45.74 |
| below_pdl | 1 | 0% | -3.70 | $-37.74 |
| mid_range | 12 | 33% | -0.45 | $-63.38 |

## session_reversal

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pdl | 1 | 100% | +18.90 | $+188.26 |
| above_pwh | 5 | 60% | +20.84 | $+1,038.30 |
| below_pwl | 3 | 67% | +19.67 | $+587.78 |
| above_pdh | 6 | 33% | +6.23 | $+369.56 |
| below_pdl | 3 | 33% | -4.00 | $-122.22 |
| mid_range | 36 | 42% | +0.61 | $+194.36 |
| no_levels | 2 | 100% | +79.25 | $+1,583.52 |

## liquidity_sweep

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 8 | 62% | +5.61 | $+443.08 |
| near_pwl | 3 | 0% | -2.60 | $-80.22 |
| near_pdh | 17 | 53% | +1.40 | $+225.42 |
| near_pdl | 15 | 27% | -0.32 | $-59.10 |
| near_swing_high | 4 | 25% | +3.55 | $+139.04 |
| above_pwh | 75 | 31% | +0.22 | $+108.50 |
| below_pwl | 54 | 26% | -0.31 | $-204.96 |
| above_pdh | 59 | 37% | +0.82 | $+438.34 |
| below_pdl | 45 | 33% | -0.59 | $-300.30 |
| mid_range | 383 | 33% | -0.12 | $-751.42 |
| no_levels | 29 | 28% | -1.15 | $-355.46 |

## fibonacci

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 1 | 0% | -1.50 | $-15.74 |
| below_pwl | 3 | 0% | -2.83 | $-87.22 |
| mid_range | 30 | 13% | -1.46 | $-461.20 |

## vcp

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 9 | 22% | -2.16 | $-200.66 |
| near_pwl | 4 | 25% | -1.85 | $-76.96 |
| near_pdh | 13 | 23% | -1.62 | $-220.62 |
| near_pdl | 27 | 30% | +0.24 | $+45.02 |
| above_pwh | 15 | 60% | +6.01 | $+889.90 |
| below_pwl | 85 | 42% | +2.96 | $+2,457.10 |
| above_pdh | 61 | 36% | -1.28 | $-828.14 |
| below_pdl | 26 | 31% | -2.47 | $-662.24 |
| mid_range | 437 | 35% | +0.32 | $+1,067.62 |