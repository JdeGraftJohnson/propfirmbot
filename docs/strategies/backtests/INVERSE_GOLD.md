# Inverse-of-Gold Validation — 6E / 6B / 6J / synthetic DXY vs MGC

_Generated 2026-05-17 04:26 UTC · 15m bars · rolling window 96 bars · entry z 2.0_

Thesis under test: **currency futures trend inversely to gold.** It holds only where the correlation is significantly *negative*. `DXY*` is the synthetic US Dollar Index (geometric mean of 6E/6J/6B/6C/6S, SEK omitted) — it stands in for the ICE `DX` contract that prop firm does not list.

## 1 · Correlation validation

| Series | Returns | Full r | t-stat | Inverse & sig.? | Rolling r (mean) | % windows inverse |
|--------|---------|--------|--------|-----------------|------------------|-------------------|
| 6E | 3491 | +0.575 | +41.5 | **NO — positive** | +0.537 | 0% |
| 6B | 3491 | +0.566 | +40.5 | **NO — positive** | +0.529 | 0% |
| 6J | 3491 | +0.391 | +25.1 | **NO — positive** | +0.454 | 0% |
| DXY* | 3491 | -0.582 | -42.3 | yes | -0.553 | 100% |

## 2 · Divergence-reversion trade

Fade the spread when its z-score exceeds the entry threshold; exit on reversion (|z|≤0.5), blow-out (|z|≥4.0) or 96-bar time stop. `DXY*` pnl is in **index points** (notional — trade it via the 6E/6J/6B/6C/6S basket, not directly).

| Series | Trades | Win % | Wilson 95% CI | Total | Mean/trade | revert/stop/time | binom z | confidence |
|--------|--------|-------|---------------|-------|------------|------------------|---------|------------|
| 6E | 50 | 60% | 46–72% | $-2,375 | $-47.5 | 41/4/5 | +1.41 | TREND |
| 6B | 57 | 61% | 48–73% | $-81 | $-1.4 | 48/5/4 | +1.72 | MED ◆ |
| 6J | 51 | 59% | 45–71% | $+1,119 | $+21.9 | 39/10/2 | +1.26 | LOW |
| DXY* | 47 | 51% | 37–65% | -1 | -0.0 | 38/4/5 | +0.15 | LOW |

## Verdict

- 6E: **thesis REJECTED** — correlation is *positive* (r=+0.575). These futures and gold both price against USD, so they move *together*.
- 6B: **thesis REJECTED** — correlation is *positive* (r=+0.566). These futures and gold both price against USD, so they move *together*.
- 6J: **thesis REJECTED** — correlation is *positive* (r=+0.391). These futures and gold both price against USD, so they move *together*.
- DXY*: **inverse confirmed** — r=-0.582 (t=-42.3), inverse in 100% of rolling windows.
