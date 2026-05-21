# PLAN — ORB3: independent 21:00–21:10 ET breakout (PM session)

**Status:** ✅ SHIPPED 2026-05-19 (bot restarted PID 42989). This doc is the design record. Do NOT apply while the bot is
live — the watchdog auto-restarts on a disconnect storm and would load
half-finished code.

Confirmed with the operator 2026-05-18, including all four sub-decisions.

## Concept

A **third opening range**, independent of the ORB1/ORB2 layered ladder. It is
a standalone breakout that exists to give a fresh 9 PM entry **only when the
account is flat** — it never pyramids on top of an existing position.

## Window & construction

- ORB3 = **21:00–21:10 ET**, a **10-minute** range (ORB1/ORB2 are 15-min).
- A 15m bar cannot isolate 21:00–21:10 (the 21:00 15m bar runs to 21:15).
  Build ORB3 from the **two 5m bars at 21:00 and 21:05** — the 5m feed
  already exists (added for the retest). `high = max`, `low = min`.
- Built at **21:10 ET**, once the 21:05 5m bar closes.
- PM session only. `dxy_orb_am` keeps its 2-ORB structure — no ORB3 there.

## The setup (standalone, not a ladder rung)

- Long rung:  entry = ORB3.high, stop = ORB3.low − 1 tick.
- Short rung: entry = ORB3.low,  stop = ORB3.high + 1 tick.
- 2:1 RR, native OCO bracket, $250 per-trade cap, PD/PW/PM take-profit
  extension — identical mechanics to the main ladder.
- Own direction commit, fully independent of the ORB1/ORB2 ladder. Neither
  abandons the other.

## Flat-account gate (the defining constraint)

ORB3 fires **only if the account holds no open MGC position** at the moment
its trigger crosses.

- ORB1/ORB2 ladder already in a trade → ORB3 stands down (no pyramiding).
- Main ladder produced nothing, OR its trade already closed (stop/target
  hit) and the account is flat again → ORB3 may fire.
- Requires NEW wiring: a live **position tracker** fed by UserHub
  (`GatewayUserPosition` / `GatewayUserTrade`) that exposes net MGC position;
  the runner pushes a flat / not-flat flag onto the strategy, and the ORB3
  entry path checks it before emitting.

## Confirmed sub-decisions

1. **Entry trigger = 5m bar** crossing the ORB3 level (matches the 10-min ORB
   granularity).
2. **DXY confluence applies** — long needs synthetic DXY breaking down
   through its own 21:00–21:10 range, short the mirror. Needs a `dxy_orb3`
   window collecting 5m synthetic-DXY bars 21:00–21:10.
3. **ORB3 trade window = 21:10 → 17:00 ET** (same PM-session close).
4. **One ORB3 entry per session** — once it fires, done, even if the account
   later goes flat again.

## Cross-item integration (READ before coding)

ORB3, the level-reclaim reversal (separate plan), and the already-live
missed-rung 5m retest all emit on the **5-minute bar path**.
`on_bar("5m", bar)` returns ONE intent — implement these as a single
**prioritized arbiter** that returns at most one entry per bar and re-checks
the flat-gate each bar, or a single candle can trigger two of them and
double-enter. **Priority (CONFIRMED 2026-05-19): reversal > ORB3 > retest.**
Note also: ORB1/2 rungs + ORB3 + reversal can exceed the `PropFirmRules`
3-trades/session cap — later setups may be starved.

## Restart safety

ORB3 is reconstructed during warmup like ORB1/ORB2 (replay 5m bars through
the 21:00–21:10 window). A warmup-fired ORB3 rung follows the same
missed/5m-retest pattern as the other rungs.

## Files to touch

- `src/propfirmbot/strategy/dxy_orb.py` — `orb3_start`/`orb3_end` params
  (defaults `time(21,0)`/`time(21,10)`, AM instance leaves them disabled);
  `_DayState.orb3` + `dxy_orb3`; collect ORB3 from 5m bars; build the
  standalone ORB3 setup at `orb3_end`; ORB3 direction commit + entry on 5m
  bars; `_dxy_confirms` ORB3 branch; flat-gate check; one-shot guard.
- `src/propfirmbot/streams.py` / runner — UserHub position tracker; push
  flat/not-flat to the strategy.
- `scripts/run_live.py` — wire the position tracker; ORB3 warmup replay.
- Tests — ORB3 build from 5m bars, fires when flat, stands down when a
  position is open, DXY veto, one-shot, restart reconstruction.

## Validation after applying

- ORB3 builds at 21:10 from the 21:00 + 21:05 5m bars.
- With a simulated open position, an ORB3 trigger does NOT fire.
- With a flat account, an ORB3 5m breakout (DXY-confirmed) fires once.
- A second qualifying ORB3 bar does not re-enter.
- AM session unaffected (no ORB3).
