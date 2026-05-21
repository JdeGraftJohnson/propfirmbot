# SIL level-confluence backtest

- Contract: `CON.F.US.SIL.N26`
- Bars: 27,231
- RR: 3:1
- Buckets defined by entry-price relation to PDH/PDL/PWH/PWL + daily/weekly swing (5pt 'near' band).


## bdm_orb

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pdh | 3 | 33% | +0.05 | $+137.78 |
| above_pwh | 23 | 26% | +0.00 | $+40.48 |
| below_pwl | 10 | 20% | -0.12 | $-1,194.90 |
| above_pdh | 6 | 33% | -0.03 | $-214.44 |
| below_pdl | 4 | 50% | +0.15 | $+599.54 |
| mid_range | 41 | 41% | -0.00 | $-190.34 |
| no_levels | 4 | 25% | +0.25 | $+979.54 |

## consolidation

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| above_pwh | 3 | 33% | +0.53 | $+1,597.78 |
| below_pwl | 1 | 100% | +0.11 | $+114.26 |
| above_pdh | 1 | 100% | +0.31 | $+309.26 |
| below_pdl | 1 | 100% | +0.68 | $+679.26 |

## session_reversal

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pdh | 1 | 0% | -0.03 | $-35.74 |
| near_wk_swing_low | 2 | 50% | +0.24 | $+473.52 |
| above_pwh | 10 | 60% | +0.04 | $+392.60 |
| below_pwl | 1 | 0% | -0.09 | $-95.74 |
| above_pdh | 3 | 33% | -0.15 | $-452.22 |
| below_pdl | 3 | 67% | +0.66 | $+1,967.78 |
| mid_range | 13 | 31% | +0.02 | $+290.38 |
| no_levels | 1 | 100% | +0.57 | $+569.26 |

## liquidity_sweep

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 3 | 33% | -0.12 | $-377.22 |
| near_pwl | 1 | 0% | -0.07 | $-65.74 |
| near_pdh | 2 | 0% | -0.07 | $-136.48 |
| near_pdl | 3 | 33% | -0.02 | $-57.22 |
| near_swing_low | 2 | 50% | +0.03 | $+63.52 |
| near_wk_swing_low | 2 | 0% | -0.05 | $-111.48 |
| above_pwh | 102 | 27% | -0.01 | $-1,000.48 |
| below_pwl | 43 | 28% | +0.01 | $+218.18 |
| above_pdh | 19 | 21% | -0.04 | $-829.06 |
| below_pdl | 21 | 33% | -0.02 | $-485.54 |
| mid_range | 71 | 32% | -0.01 | $-922.54 |
| no_levels | 2 | 50% | +0.37 | $+733.52 |

## fibonacci

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| above_pwh | 3 | 0% | -0.13 | $-397.22 |
| mid_range | 6 | 17% | +0.02 | $+100.56 |

## vcp

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pdh | 2 | 0% | -0.14 | $-276.48 |
| above_pwh | 8 | 50% | +0.02 | $+159.08 |
| below_pwl | 16 | 19% | -0.05 | $-831.84 |
| above_pdh | 4 | 50% | +0.06 | $+252.04 |
| below_pdl | 1 | 0% | +0.00 | $-0.74 |
| mid_range | 22 | 32% | +0.02 | $+473.72 |