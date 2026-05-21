# MES — EMA-alignment backtest
- Bars: 60,255  RR: 3:1  Buckets: side × EMA stack at entry


## bdm_orb

| Side+Stack | N | WR | Mean pts | Net $ |
|------------|---|----|----------|-------|
| BUY+bull | 47 | 40% | +2.02 | $+438.97 |
| BUY+mixed | 12 | 42% | -3.16 | $-198.25 |
| BUY+bear | 26 | 35% | +0.81 | $+85.76 |
| SELL+bull | 29 | 28% | -1.22 | $-198.96 |
| SELL+mixed | 18 | 28% | +1.04 | $+80.43 |
| SELL+bear | 32 | 16% | -5.16 | $-848.68 |
| warmup | 1 | 0% | -1.00 | $-5.74 |

## consolidation

| Side+Stack | N | WR | Mean pts | Net $ |
|------------|---|----|----------|-------|
| BUY+bull | 69 | 30% | +0.26 | $+37.06 |
| BUY+mixed | 5 | 20% | -1.52 | $-41.83 |
| SELL+mixed | 3 | 33% | -1.08 | $-18.47 |
| SELL+bear | 64 | 27% | -0.40 | $-176.11 |

## session_reversal

| Side+Stack | N | WR | Mean pts | Net $ |
|------------|---|----|----------|-------|
| BUY+bull | 11 | 64% | +10.39 | $+563.11 |
| BUY+mixed | 8 | 50% | -0.72 | $-34.67 |
| BUY+bear | 7 | 57% | -0.54 | $-23.93 |
| SELL+bull | 5 | 20% | -1.85 | $-49.95 |
| SELL+mixed | 10 | 20% | -0.20 | $-17.40 |
| SELL+bear | 7 | 43% | +4.43 | $+149.82 |

## liquidity_sweep

| Side+Stack | N | WR | Mean pts | Net $ |
|------------|---|----|----------|-------|
| BUY+bull | 11 | 36% | +5.07 | $+270.61 |
| BUY+mixed | 41 | 24% | -0.71 | $-175.34 |
| BUY+bear | 103 | 36% | +1.26 | $+572.53 |
| SELL+bull | 89 | 25% | -0.82 | $-429.61 |
| SELL+mixed | 36 | 25% | -2.34 | $-447.89 |
| SELL+bear | 14 | 21% | -2.11 | $-157.86 |

## fibonacci

| Side+Stack | N | WR | Mean pts | Net $ |
|------------|---|----|----------|-------|
| BUY+bull | 9 | 56% | +3.53 | $+152.09 |
| BUY+mixed | 4 | 50% | +4.62 | $+89.54 |
| BUY+bear | 4 | 25% | -0.62 | $-15.46 |
| SELL+bull | 13 | 31% | +1.21 | $+69.13 |
| SELL+mixed | 1 | 0% | -4.75 | $-24.49 |
| SELL+bear | 4 | 0% | -4.25 | $-87.96 |

## vcp

| Side+Stack | N | WR | Mean pts | Net $ |
|------------|---|----|----------|-------|
| BUY+bull | 377 | 37% | +1.64 | $+2,806.02 |
| BUY+mixed | 107 | 41% | +1.15 | $+535.82 |
| BUY+bear | 31 | 45% | +4.93 | $+740.81 |
| SELL+bull | 37 | 24% | -1.98 | $-393.63 |
| SELL+mixed | 116 | 30% | -0.10 | $-145.84 |
| SELL+bear | 287 | 28% | -0.32 | $-669.88 |
| warmup | 1 | 100% | +1.00 | $+4.26 |