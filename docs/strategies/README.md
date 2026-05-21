# Strategy catalog

Source-of-truth Pine Script files live in `Strategy Scripts (Pine Editor)/` at
the repo root. Each `.pine` is a TradingView **indicator** — they emit
`alertcondition()` events, not orders. The Python ports under
`src/propfirmbot/strategy/` add an entry/exit policy on top of the alert so the
bot can place trades.

| # | Pine script | Asset | Port status | Python module |
|---|-------------|-------|-------------|---------------|
| 1 | `MGC_Consolidation_Detector.pine`         | MGC | **Ported (Phase 1)** | `mgc_consolidation.py` |
| 2 | `MGC_Session_Reversal_Probability.pine`   | MGC | **Ported (Phase 1)** | `mgc_session_reversal.py` |
| 3 | `MGC_Fibonacci_Probability.pine`          | MGC | Stub — pending entry-policy spec | `mgc_fibonacci.py` |
| 4 | `MGC_Liquidity_Sweep_Probability.pine`    | MGC | Stub — pending entry-policy spec | `mgc_liquidity_sweep.py` |
| 5 | `MGC_Volume_Consolidation_Probability.pine` | MGC | Stub — needs volume feed wiring  | `mgc_vcp.py` |
| 6 | `CL_NQ_ES_Consolidation.pine`             | CL/NQ/ES/SI macro context | Stub — multi-symbol fan-in | `macro_consolidation.py` |

## Shared building blocks

Several scripts re-use the same primitives. They live in
`src/propfirmbot/indicators/`:

- `stats.py` — t-statistic, binomial z-score, Wilson 95% CI, confidence label
  (`HIGH ★ / MED ◆ / TREND / LOW / INSUFF`). Ported once from the Fibonacci
  script and re-used by Session Reversal, Liquidity Sweep, and VCP.
- `session.py` — America/New_York timezone helpers, MGC Globex session
  (18:00–17:00 ET), named windows (NYT / Tokyo / London consolidation +
  reversal sub-windows).
- `zones.py` — `ConsolidationTracker` shared by Consolidation Detector,
  CL/NQ/ES macro panel, and VCP. Detects price holding inside a `range_pts`
  band and promotes through B/A/S tiers based on bars or minutes elapsed.

## Indicator → bot translation

Each Pine script emits one or more `alertcondition()` calls. The Python
`Strategy` wrapper for each indicator picks one or more of those alerts as the
entry trigger and adds:

- **Direction** (BUY/SELL) — derived from the alert's bull/bear context.
- **Order type** — defaults to MARKET on alert close; can be configured to a
  STOP-LIMIT a few ticks beyond the trigger bar's close.
- **Stop loss** — ATR-multiple by default ([[feedback_atr_thresholds]]).
  Risk module rejects the order if the stop's worst-case loss would breach
  prop-firm DLL/MLL.
- **Exit** — currently single-target; bracket-order support is Phase-2.
- **Cooldown** — prevents re-entry on the same alert within `cooldown_bars`.

If you want different entry/exit behaviour per strategy, edit
`docs/strategies/<strategy>.md` (created when the port lands) — that's the
single source of truth for the trading policy on top of the indicator.

## Why ports, not running Pine via TradingView webhooks

- TradingView webhooks add a 5–30s latency tail and a single-point-of-failure
  webhook receiver. Running the indicator natively in the bot keeps execution
  on the same process that holds the risk state.
- The statistical tracking (rolling history of touches, Wilson CIs, etc.)
  lives in the indicator's local state in Pine. Porting to Python means that
  state survives bot restarts (persisted to Cosmos) instead of being
  re-bootstrapped by TradingView at each chart load.
