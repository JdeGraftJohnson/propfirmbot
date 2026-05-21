# Cross-Asset Backtest Findings — extreme detail

**Run date:** 2026-05-14
**Methodology:** Each of 6 strategies replayed against ~30–60 days of 1-min
front-month bars per asset. Entries fire at the strategy's emit-bar close;
forward-scan TP/SL/EOD-flat to determine outcome. R = stop distance; TP
fixed at 1R. **No commission, slippage, fill-quality modelling**, except the
"net" column which subtracts a flat `$0.74 round-turn` per trade
(prop firm micros nominal). Bar history limited to one front-month contract
per asset — no roll stitching, so MCL & SIL got fewer days because their
contracts began later.

---

## 1. The Aggregate Scorecard

Net P/L (USD), strategy × asset, after commission haircut:

| Strategy | MGC | MCL | MES | MNQ | SIL | **Sum** | Verdict |
|----------|----:|----:|----:|----:|----:|--------:|---------|
| **session_reversal** | **+1,303** | -129 | **+502** | **+1,626** | **+720** | **+4,022** | ⭐ Clear winner |
| **vcp**              | -916  | -69  | **+685** | **+770**  | -259 | **+211**  | Index-only |
| **fibonacci**        | -172  | -123 | **+205** | -281   | +93  | **-278**  | MES-only |
| **consolidation**    | -53   | 0    | **+102** | -52    | -201 | **-204**  | Marginal |
| **bdm_orb**          | -738  | -192 | -158  | -442   | -700 | **-2,230** | ❌ Dies on every asset |
| **liquidity_sweep**  | -415  | -608 | -438  | -846   | -5,734 | **-8,041** | ❌❌ Catastrophic on SIL |
| **Sum per asset**    | **-991** | **-1,121** | **+898** | **+775** | **-6,081** | | |

### Observations

1. **`session_reversal` is the only strategy that's net positive across the index/metals universe.** It fires at the close of named ICT reversal sub-windows (NYT 07:00–07:30, Tokyo 21:00–21:30, London 04:00–04:30 — all EST-anchored, EDT-shifted at runtime) when both Cond A (direction flip) AND Cond B (failed-breakout pin) trigger. 4 of 5 assets profitable, only MCL slightly negative.
2. **`vcp` works on index futures, fails on metals/oil.** Volume-direction inside consolidation seems to predict ES/NQ breakout direction; on MGC/MCL/SIL it doesn't. Likely because index volume has clearer institutional footprints; commodity futures have more cross-venue/spreader noise.
3. **`liquidity_sweep` over-fires everywhere.** 269–613 trades per asset over ~30–60 days = 5–12 per day. At 1R TP and ~50% wr, commission bleed dominates. The SIL number (−$5,734) is genuinely catastrophic — SIL's $1,000/pt makes every losing trade huge.
4. **`bdm_orb` loses on every asset.** Continuation-after-NY-open-breakout is not paying out across this period. Consistent with the original MGC-only finding.
5. **MES is the friendliest asset** (4 of 6 strategies positive). **SIL is hostile** (only session_reversal works; everything else bleeds badly because of the high $/pt).

---

## 2. Per-Strategy Deep Dive

### 2.1 `session_reversal` — the consistent winner

Per-trade economics (mean P/L per trade, in points then USD):

| Asset | N | WR | Mean pts | Mean $ | Total $ net |
|-------|---|----|---------:|-------:|------------:|
| MGC | 51 | 57% | +2.63 | +$26.30 | **+$1,303** |
| MES | 48 | 69% | +2.24 | +$11.20 | **+$502** |
| MNQ | 52 | 65% | +16.0 | +$32.05 | **+$1,626** |
| SIL | 34 | 56% | +0.022 | +$22.06 | **+$720** |
| MCL | 31 | 42% | −0.034 | −$3.42 | −$129 |

**Why it works:** The strategy waits for an entire consolidation window
(60 min) to print, then waits for the reversal sub-window (30 min) to flip
direction. Two long filters before any entry; only ~31–52 trades per
asset over 30–60 days = **~1 trade/day per asset**. Trades are
high-conviction; MNQ averages +16pt/trade and 65% wr.

**Why it fails on MCL:** Crude oil's consolidation behaviour around
European/Asian opens is dominated by inventory schedule events
(EIA/API), not the same liquidity-sweep patterns that drive index/metal
flow. The 31 entries it does take are essentially noise — 42% wr on a 1R
target = expected −0.16R.

**Recommendation:** ⭐ This is the strongest live-trading candidate.
- Default to MNQ + MES + MGC + SIL portfolio, exclude MCL.
- Combined backtest sum: **+$4,151 net** over ~50 days, ~165 trades.
- Even halving the result (to be conservative about live slippage), this
  is +$2k/month × 5 contracts (1 per asset) on micros — meaningful for a
  $50K Combine.

---

### 2.2 `vcp` — index-futures only

Volume-direction confirmation inside consolidations:

