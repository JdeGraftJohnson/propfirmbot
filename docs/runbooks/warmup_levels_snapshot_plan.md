# PLAN — persist PD/PW/PM levels, shorten warmup to 24h

**Status:** ✅ SHIPPED 2026-05-19 (bot restarted PID 42989). This doc is the design record. Do NOT apply while the bot is
live — the watchdog auto-restarts on a disconnect storm and would load
half-finished code.

## Why

1. **Correctness (the real reason).** The 12-day warmup window does not reach
   back far enough to populate a *completed previous month*, so the live bot
   currently has **no PMH/PML at all** — `_extend_pt`'s monthly candidates are
   always `None`. Weekly is borderline. Persisting the levels fixes this.
2. **Latency (marginal).** Measured 2026-05-18: 12-day pull = 388 ms REST /
   326 ms full warmup; 24-hour pull = 168 ms REST. Net saving ≈ 250 ms. Nice
   to have, not the point.

## What to store

A JSON snapshot, MGC only (the only traded contract), e.g.
`~/.local/state/propfirmbot/levels_snapshot.json`:

```json
{
  "written_at": "2026-05-18T20:45:00+00:00",
  "contract": "CON.F.US.MGC.M26",
  "previous_day":   {"label": "2026-05-18", "high": 4588.8, "low": 4482.7},
  "previous_week":  {"label": "2026-W20",   "high": 4783.5, "low": 4514.0},
  "previous_month": {"label": "2026-04",    "high": 4914.0, "low": 4522.2},
  // ^ April 2026 PMH/PML VERIFIED 2026-05-19 from a full-April pull
  //   (Globex 03-31..04-30, 1932 15m bars). April is closed → permanent.
  "rth_session":    {"label": "2026-05-18", "high": 4581.2, "low": 4541.0,
                     "complete": true}
}
```

Note PD is included — a 24h warmup window cannot fully reconstruct the
previous Globex day (it starts mid-day), so PD must be persisted too.

### RTH session range (08:00–17:00 ET)

`rth_session` = the **08:00 ET → 17:00 ET** day-session high/low (the cash /
"regular trading hours" range), distinct from the Globex day (18:00→17:00).

- Tracked by trading-day label; `complete: true` once the clock passes
  17:00 ET, otherwise it is the *running* 08:00→now range.
- Needs a new window in `LevelTracker` (or a small dedicated tracker) bounded
  by `time(8,0)`–`time(17,0)` ET — only bars whose ET time falls in that span
  accumulate into it. The existing day/week/month buckets are unbounded
  within their period; this one is intraday-bounded.
- Persisted in the snapshot so a 24h warmup keeps the *previous* completed
  RTH range available as a reference level (the last fully-formed
  08:00–17:00 span before the current one).
- Decision left open: whether to also feed `rth_session` high/low into
  `_extend_pt` as a take-profit-extension candidate alongside PD/PW/PM, or
  keep it as a display/reference level only. Default to reference-only
  unless the operator asks to wire it into TP extension.

## Write path (live bot)

In `live_dxy_orb`, after each completed 15m MGC bar is dispatched, write the
snapshot from the `dxy_orb_pm` strategy's `LevelTracker` (`pdh/pdl`,
`pwh/pwl`, `pmh/pml`). Cheap (one small JSON write per 15m). Best-effort —
wrap in try/except, never block the loop. Reuse the `audit/play_log.py`
write-pattern (lock + warn-once).

## Load path (warmup)

In `_warmup_dxy_orb`:

1. Read `levels_snapshot.json`. **Staleness guard:** if `written_at` is older
   than ~26 h, or the file is missing/unparseable, fall back to the current
   12-day pull and skip the rest of this list.
2. Otherwise seed each strategy's `LevelTracker` with the three completed
   windows (PD/PW/PM) — add a `LevelTracker.seed_completed(day=…, week=…,
   month=…)` helper that inserts `_RangeWindow(..., completed=True)` entries
   *before* the live windows so `previous_day/week/month` resolve correctly.
3. Pull only a **rolling 24 h** of bars for ORB reconstruction
   (`days=12` → a new `hours=24` path in `_pull_bars` callers).

## Files to touch

- `src/propfirmbot/indicators/levels.py` — add `seed_completed(...)`; add the
  intraday-bounded 08:00–17:00 ET RTH-session window + `rth_high`/`rth_low`
  accessors.
- `src/propfirmbot/audit/` or a new `state/levels_snapshot.py` — read/write.
- `scripts/run_live.py` — `_warmup_dxy_orb` (load + 24h pull), `live_dxy_orb`
  (write after each 15m bar).
- Tests: snapshot round-trip, staleness fallback, seeded `previous_*`
  resolving, warmup ORB reconstruction still correct on a 24h window.

## Validation after applying

- First start writes the snapshot; second start logs "levels snapshot loaded
  (PD/PW/PM)" and pulls only 24 h.
- Confirm `_extend_pt` now sees non-None `pmh/pml`.
- Confirm the AM + PM ORBs still reconstruct correctly from the 24h window.
- Keep the 12-day fallback reachable (rename/delete the snapshot, restart,
  verify it still comes up).
