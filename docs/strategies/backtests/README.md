# Backtest catalog

## Headline results (so far)

| Strategy | File | Net P/L (pts) | Trades | Win % | Notes |
|----------|------|---------------|--------|-------|-------|
| **MGC Consolidation** | `mgc_consolidation_backtest.md` | n/a (signal-only) | 41 A-tier + 4 S-tier (5pt) etc. | 33–64% | Detector only — no entry policy yet |
| **BDM ORB**           | `bdm_orb_backtest.md`           | **−77.95** | 100 | 45% | Continuation loses, reversal-long is the only +EV cohort |

## How far back can we backtest?

**Prop Firm API `/api/History/retrieveBars` constraints:**
- 20 000 bars per request, 50 req / 30 s rate limit on the bars endpoint.
- No documented "earliest available" floor.

**Empirical floor for `MGCM26` (the current front-month contract):**
- Earliest bar returned: **2026-03-26 00:00 UTC**.
- That's the contract's birth — futures contracts don't trade meaningfully
  before their delivery month nears.
- ~49 calendar days × ~23 h × 60 = 48 080 1-min bars available.

**To backtest deeper than that** we have to **stitch the front-month
roll** ourselves: pull `MGCG26` (Feb), `MGCJ26` (Apr), `MGCM26` (Jun) and
splice on roll dates. That work isn't done — pulling each contract back
to its own birth could plausibly extend the series to 6–12 months.

For other front-month series (ESM26, NQM26, CLM26 etc.) the same
contract-life rule applies. Daily bars on continuous futures can go back
years; minute bars are shorter.

## Per-strategy backtest readiness

| Strategy | Has entry/exit policy? | Backtested? | Blockers |
|----------|------------------------|-------------|----------|
| `bdm_orb`                  | yes (continuation + reversal + EOD-flat) | **done** | – |
| `mgc_consolidation`        | no — detector only | **signal-only done** | needs entry policy in `mgc_consolidation.py:on_bar` |
| `mgc_session_reversal`     | no — alert-only port | not done | needs entry policy + N prior session windows of stat history |
| `mgc_fibonacci`            | stub | not done | needs full port + entry policy |
| `mgc_liquidity_sweep`      | stub | not done | needs full port + entry policy |
| `mgc_vcp`                  | stub | not done | needs volume-direction tracking + entry policy |
| `macro_consolidation`      | context-only (multi-symbol fan-in) | not done | needs CL + NQ + ES + SI bar feeds, no entry by design |

## What the consolidation backtest tells us

See `mgc_consolidation_backtest.md` for the full table. Headline:

- **5pt tracker**: only 4 S-tier breakouts in 49 days. Tiny sample but
  S-tier-up went 1/1, S-tier-down went 0/3.
- **7pt tracker**: 17 S-tier breakouts. **S-tier UP continues 64%** of the
  time at +30 min (mean +1.49 pts). S-tier DOWN reverses (33% continuation,
  but mean *positive* +5.08 pt residual — the down breakouts were small bear
  fakes).
- **10pt tracker**: 85 S-tier breakouts. Hit rates around 42–43% — coin-flip
  at this threshold. The 10pt zones are too wide to be informative.

If you wanted to wire an entry policy off this, the **7pt tracker, S-tier,
breakout-up** is the only cohort with both decent count (n=11) and a
positive edge (64% continuation at +1.5 pts mean). Everything else is
either coin-flip or net-negative.

## What the BDM ORB backtest tells us

See `bdm_orb_backtest.md`. Headline:

- Net −77.95 pts over 49 days, 45% win rate, **−$77.95 gross / ~−$152
  net of commissions** on 1-lot MGC.
- Continuation entries (the script's primary trade) are the bleed: 33% /
  41% win rate.
- Reversal LONGs are the only positive cohort (50% win, +27.0 pt total).

Reasonable next step before any live deployment: disable
`enable_continuation`, keep `enable_reversal_after_continuation_closed=True`
on long-side only, re-test. That's a 2-line code change in the strategy
constructor.

## Caveats

- **Single contract, ~50 days** — none of these results are statistically
  conclusive on their own. They're directional hints, not edges.
- **No commission/slippage modelling** in the consolidation report. BDM
  ORB report estimates round-turn at ~$0.74; that's an MGC-specific
  prop firm figure and may shift.
- **Forward-scan TP/SL** assumes 1-min bar OHLC granularity is sufficient
  to detect first-touch. For wide stops on quiet bars this is fine; for
  tight stops near tick-noise it can mis-attribute SL vs TP if both are
  inside the same bar's range. Tick-data backtesting is the next-level
  upgrade.
- **No regime filter applied.** The streaming-rate confluence gate isn't in the
  loop here; signals would be filtered by S/I/k_eff in live operation.
  Apply the gate in a Phase-2 backtest to see how much of the bleed it
  removes.