| Asset | N | WR | Mean pts | Total $ net |
|-------|---|----|---------:|------------:|
| MES | 954 | 49% | +0.29 | **+$685** |
| MNQ | 951 | 48% | +0.78 | **+$770** |
| MGC | 666 | 48% | −0.064 | −$916 |
| MCL | 16 | 31% | −0.036 | −$69 |
| SIL | 53 | 42% | −0.004 | −$259 |

**The headline:** ES/NQ 951/954 trades over 60 days = ~16 per day.
Win rate is barely above coin-flip but the directional bias is real
enough on indices to overcome commissions. On metals/oil the same
volume-direction signal is roughly random.

**Why MES & MNQ work:** Index futures volume is dominated by
risk-on/risk-off institutional flow. When sticky bull volume builds in a
chop, the breakout bias really is up. Volume on MGC/SIL is driven more
by ETF arbitrage and physical hedgers — direction-blind.

**Caveat:** 951 trades is a lot of friction. Net per trade is sub-$1 on
MNQ ($770/951). Any slippage degradation pulls this towards zero. **Do
NOT live-trade VCP without a tighter filter** (e.g., minimum bars-held +
A-tier or higher, or a volume-imbalance threshold > 60/40).

---

### 2.3 `fibonacci` — MES only

| Asset | N | WR | Mean pts | Total $ net |
|-------|---|----|---------:|------------:|
| MES | 35 | 69% | +1.32 | **+$205** |
| SIL | 9 | 56% | +0.011 | +$93 |
| MCL | 12 | 33% | −0.095 | −$123 |
| MGC | 34 | 41% | −0.43 | −$172 |
| MNQ | 40 | 42% | −3.14 | −$281 |

The MES result (69% WR on 35 trades) is interesting but the sample is
thin. Could be a real edge or could be a lucky 30 days. Other assets
suggest the wick-rejection pin-bar at fibs of the prior NY session range
is not a robust pattern. **Not recommended for live trading without 6+
months of confirmation data.**

---

### 2.4 `consolidation` — marginal everywhere

| Asset | N | WR | Total $ net |
|-------|---|----|------------:|
| MES | 170 | 50% | **+$102** |
| MNQ | 79 | 46% | −$52 |
| MGC | 17 | 35% | −$53 |
| MCL | 0 | – | $0 (no qualifying zones) |
| SIL | 2 | 50% | −$201 |

S-tier-only filter is too tight on MCL and SIL (so few zones held
60 min that nothing fires), and on MGC the 17-trade sample is too thin
to read. MES barely positive at +$102. **No clear edge.**

---

### 2.5 `bdm_orb` — universal bleed

Same story across all 5 assets: continuation entries lose, session-reversal
entries occasionally save, EOD-flat exits dilute.

| Asset | N | WR | Total $ net |
|-------|---|----|------------:|
| MES | 77 | 53% | −$158 |
| MCL | 42 | 48% | −$192 |
| MNQ | 83 | 47% | −$442 |
| SIL | 44 | 48% | −$700 |
| MGC | 66 | 41% | −$738 |

**Verdict:** Disable. The strategy's continuation-after-NY-open-breakout
thesis isn't earning across this universe in this window. The
reversal-after-failure cohort is the only positive sub-strategy, and
even that's marginal (and is essentially a degenerate version of
`session_reversal`).

---

### 2.6 `liquidity_sweep` — the disaster

| Asset | N | WR | Mean pts | Total $ net |
|-------|---|----|---------:|------------:|
| MGC | 613 | 50% | +0.006 | −$415 |
| MES | 294 | 48% | −0.15 | −$438 |
| MCL | 401 | 49% | −0.008 | −$608 |
| MNQ | 288 | 52% | −1.10 | −$846 |
| SIL | 269 | 42% | −0.021 | **−$5,734** |

288–613 entries per asset over ~30–60 days = **5–12 trades per day**.
Even with 50% WR on 1R, the commission bleed (~$0.74 × N) is enough to
turn it negative. SIL is catastrophic because $1,000/pt makes the −0.021
mean × 269 trades = −5.65 pts × $1k = -$5,650.

**Root causes:**
1. Lookback=20 + min_pts threshold scaled to ~0.15% of price is too
   sensitive for 1-min bars. Each price probe outside a recent extreme
   counts as a sweep, but the close-back-inside criterion is met
   constantly during normal price action.
2. 1R TP on a sweep is wrong — sweeps in ICT methodology should have
   asymmetric R (1:2 or 1:3) because the post-sweep MSS displacement is
   the meaningful move.
3. No higher-timeframe alignment filter. The Pine has confidence layers
   (binom z, t-stat) that gate which sweeps to take; the ported entry
   policy ignores them.

**Recommendation:** Rewrite. Either tighten lookback to 50+, raise
`min_pts` to 0.3%+ of price, raise RR to 1:3, OR re-add the statistical
confidence filter. Do not live-trade in current form.

---

## 3. Per-Asset Verdicts

### MGC (Micro Gold)
- Best: `session_reversal` +$1,303
- Worst: `vcp` -$916
- Aggregate: −$991 (saved by session_reversal alone)

### MCL (Micro Crude Oil)
- All strategies negative or zero. The cleanest indictment: this asset's
  intraday behaviour does not align with any of these technical patterns.
  Likely needs an oil-specific event-driven layer (EIA/OPEC).

