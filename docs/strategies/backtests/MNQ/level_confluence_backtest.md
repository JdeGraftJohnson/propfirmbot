# MNQ level-confluence backtest

- Contract: `CON.F.US.MNQ.M26`
- Bars: 60,255
- RR: 3:1
- Buckets defined by entry-price relation to PDH/PDL/PWH/PWL + daily/weekly swing (5pt 'near' band).


## bdm_orb

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 5 | 40% | -10.65 | $-110.20 |
| near_pwl | 2 | 50% | +0.62 | $+1.02 |
| near_pdh | 18 | 44% | -18.15 | $-666.82 |
| near_pdl | 2 | 0% | -6.75 | $-28.48 |
| near_wk_swing_high | 2 | 0% | -5.62 | $-23.98 |
| above_pwh | 48 | 35% | +2.49 | $+203.48 |
| below_pwl | 6 | 0% | -28.65 | $-348.19 |
| above_pdh | 4 | 25% | -14.91 | $-122.21 |
| below_pdl | 11 | 27% | -19.40 | $-434.89 |
| mid_range | 64 | 36% | -3.12 | $-446.86 |
| no_levels | 3 | 33% | -27.75 | $-168.72 |

## consolidation

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|

## session_reversal

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 5 | 60% | +34.10 | $+337.30 |
| near_pdh | 3 | 33% | +38.33 | $+227.78 |
| near_pdl | 2 | 0% | -25.75 | $-104.48 |
| near_wk_swing_high | 2 | 0% | -19.75 | $-80.48 |
| above_pwh | 14 | 29% | -4.62 | $-139.86 |
| below_pwl | 3 | 67% | +130.75 | $+782.28 |
| above_pdh | 2 | 0% | -6.62 | $-27.98 |
| below_pdl | 4 | 50% | +18.06 | $+141.54 |
| mid_range | 16 | 44% | +13.88 | $+432.16 |
| no_levels | 1 | 0% | -27.75 | $-56.24 |

## liquidity_sweep

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 6 | 33% | -12.46 | $-153.94 |
| near_pwl | 2 | 50% | +22.12 | $+87.02 |
| near_pdh | 20 | 20% | -24.09 | $-978.30 |
| near_pdl | 2 | 50% | +11.25 | $+43.52 |
| near_swing_low | 2 | 100% | +59.25 | $+235.52 |
| above_pwh | 76 | 33% | +7.43 | $+1,072.76 |
| below_pwl | 19 | 47% | +13.16 | $+485.94 |
| above_pdh | 11 | 18% | -3.77 | $-91.14 |
| below_pdl | 28 | 29% | +2.81 | $+136.78 |
| mid_range | 117 | 27% | -8.63 | $-2,105.08 |
| no_levels | 5 | 60% | +29.35 | $+289.80 |

## fibonacci

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 1 | 0% | -16.00 | $-32.74 |
| near_wk_swing_high | 1 | 100% | +31.50 | $+62.26 |
| above_pwh | 9 | 44% | +8.22 | $+141.34 |
| mid_range | 29 | 21% | -3.66 | $-233.46 |

## vcp

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 40 | 32% | +2.87 | $+199.90 |
| near_pwl | 3 | 67% | -8.17 | $-51.22 |
| near_pdh | 87 | 33% | -2.60 | $-517.38 |
| near_pdl | 16 | 44% | +20.47 | $+643.16 |
| near_swing_high | 3 | 33% | -13.25 | $-81.72 |
| near_wk_swing_high | 12 | 25% | -10.58 | $-262.88 |
| above_pwh | 309 | 34% | +3.58 | $+1,981.34 |
| below_pwl | 28 | 36% | +5.51 | $+287.78 |
| above_pdh | 35 | 51% | +25.04 | $+1,726.60 |
| below_pdl | 53 | 32% | +4.18 | $+403.78 |
| mid_range | 341 | 37% | +3.78 | $+2,322.66 |
| no_levels | 26 | 27% | -3.74 | $-213.74 |