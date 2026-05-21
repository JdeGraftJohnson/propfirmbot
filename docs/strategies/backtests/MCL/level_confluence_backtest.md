# MCL level-confluence backtest

- Contract: `CON.F.US.MCLE.M26`
- Bars: 33,054
- RR: 3:1
- Buckets defined by entry-price relation to PDH/PDL/PWH/PWL + daily/weekly swing (5pt 'near' band).


## bdm_orb

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 2 | 50% | -0.01 | $-2.48 |
| near_pdh | 2 | 50% | +0.08 | $+14.52 |
| above_pwh | 14 | 14% | -0.30 | $-428.86 |
| below_pwl | 2 | 0% | -1.05 | $-211.48 |
| above_pdh | 6 | 50% | +0.10 | $+57.56 |
| below_pdl | 6 | 50% | +0.52 | $+310.56 |
| mid_range | 53 | 40% | +0.05 | $+217.78 |
| no_levels | 4 | 50% | -0.22 | $-89.96 |

## consolidation

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pdh | 1 | 100% | +0.39 | $+38.26 |
| above_pwh | 5 | 40% | -0.52 | $-262.70 |
| below_pwl | 2 | 0% | -3.55 | $-711.48 |
| above_pdh | 2 | 50% | +0.01 | $-0.48 |
| below_pdl | 5 | 60% | +0.37 | $+181.30 |
| mid_range | 3 | 0% | -1.69 | $-509.22 |

## session_reversal

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 1 | 0% | -0.83 | $-83.74 |
| near_pwl | 1 | 100% | +0.60 | $+59.26 |
| near_pdl | 1 | 100% | +0.01 | $+0.26 |
| above_pwh | 3 | 33% | -0.05 | $-18.22 |
| below_pwl | 3 | 33% | +0.40 | $+118.78 |
| above_pdh | 4 | 0% | -0.56 | $-225.96 |
| below_pdl | 2 | 0% | -0.50 | $-101.48 |
| mid_range | 16 | 25% | -0.08 | $-136.84 |

## liquidity_sweep

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| near_pwh | 1 | 0% | -0.10 | $-10.74 |
| near_pwl | 3 | 33% | +0.08 | $+21.78 |
| near_pdh | 7 | 29% | +0.02 | $+5.82 |
| near_pdl | 4 | 25% | -0.12 | $-52.96 |
| above_pwh | 82 | 22% | -0.07 | $-607.68 |
| below_pwl | 15 | 7% | -0.20 | $-309.10 |
| above_pdh | 33 | 30% | +0.00 | $-8.42 |
| below_pdl | 35 | 34% | +0.04 | $+121.10 |
| mid_range | 206 | 35% | +0.02 | $+173.56 |
| no_levels | 15 | 27% | -0.01 | $-31.10 |

## fibonacci

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| mid_range | 12 | 25% | -0.05 | $-68.88 |

## vcp

| Bucket | N | WR | Mean pts | Net $ |
|--------|---|----|----------|-------|
| mid_range | 13 | 23% | -0.04 | $-67.62 |
| no_levels | 3 | 33% | -0.06 | $-19.22 |