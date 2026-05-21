# Inverse-of-Gold — Threshold Sweep

_Generated 2026-05-17 05:18 UTC · 15m bars · holdout 30% · cost 1.0tk/side + $2.5 RT · ranked by in-sample net-expectancy 95% lower bound · floor 30 trades_

Alignment: outer join + 3-bar forward-fill. Cointegration: ADF gate (5%, constant) on the rolling spread. `stop_z` is **close-only** here — provisional until intrabar execution lands. `DXY*` pnl is in index points; the $-denominated cost model does not scale to it, so read DXY* rows for trade count / win-rate only, not net pnl. Full grid: `INVERSE_GOLD_SWEEP.csv`.

## Cointegration gate — headline

With the ADF gate **on**, the average cell takes 3.5 trades vs 27.3 with it **off** — the gate rejects ~87% of divergences. The most any gated cell trades in-sample is 20, below the 30-trade floor, so **no gate-on cell is rankable**.

That is the gate doing its job: the rolling spread is ADF-stationary only a small fraction of the time, so the currencies/DXY are **correlated in returns but not cointegrated in levels**. The divergence-reversion trade therefore lacks a statistical basis — audit weakness #2, confirmed empirically. Tables below are gate-off (unconstrained) and shown only to document that even then no robust, out-of-sample-positive plateau exists.

## 6E

| win | entry_z | exit_z | stop_z | gate | N (in) | exp (in) | exp LB (in) | N (oos) | exp (oos) | total (oos) | win% oos |
|-----|---------|--------|--------|------|--------|----------|-------------|---------|-----------|-------------|----------|
| 96 | 1.5 | 1.0 | 3.0 | off | 87 | -21.11 | -75.23 | 40 | -19.53 | -781.3 | 50% |
| 96 | 1.75 | 1.0 | 3.0 | off | 77 | -18.49 | -78.25 | 36 | -27.67 | -996.3 | 44% |
| 96 | 2.25 | 1.0 | 3.0 | off | 58 | -12.74 | -83.99 | 32 | -29.06 | -930.0 | 38% |
| 96 | 2.0 | 1.0 | 3.0 | off | 68 | -20.97 | -85.41 | 33 | -32.42 | -1070.0 | 39% |
| 96 | 2.25 | 0.5 | 3.0 | off | 56 | -10.20 | -92.03 | 30 | -31.04 | -931.3 | 30% |
| 192 | 1.5 | 1.0 | 3.0 | off | 56 | -18.01 | -96.56 | 20 | +41.56 | +831.3 | 75% |
| 96 | 2.25 | 0.75 | 3.0 | off | 58 | -19.74 | -97.29 | 31 | -20.24 | -627.5 | 32% |
| 96 | 2.0 | 0.5 | 3.0 | off | 63 | -26.21 | -103.50 | 30 | -34.17 | -1025.0 | 30% |

**Plateau check (best cell):** 0/2 grid-step neighbours also have positive in-sample expectancy LB → _isolated peak — likely overfit_.

## 6B

| win | entry_z | exit_z | stop_z | gate | N (in) | exp (in) | exp LB (in) | N (oos) | exp (oos) | total (oos) | win% oos |
|-----|---------|--------|--------|------|--------|----------|-------------|---------|-----------|-------------|----------|
| 96 | 2.25 | 1.0 | 3.0 | off | 50 | -0.00 | -39.52 | 32 | -33.16 | -1061.2 | 34% |
| 96 | 1.5 | 1.0 | 3.0 | off | 91 | -13.35 | -42.52 | 50 | -12.00 | -600.0 | 56% |
| 96 | 2.0 | 1.0 | 3.0 | off | 64 | -11.97 | -48.58 | 37 | -33.24 | -1230.0 | 40% |
| 96 | 1.5 | 1.0 | 5.0 | off | 71 | -9.01 | -49.78 | 28 | +1.07 | +30.0 | 71% |
| 96 | 1.5 | 1.0 | 6.0 | off | 71 | -9.01 | -49.78 | 28 | +1.07 | +30.0 | 71% |
| 96 | 1.5 | 1.0 | 4.0 | off | 73 | -10.03 | -50.13 | 32 | -12.66 | -405.0 | 62% |
| 96 | 1.75 | 1.0 | 3.0 | off | 68 | -16.38 | -52.12 | 44 | -12.44 | -547.5 | 54% |
| 96 | 2.0 | 0.75 | 3.0 | off | 60 | -8.44 | -52.33 | 35 | -31.61 | -1106.2 | 37% |

