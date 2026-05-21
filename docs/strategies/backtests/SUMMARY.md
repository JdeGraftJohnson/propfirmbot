# Cross-asset backtest summary

All 5 wired strategies + BDM ORB run across MGC / MCL / MES / MNQ / SIL on each contract's full available 1-min bar history (~50 days for current front-month).

**Net P/L estimates assume ~$0.74 round-turn commission** (prop firm micro-futures rate). Actual fills, slippage, and platform-specific fees not modelled.

| Asset | Strategy | N | Total pts | $ gross | $ net |
|-------|----------|---|-----------|---------|-------|
| MNQ | session_reversal | 52 | +832.25 | $+1,664.50 | **$+1,626.02** |
| MGC | session_reversal | 51 | +134.10 | $+1,341.00 | **$+1,303.26** |
| MNQ | vcp | 951 | +737.00 | $+1,474.00 | **$+770.26** |
| SIL | session_reversal | 34 | +0.75 | $+745.00 | **$+719.84** |
| MES | vcp | 954 | +278.25 | $+1,391.25 | **$+685.29** |
| MES | session_reversal | 48 | +107.50 | $+537.50 | **$+501.98** |
| MES | fibonacci | 35 | +46.25 | $+231.25 | **$+205.35** |
| MES | consolidation | 170 | +45.62 | $+228.12 | **$+102.33** |
| SIL | fibonacci | 9 | +0.10 | $+100.00 | **$+93.34** |
| MCL | consolidation | 0 | +0.00 | $+0.00 | **$+0.00** |
| MNQ | consolidation | 79 | +3.00 | $+6.00 | **$-52.46** |
| MGC | consolidation | 17 | -4.05 | $-40.50 | **$-53.08** |
| MCL | vcp | 16 | -0.57 | $-57.00 | **$-68.84** |
| MCL | fibonacci | 12 | -1.14 | $-114.00 | **$-122.88** |
| MCL | session_reversal | 31 | -1.06 | $-106.00 | **$-128.94** |
| MES | bdm_orb | 77 | -20.12 | $-100.62 | **$-157.60** |
| MGC | fibonacci | 34 | -14.70 | $-147.00 | **$-172.16** |
| MCL | bdm_orb | 42 | -1.61 | $-160.50 | **$-191.58** |
| SIL | consolidation | 2 | -0.20 | $-200.00 | **$-201.48** |
| SIL | vcp | 53 | -0.22 | $-220.00 | **$-259.22** |
| MNQ | fibonacci | 40 | -125.50 | $-251.00 | **$-280.60** |
| MGC | liquidity_sweep | 613 | +3.90 | $+39.00 | **$-414.62** |
| MES | liquidity_sweep | 294 | -44.00 | $-220.00 | **$-437.56** |
| MNQ | bdm_orb | 83 | -190.25 | $-380.50 | **$-441.92** |
| MCL | liquidity_sweep | 401 | -3.11 | $-311.00 | **$-607.74** |
| SIL | bdm_orb | 44 | -0.67 | $-667.50 | **$-700.06** |
| MGC | bdm_orb | 66 | -68.95 | $-689.50 | **$-738.34** |
| MNQ | liquidity_sweep | 288 | -316.50 | $-633.00 | **$-846.12** |
| MGC | vcp | 666 | -42.30 | $-423.00 | **$-915.84** |
| SIL | liquidity_sweep | 269 | -5.53 | $-5,535.00 | **$-5,734.06** |