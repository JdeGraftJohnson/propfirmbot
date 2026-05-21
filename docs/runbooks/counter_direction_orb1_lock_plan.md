# PLAN — counter-direction entries with ORB1-locked fallback

**Status:** ✅ SHIPPED 2026-05-19. This doc is the design record.
Do NOT apply while the bot is live — strategy-core change; the watchdog
auto-restarts on a disconnect storm and would load half-finished code.

## Problem this solves

Today the AM session committed SHORT off ORB1, price then rallied back up
through ORB2.high, and the bot could not take the obvious long — the layered
ladder abandons the opposite direction permanently on the first commit. The
operator wants the counter-direction breakout to be tradeable, with the
ORB1 direction as the fallback.

## Confirmed behaviour

1. The **first break of ORB1** (via the ORB1-only bridge) sets the session's
   **locked direction** — the permanent fallback.
2. The counter-direction breakout **is allowed**: if ORB1 locked short but a
   later 15m bar freshly crosses the long trigger, the long fires.
3. "Fails" = the counter-direction play's **stop is hit** (a real loss). If it
   reaches its take-profit, fine — no revert.
4. After a counter-direction failure the counter-direction is **locked out
   for the rest of the session** — only the ORB1-locked direction trades
   thereafter. One counter attempt, period.

## PM-session translation

- 18:00–18:15 **ORB1** → first break sets `locked_direction`.
- 20:00 **ORB2** → layered ladder; counter-direction rungs become eligible.
- A counter rung fires → if its stop is hit, counter-direction locked out,
  bot reverts to `locked_direction`.
- 21:00 **ORB3** is independent — commits its own direction, unaffected.

## Design (must get these right)

- **Counter-direction entry is FLAT-GATED.** The bot trades ONE active
  direction at a time; the active direction may flip from `locked_direction`
  to the counter, but only fires the counter rung when the account is flat.
  This is the critical safety point — without it the bot could hold a short
  and send a long (contradictory positions).
- **Counter-fail detection is BROKER-REALIZED-P&L based** (revised 2026-05-19):
  a price-vs-stop guess is wrong — the market entry slips off the trigger and
  the broker bracket is fill-relative. The runner does round-trip position
  accounting from UserHub fills and on net→0 calls `on_position_closed(pnl)`;
  pnl < 0 → `counter_locked_out`, revert to `locked_direction`; pnl ≥ 0 → just
  clear the counter play.
- `_DayState` gains: `locked_direction`, `counter_locked_out`,
  `counter_play` (the live counter play to watch for a stop-out).
- `_step` change: after the initial commit, allow a one-time flip to the
  counter direction on a fresh cross of the counter play-1 trigger, when flat
  and not `counter_locked_out`.

## Files to touch

- `src/propfirmbot/strategy/dxy_orb.py` — `_DayState` fields; `_step` flip +
  revert logic; counter-play stop-hit detection on each bar.
- Tests — counter fires when flat; counter stop-out → revert + lockout;
  counter that hits TP does not lock out; ORB1 direction resumes after revert.

## Validation after applying

- ORB1 locks short; price rallies; counter long fires (flat).
- Counter long's stop is hit → counter-direction locked out; a later long
  breakout does NOT fire; the ORB1 short side still can.
- Counter long that reaches its TP → no lockout.
