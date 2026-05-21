# Inverse-of-Gold Backtest — Methodology & Audit Notes

Companion to `INVERSE_GOLD.md` (the generated results). This document exists
so the approach can be audited by hand. Every assumption that could move the
verdict is called out under **Assumptions** and **Known weaknesses**.

Code under audit:
- `src/propfirmbot/indicators/correlation.py` — `InverseTracker`
- `src/propfirmbot/indicators/synthetic_dxy.py` — synthetic DXY
- `scripts/backtest_inverse_gold.py` — the harness

---

## 1. Thesis under test

Operator hypothesis: **the currency futures 6E / 6B / 6J trend inversely to
gold.** A synthetic US Dollar Index (DXY) was added because the more
defensible form of the thesis is "the *dollar* is the inverse of gold."

"Inverse" is operationalised as: the Pearson correlation of log-returns vs
gold is **negative and statistically significant** (|t| ≥ 1.96, two-tailed).

---

## 2. Futures / tickers involved

All contracts are CME Globex front-month, **June 2026 (M26)**, pulled from
the Prop Firm API/Prop Firm API API. ICE `DX` is **not** tracked — prop firm does not
list ICE products — hence the synthetic substitute.

| Role | Symbol | Prop Firm API contract id | Quote convention | Notes |
|------|--------|----------------------|------------------|-------|
| Reference | MGC | `CON.F.US.MGC.M26` | USD per troy oz | Micro Gold |
| Test / DXY leg | 6E | `CON.F.US.EU6.M26` | USD per EUR | EUR weight 57.6% |
| Test / DXY leg | 6B | `CON.F.US.BP6.M26` | USD per GBP | GBP weight 11.9% |
| Test / DXY leg | 6J | `CON.F.US.JY6.M26` | USD per JPY | JPY weight 13.6% |
| DXY leg only | 6C | `CON.F.US.CA6.M26` | USD per CAD | CAD weight 9.1% |
| DXY leg only | 6S | `CON.F.US.SF6.M26` | USD per CHF | CHF weight 3.6% |
| **Not available** | — (SEK) | none on CME/prop firm | — | SEK weight 4.2% — **omitted** |

`tickSize` / `tickValue` for USD-pnl conversion are fetched live per
contract via `Contract/searchById` (not hard-coded).

---

## 3. Data

- **Source:** Prop Firm API `History/retrieveBars`, via `backtest_lib.load_bars`.
- **Granularity:** 15-minute bars (`unit=2, unit_number=15`).
- **Range:** floor `2026-03-01 00:00 UTC` → run time. ~3,900 raw bars per
  contract; **3,491 aligned return observations** after the inner-join.
- **Caching:** bars cache to `scripts/.bar_cache/`. Gold was already cached;
  the five currency contracts were pulled fresh on this run.
