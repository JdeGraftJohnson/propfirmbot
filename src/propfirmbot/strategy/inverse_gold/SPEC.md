# Strategy spec — Inverse-Gold Divergence

A **separate** trading strategy from the MGC scalp family. Cross-asset:
fades a currency future's divergence from its gold-implied path.

```yaml
name:                 inverse_gold_divergence
instrument:           traded leg — 6E / 6B / 6J (one instance per currency)
                      reference leg — MGC (gold), not traded, feed only
contract_resolution:  front-month (e.g. EU6 M26 / MGC M26)
timeframe:            15m
session_window:       24h (FX + gold both trade the Globex session); no
                      killzone filter applied
warmup_bars:          window + 40  (default window 96 → 136 bars)

entry_rule: |
  Maintain an InverseTracker: regress currency log-returns on gold
  log-returns, accumulate the residual into a spread, z-score the spread
  over `window` bars.
  Enter when |divergence_z| >= entry_z (default 2.0):
    z > 0  → currency rich vs gold-implied → SELL currency
    z < 0  → currency cheap vs gold-implied → BUY currency
  COINTEGRATION GATE (on by default): the entry is taken only if an ADF
  test on the rolling spread rejects the unit root at `adf_level` (5%).
exit_rule: |
  Flatten on the first of:
    - reversion:  |divergence_z| <= exit_z (default 0.5)
    - blow-out:   |divergence_z| >= stop_z (default 4.0)
    - time stop:  held >= max_hold bars (default 96)
  Exit is an explicit opposite-side MARKET order (z-based, not a bracket).
stop_rule: |
  No tradeable z-level maps to a fixed price, so the entry carries only a
  wide CATASTROPHE stop at catastrophe_stop_frac (default 1%) from entry —
  a backstop against a feed outage, not the working exit.
position_sizing: |
  Fixed qty (default 1) for research. Production sizing must route through
  the risk module / PropFirmRules; not yet wired.

filters:
  - "cointegration gate — skip entries when the spread is not ADF-stationary"
  - "requires a synchronized same-timestamp gold bar; unpaired bars skipped"

notes: |
  STATUS: research, disabled by default (enabled=False). Construct with
  enabled=True only after validation.

  Why it is not yet enabled — backtest evidence (docs/strategies/backtests/):
    - INVERSE_GOLD.md: currency↔gold returns correlate strongly and
      positively (r ≈ +0.39..+0.58); the synthetic DXY is strongly inverse
      (r ≈ -0.58). The directional thesis holds.
    - INVERSE_GOLD_SWEEP.md: with the ADF gate ON, ~87% of divergences are
      rejected — the spread is stationary only ~13% of the time. The legs
      are correlated but NOT cointegrated, so the spread-reversion edge has
      no statistical basis on the current ~2.5-month sample. Gate-off
      sweeps show no robust, out-of-sample-positive plateau either.

  Enable criterion: the longer historic currency + Fed dataset must show
  the spread cointegrates (ADF-stationary) in at least one macro regime,
  and a threshold plateau (not an isolated peak) must survive out-of-sample.
```

## Cross-asset feed contract

`InverseGoldDivergence` needs two bar streams. The coordinator must:

1. call `on_reference_bar(gold_bar)` for each MGC bar, **before**
2. calling `on_bar("15m", currency_bar)` for the same-timestamp currency bar.

A currency bar with no matching gold bar is skipped (returns `None`); it is
not buffered. The tracker only advances on a fully formed pair.

## Validation harness

- `scripts/backtest_inverse_gold.py` — correlation validation + first-pass trade.
- `scripts/sweep_inverse_gold.py` — threshold grid sweep with the ADF gate,
  cost model, and in-sample / out-of-sample split.
- `scripts/inverse_gold_lib.py` — alignment fix, cost model, replay engine.
- `docs/strategies/backtests/INVERSE_GOLD_METHODOLOGY.md` — audit notes.