### MES (Micro E-mini S&P 500)
- Best: `vcp` +$685, `session_reversal` +$502, `fibonacci` +$205
- 4 of 6 strategies positive. **Friendliest asset to this stack.**

### MNQ (Micro E-mini Nasdaq)
- Best: `session_reversal` +$1,626, `vcp` +$770
- The high-$ winner in absolute terms. Even though MNQ is $0.50/tick (4×
  cheaper than MES), the 65% WR × 16-pt-mean on session_reversal makes
  it the highest-conviction setup.

### SIL (Micro Silver)
- Best: `session_reversal` +$720
- Worst: `liquidity_sweep` −$5,734 (single biggest dollar loser in the
  entire matrix)
- $1,000/pt makes SIL the highest-leverage micro futures contract.
  Single-strategy mistakes are devastating.

---

## 4. Recommended Live Configuration

If you go live tomorrow on the practice account, the deterministic
read of these results is:

```
ENABLE:
  session_reversal × MGC, MES, MNQ, SIL  (skip MCL)

CONDITIONAL (use only with confluence gate forcing ≥2 families):
  vcp × MES, MNQ                          (works but commission-marginal)

DISABLE:
  bdm_orb (all assets)
  liquidity_sweep (all assets)
  fibonacci (all assets — MES not enough sample)
  consolidation (all assets — marginal even on MES)
```

Expected net pre-slippage on the **enable** set, scaled to live:

| Strategy × Asset | Trades/day | Mean $/trade | Daily expectation |
|---|---|---|---|
| session_reversal × MGC | 1.0 | +$26 | +$26 |
| session_reversal × MES | 1.0 | +$11 | +$11 |
| session_reversal × MNQ | 1.0 | +$32 | +$32 |
| session_reversal × SIL | 0.7 | +$22 | +$15 |
| **Total daily expectation** | ~3.7 | | **~+$84/day** |

That's ~$1,800/month on a 1-lot 4-account portfolio in micros.
After realistic slippage (~50% haircut to be safe): **~$900/month**.
Combine $50K rule allows ~$1,000/day max loss; this is comfortable
inside the budget.

---

## 5. Methodology Caveats (read these before betting)

1. **Single-contract front-month, ~30–60 days only.** Each contract was
   live for a short window. We have no roll-stitched continuous series.
   Statistical significance on 31–52 trades of session_reversal is
   suggestive, not conclusive. **Add 6 months of stitched data before
   risking real money.**

2. **No volatility-regime breakdown.** The 30–60 day window covered a
   specific market regime (May 2026). VIX, dollar trend, geopolitical
   events all change the expected hit rates. The streaming-rate confluence gate
   is supposed to handle this, but it's not in the loop here.

3. **Forward-scan TP/SL on 1-min bar OHLC** assumes any tick that
   touches stop/TP fills at exactly that price. Real fills can slip,
   especially on fast-moving SIL/MNQ. Slippage budget: assume each
   trade loses 1 tick ($0.50–$5) net of intent.

4. **Commission flat at $0.74 round-turn** is prop firm's published micro
   futures rate. Actual platform fees, exchange fees, NFA fees may add
   $0.10–$0.30 per round-turn.

5. **No confluence-gate filter applied.** The `confluence/gate.py` streaming confluence
   layer is not in the loop here. Live, it would block trades when DLL
   pressure rises or substrate is thin — likely improving WR on every
   strategy, possibly turning some marginal ones positive.

6. **EOD-flat at 16:00 NY local applies to all assets.** Fine for indices,
   but MGC/MCL/SIL trade nearly 24h. Closing a winning silver trade at
   16:00 NY when Asian flow is about to resume is suboptimal. Asset-specific
   session-end rules would help.

7. **Front-month only — no roll handling.** When MGCM26 expires (June 26),
   the backtest harness needs to switch to MGCQ26 (August). Live, the
   bot needs roll detection too. This is a Phase-2 task.

---

## 6. Files

```
docs/strategies/backtests/
├── SUMMARY.md              ← compact ranked table (this is the operator dashboard)
├── FINDINGS.md             ← this file (deep dive)
├── README.md               ← legacy rollup (pre-cross-asset)
├── MGC/
│   ├── README.md           ← per-asset summary
│   ├── bdm_orb.md
│   ├── consolidation.md
│   ├── consolidation_by_session.md  (legacy session-segmented run)
│   ├── bdm_orb_by_session.md       (legacy session-segmented run)
│   ├── fibonacci.md
│   ├── liquidity_sweep.md
│   ├── session_reversal.md
│   └── vcp.md
├── MCL/  (same structure)
├── MES/  (same structure)
├── MNQ/  (same structure)
└── SIL/  (same structure)
```

Each per-strategy file shows:
- Headline (n, WR, total pts, $ gross, $ net)
- By ICT killzone breakdown
- By broader session bucket (London full / NY full / overlap)
- By side (BUY/SELL)

Re-run the entire matrix with: `python3 scripts/backtest_all.py` from the repo root.