- **Field used:** bar **close** only. OHLC highs/lows are not used for the
  correlation study (they are used for nothing here — see weakness #4).

---

## 4. Method — correlation validation

1. Inner-join each series to gold **on exact bar timestamp** (`align()`).
   Bars present in one contract but not the other are dropped.
2. Log-returns: `r_t = ln(close_t / close_{t-1})`, skipping any pair where a
   close ≤ 0.
3. **Full-sample r:** Pearson correlation over all 3,491 paired returns.
4. **Significance:** `t = r·√((n−2)/(1−r²))`, two-tailed, threshold 1.96.
5. **Rolling r:** Pearson over a sliding 96-bar window (96 × 15m = 1 trading
   day). Reported as mean rolling r and "% of windows with r < 0".

---

## 5. Method — synthetic DXY

ICE publishes the DXY as a weighted geometric mean:

```
DXY = 50.14348112 · EURUSD^-0.576 · USDJPY^+0.136 · GBPUSD^-0.119
                   · USDCAD^+0.091 · USDSEK^+0.042 · USDCHF^+0.036
```

Every CME FX future is quoted **foreign-currency-in-USD** (the EURUSD
convention). Rewriting the `USD/XXX` legs as `1/future` flips their
exponents, so in terms of the futures **every exponent becomes −weight**:

```
DXY ≈ K · ∏  future_c ^ (−w_c)
```

i.e. a weighted geometric mean of the five currency futures with
all-negative exponents. Implementation: `synthetic_dxy()` works in log
space — `ln(level) = ln(K) − Σ w_c · ln(future_c)`.

**SEK handling:** no CME/prop firm SEK contract. The five available weights
(EUR/JPY/GBP/CAD/CHF = 95.8% of the index) are **renormalised to sum to 1**.
Effective weights used: EUR 0.601, JPY 0.142, GBP 0.124, CAD 0.095,
CHF 0.038.

---

## 6. Method — divergence-reversion trade

A secondary test of whether the relationship is *tradeable*, not just real.

- `InverseTracker` maintains a rolling OLS hedge ratio `beta`
  (`curr_return ≈ beta · gold_return`) and a **spread** = running cumulative
  sum of the regression residual `r_curr − beta·r_gold`.
- `divergence_z` = z-score of the current spread vs its 96-bar history.
- Single position at a time. **Entry:** `|z| ≥ entry_z` (default 2.0) —
  fade it: `z > 0 → SELL`, `z < 0 → BUY`.
- **Exit:** reversion `|z| ≤ 0.5`, blow-out `|z| ≥ 4.0`, or 96-bar time stop.
- PnL: `pnl_pts / tickSize · tickValue`. For `DXY*` tickSize=tickValue=1, so
  its pnl column is **index points, notional** — not directly tradeable.

---

## 7. Assumptions (audit these first)

1. **M26 is the right contract month.** Front-month at run date (2026-05-17).
   No roll-stitching — a single contract, ~2.5 months of history.
2. **Close-to-close, 15m.** Conclusions may differ at 1m or daily.
3. **Timestamp inner-join is correct alignment.** Assumes both contracts
   stamp the same bar with the identical UTC timestamp (they do on Prop Firm API).
4. **Returns are log-returns**, treated as additive. Standard.
5. **No transaction costs, slippage, or spread** in the divergence trade.
   Gross pnl only.
6. **No risk-module / prop-firm constraints** applied — this is a research
   harness, not a live-rule backtest.
7. **Synthetic DXY drops SEK** and renormalises. The constant `K` and the
   renormalisation are **irrelevant to correlation** (scale-invariant) but
   would matter if the level were traded against the real DXY.
8. **`beta` and the spread are causal** — the residual on bar *t* uses the
   hedge ratio computed from bars up to *t−1* (no look-ahead). Verify in
   `InverseTracker.on_pair`.
9. **Sample period 2026-03 → 2026-05** is one regime. Not cycle-tested.

---

## 8. Known weaknesses / things to scrutinise

1. **Short sample.** ~2.5 months, one contract, one macro regime. The
   correlation sign is robust (t > 25) but the *strength* is regime-bound.
2. **Spread is non-stationary.** The cumulative-residual spread can drift if
   `beta` is unstable; the z-score window partly absorbs this but a proper
   cointegration test (ADF on the spread) was **not** done.
3. **Overlapping rolling windows** — the "% windows inverse" stat is not
   independent samples; treat it as descriptive, not a second significance
   test.
4. **No bar-level path simulation** for the trade — entry/exit are evaluated
   at bar close only; intrabar stop/target touches are ignored.
5. **Divergence-trade thresholds are untuned** — `entry_z=2.0`, `exit_z=0.5`,
   `stop_z=4.0` are first-guess. Results (flat-to-negative pnl) should not be
   read as "no edge" until a parameter sweep is run.
6. **Survivorship / data gaps** — bars missing from one leg silently drop the
   timestamp from the join; no audit of how many were dropped.

---

## 9. How to reproduce

```bash
cd propfirmbot
PYTHONPATH=src python3 scripts/backtest_inverse_gold.py [window] [entry_z]
# defaults: window=96 bars, entry_z=2.0
# writes docs/strategies/backtests/INVERSE_GOLD.md
```

To re-pull fresh bars, delete the relevant files in `scripts/.bar_cache/`.
