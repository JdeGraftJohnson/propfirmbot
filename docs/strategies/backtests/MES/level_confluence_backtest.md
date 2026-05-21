# MES level-confluence backtest

- Contract: `CON.F.US.MES.M26`
- Bars: 60,255
- RR: 3:1
- Buckets defined by entry-price relation to PDH/PDL/PWH/PWL + daily/weekly swing (5pt 'near' band).


## bdm_orb

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 5 | 60% | -2.00 | $-53.70 |
| near_pwl | 2 | 100% | +6.75 | $+66.02 |
| near_pdh | 21 | 19% | -2.28 | $-254.91 |
| near_pdl | 4 | 50% | +10.69 | $+210.79 |
| near_wk_swing_high | 5 | 0% | -6.08 | $-155.57 |
| above_pwh | 29 | 31% | +2.66 | $+364.17 |
| below_pwl | 4 | 25% | -7.12 | $-145.46 |
| above_pdh | 4 | 50% | +2.44 | $+45.79 |
| below_pdl | 9 | 56% | +5.58 | $+244.59 |
| mid_range | 78 | 29% | -1.94 | $-812.72 |
| no_levels | 4 | 0% | -7.62 | $-155.46 |

## consolidation

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 8 | 62% | +2.20 | $+82.20 |
| near_pdh | 37 | 24% | -0.44 | $-108.63 |
| near_wk_swing_high | 2 | 0% | -2.19 | $-23.36 |
| above_pwh | 37 | 30% | +0.02 | $-23.00 |
| below_pdl | 5 | 40% | +1.38 | $+30.68 |
| mid_range | 52 | 25% | -0.46 | $-157.23 |

## session_reversal

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pdh | 7 | 57% | +6.36 | $+217.32 |
| near_pdl | 2 | 50% | +0.88 | $+7.27 |
| above_pwh | 8 | 50% | -0.38 | $-20.92 |
| below_pwl | 2 | 50% | +40.50 | $+403.52 |
| above_pdh | 2 | 50% | -2.00 | $-21.48 |
| below_pdl | 4 | 0% | -6.12 | $-125.46 |
| mid_range | 22 | 45% | +1.61 | $+161.22 |
| no_levels | 1 | 0% | -6.75 | $-34.49 |

## liquidity_sweep

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 8 | 25% | -1.91 | $-82.17 |
| near_pwl | 2 | 50% | +0.00 | $-1.48 |
| near_pdh | 24 | 17% | -3.42 | $-427.76 |
| near_pdl | 10 | 30% | +0.23 | $+3.85 |
| near_swing_low | 1 | 0% | -4.00 | $-20.74 |
| near_wk_swing_high | 4 | 50% | -0.19 | $-6.71 |
| above_pwh | 49 | 27% | +0.44 | $+71.24 |
| below_pwl | 11 | 64% | +6.27 | $+336.86 |
| above_pdh | 14 | 21% | -0.96 | $-77.86 |
| below_pdl | 32 | 38% | +1.48 | $+212.57 |
| mid_range | 135 | 27% | -0.65 | $-538.65 |
| no_levels | 4 | 50% | +8.31 | $+163.29 |

## fibonacci

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 3 | 67% | +6.75 | $+99.03 |
| near_pdh | 2 | 100% | +8.62 | $+84.77 |
| near_wk_swing_high | 2 | 0% | -4.50 | $-46.48 |
| above_pwh | 4 | 0% | -3.12 | $-65.46 |
| mid_range | 24 | 33% | +1.07 | $+110.99 |

## vcp

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 37 | 38% | +2.99 | $+525.12 |
| near_pwl | 4 | 75% | -1.69 | $-36.71 |
| near_pdh | 93 | 29% | -0.02 | $-77.57 |
| near_pdl | 19 | 21% | -1.95 | $-199.06 |
| near_swing_high | 4 | 75% | +15.56 | $+308.29 |
| near_wk_swing_high | 7 | 0% | -4.71 | $-170.18 |
| above_pwh | 215 | 35% | +0.55 | $+429.65 |
| below_pwl | 13 | 31% | +2.54 | $+155.38 |
| above_pdh | 32 | 34% | +1.01 | $+137.57 |
| below_pdl | 67 | 33% | -0.39 | $-180.83 |
| mid_range | 442 | 35% | +1.29 | $+2,530.42 |
| no_levels | 23 | 22% | -4.59 | $-544.52 |