**Plateau check (best cell):** 0/3 grid-step neighbours also have positive in-sample expectancy LB → _isolated peak — likely overfit_.

## 6J

| win | entry_z | exit_z | stop_z | gate | N (in) | exp (in) | exp LB (in) | N (oos) | exp (oos) | total (oos) | win% oos |
|-----|---------|--------|--------|------|--------|----------|-------------|---------|-----------|-------------|----------|
| 192 | 1.75 | 1.0 | 5.0 | off | 34 | +23.79 | -6.64 | 15 | +61.25 | +918.8 | 67% |
| 192 | 1.75 | 1.0 | 6.0 | off | 34 | +23.79 | -6.64 | 13 | +83.56 | +1086.3 | 77% |
| 96 | 1.5 | 1.0 | 5.0 | off | 74 | +4.00 | -16.36 | 23 | -23.97 | -551.2 | 48% |
| 96 | 1.5 | 1.0 | 6.0 | off | 74 | +4.00 | -16.36 | 20 | -34.69 | -693.7 | 50% |
| 96 | 1.5 | 1.0 | 3.0 | off | 101 | -1.57 | -18.19 | 37 | -2.67 | -98.8 | 38% |
| 96 | 1.5 | 1.0 | 4.0 | off | 80 | +1.72 | -18.28 | 24 | +16.77 | +402.5 | 50% |
| 96 | 1.75 | 1.0 | 5.0 | off | 53 | +7.76 | -19.11 | 20 | -14.06 | -281.2 | 55% |
| 96 | 1.75 | 1.0 | 6.0 | off | 53 | +7.76 | -19.11 | 17 | -24.93 | -423.7 | 59% |

**Plateau check (best cell):** 0/2 grid-step neighbours also have positive in-sample expectancy LB → _isolated peak — likely overfit_.

## DXY*

| win | entry_z | exit_z | stop_z | gate | N (in) | exp (in) | exp LB (in) | N (oos) | exp (oos) | total (oos) | win% oos |
|-----|---------|--------|--------|------|--------|----------|-------------|---------|-----------|-------------|----------|
| 96 | 1.75 | 1.0 | 3.0 | off | 82 | -4.49 | -4.52 | 44 | -4.51 | -198.4 | 0% |
| 96 | 1.5 | 1.0 | 3.0 | off | 95 | -4.50 | -4.53 | 45 | -4.51 | -202.9 | 0% |
| 96 | 2.5 | 1.0 | 3.0 | off | 45 | -4.50 | -4.53 | 31 | -4.51 | -139.8 | 0% |
| 96 | 2.75 | 1.0 | 3.0 | off | 37 | -4.49 | -4.53 | 26 | -4.51 | -117.3 | 0% |
| 96 | 2.0 | 1.0 | 3.0 | off | 65 | -4.50 | -4.54 | 39 | -4.51 | -176.1 | 0% |
| 96 | 2.25 | 1.0 | 3.0 | off | 52 | -4.50 | -4.54 | 35 | -4.51 | -157.9 | 0% |
| 96 | 2.5 | 0.5 | 3.0 | off | 43 | -4.49 | -4.54 | 30 | -4.51 | -135.2 | 0% |
| 96 | 2.5 | 0.75 | 3.0 | off | 44 | -4.50 | -4.54 | 31 | -4.50 | -139.6 | 0% |

**Plateau check (best cell):** 0/3 grid-step neighbours also have positive in-sample expectancy LB → _isolated peak — likely overfit_.

