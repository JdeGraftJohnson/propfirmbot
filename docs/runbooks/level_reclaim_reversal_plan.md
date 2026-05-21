# PLAN — level-reclaim reversal entry (post-target bounce)

**Status:** ✅ SHIPPED 2026-05-19 (bot restarted PID 42989). This doc is the design record. Do NOT apply while the bot is
live — the watchdog auto-restarts on a disconnect storm and would load
half-finished code.

Requested by the operator 2026-05-18. Sub-decision defaults below are
proposed — confirm or overrule before implementation.

## Concept

When an ORB play's take-profit was **extended to a PD/PW/PM level** and that
play then **exits at the level**, the bot is flat and price is sitting on a
significant previous-period high/low. Arm a **reversal entry** that catches
the bounce off that level.

Example (operator's): an ORB **short** rides price down with its take-profit
extended to the **PDL/PWL/PML**. The TP fills at that low → position closed,
account flat. The bot then watches for a **5-minute candle that closes back
above that low** → enters **long** off the reclaimed low.

Mirror: an ORB **long** whose TP was extended to a PDH/PWH/PMH, on exit →
watch for a 5m candle closing back **below** that high → enter **short**.

## Arming chain (strict order)

1. An ORB rung fires with its take-profit **snapped to a PD/PW/PM level** by
   `_extend_pt` (raw 2:1 target was not used — a real level was). The play
   records the level value + type (e.g. `PDL`, 4482.7).
2. That position's **take-profit fills** (price actually reached the level —
   a stop-out does NOT arm this; price never got to the level).
3. Account goes **flat** (confirmed via the UserHub position tracker — the
   same tracker introduced for ORB3).
4. The reversal is now **armed** at that level.

## Reversal entry

- **Flat-account gate** — fires only while no position is open. If any new
  position opens first, the reversal stands down (consistent with ORB3).
- **Trigger** — a **5-minute candle that closes through the level** in the
  reversal direction: close ABOVE a low (→ long), close BELOW a high
  (→ short).
- **One-shot** — once the reversal fires (or the trade window ends), the
  armed level is consumed.

## Confirmed sub-decisions

(updated when the operator confirms — defaults proposed)

| # | Decision | Proposed default |
|---|---|---|
| 1 | Stop | structural. From the moment the level is tagged (the ORB play's level-TP fills), accumulate the running min 5m-bar low until the reclaim fires; long stop = that running-min low − 1 tick. Mirror for a short (running max high + 1 tick). NOT `level ± 1 tick` — price has already traded past the level during the tag, so a 1-tick stop is above the recent low and dies on noise. |
| 1b | Minimum-risk floor | `reversal_min_risk_pt = 7.0`. If the structural stop yields **< 7.0 pt** of risk, **widen** the stop so risk = exactly 7.0 pt (long stop = entry − 7.0; short stop = entry + 7.0). Never tightens. Effective tradeable risk band stays **7–25 pt** at any qty (the cap scales with qty — see 1d). Structural risk > 25 pt → `_make_play` skips the reversal. |
| 1c | Position size by level tier | Reversal off a **PD** high/low → **qty = 1**. Reversal off a **PW or PM** high/low → **qty = 2** (the weekly/monthly level is higher-conviction). ORB1/2/3 rungs are unaffected — they stay qty 1. |
| 1d | Per-trade cap (doubled for this setup) | Reversal cap = **$250 × qty** → PD reversal **$250**, PW/PM reversal **$500**. This is the "double the loss limit, only for this setup" rule; it is the companion to 1c so the 7–25 pt structural band is identical at qty 1 and qty 2 — a PW/PM reversal is the same trade at double size and double dollar P&L. The DLL ($750) / MLL ($2000) are **not** changed. |
| 2 | Take-profit | **2:1** off the *effective* risk (floored if 1b applied) → TP ≥ 14 pt. `_extend_pt` may stretch it further to the *next* PD/PW/PM level. |
| 3 | DXY confluence | kept — a long reversal still needs synthetic DXY breaking down; mirror for a short |
| 4 | Staleness | armed until that session's trade-window end (17:00 ET); not re-armed next day |
| 5 | Scope | both AM and PM sessions — any ORB play whose TP was a PD/PW/PM level |
| 6 | Risk | per-trade cap per 1d ($250 PD / $500 PW-PM); native OCO bracket. **PropFirm exemption (CONFIRMED 2026-05-19): trade-count ONLY** — the reversal is not blocked by, and does not increment, the 3-trades/session throttle, so it can fire even after ORB1/2/3 spent the budget. **DLL $750, MLL $2000, and the 5-contract cap remain hard-enforced** — those mirror prop firm's own account-failure limits and are never exempt. (The reversal is flat-gated anyway, so total open size is just its own qty — the contract cap is never in play for it.) |

## Dependencies

- The **UserHub position tracker** (flat / not-flat + fill detection) — also
  required by the ORB3 plan. Build it once, both features consume it.
- `_Play` must record whether its TP was level-extended and which level
  (value + **tier**: PD / PW / PM). `_extend_pt` already computes the level —
  it must also retain the tier, since 1c/1d key qty + cap off it.
- **Ordering: ship the persist-levels plan (`warmup_levels_snapshot_plan.md`)
  with or before this.** The current 12-day warmup never populates the
  *monthly* level, so a PM-tier reversal can never arm until that lands —
  this feature runs at 2/3 capability without it.

## Cross-item integration (READ before coding)

This reversal, ORB3, and the live missed-rung retest all emit on the
**5-minute bar path**. `on_bar("5m", bar)` returns ONE intent — they must
share a single **prioritized arbiter**. **Priority (CONFIRMED 2026-05-19):
reversal > ORB3 > retest.** It returns at most one entry per bar and
re-checks the flat-gate each bar.
Implemented as independent emitters, one 5m candle can trigger two and
double-enter. Also: the live retest is NOT flat-gated while ORB3 + this
reversal are — decide whether the retest should become flat-gated for
consistency.

## Implementation wrinkle — the $500 cap must pass TWO gates

There are two independent per-trade caps, both currently $250:

1. **Strategy-side** — `DxyConfluenceORB.max_loss_per_trade`, enforced in
   `_make_play`.
2. **Router-side** — `PropFirmRules.max_loss_per_trade`, enforced by the
   router's `RiskVeto` before every order.

A $500 PW/PM reversal must clear **both**, or the router vetoes it even
though the strategy allowed it. The router enforces a *flat* cap, so the
fix is a **per-intent cap override**: `OrderIntent` carries an optional
`max_loss_override` (set to `$250 × qty` for a reversal), and the router's
`RiskVeto` honors the override when present, else falls back to the flat
`PropFirmRules` cap. The strategy-side `_make_play` likewise uses the
per-setup cap, not the global one.

**Trade-count exemption.** `OrderIntent` also carries `exempt_trade_count:
bool`. When set (reversal intents only), the router's `RiskVeto`:
  - does NOT block the order on the 3-trades/session limit, and
  - does NOT increment the session trade counter for it.
DLL, MLL, and the 5-contract cap are still checked normally — the exemption
is scoped strictly to the trade-count throttle. DLL/MLL mirror prop firm's own
account-failure limits and must never be bypassed.

Note the **DLL interaction**: a full $500 reversal loss plus any one $250
ORB loss = $750 = the daily-loss-limit. The DLL ($750) is unchanged and
will correctly halt further trading for the session — expected, not a bug.
The trade-count exemption does NOT change this — a reversal still cannot
fire if it would breach the DLL or MLL.

## Files to touch

- `src/propfirmbot/strategy/dxy_orb.py` — `_Play` gains `tp_level` /
  `tp_level_type`; `_extend_pt` records them; new armed-reversal state on
  `_DayState`; reversal detection on the 5m bar path; flat-gate + one-shot;
  qty-by-tier (1c) and per-setup cap (1d).
- `src/propfirmbot/strategy/base.py` — `OrderIntent` gains `max_loss_override`
  and `exempt_trade_count`.
- `src/propfirmbot/execution/order_router.py` + `risk/prop_firm.py` —
  `RiskVeto` honors `intent.max_loss_override` when set; when
  `intent.exempt_trade_count` is set, skips BOTH the 3-trades/session block
  and the counter increment, while still enforcing DLL / MLL / contract cap.
- runner / `streams.py` — position tracker emits fill + flat events; on a
  level-TP fill, arm the reversal on the matching strategy.
- `scripts/run_live.py` — wire it; reconstruct armed reversals in warmup if a
  level-TP play closed earlier in the session.
- Tests — arms only on a level-TP fill (not a stop-out), fires on the 5m
  reclaim, stands down when not flat, DXY veto, one-shot, mirror short;
  PW/PM reversal fires qty 2 and passes the router at $500; PD reversal
  stays qty 1 / $250.

## Validation after applying

- Short with TP at PDL fills → flat → 5m close above PDL → long fires once.
- Same setup but the play was stopped out → reversal NOT armed.
- A position open when the 5m reclaim prints → reversal does not fire.
- Long with TP at PWH → mirror short reversal works.
- PW/PM reversal places **qty 2** and clears the router at a **$500** cap;
  PD reversal places **qty 1** at **$250**.
- A reversal fires even when 3 session trades are already used (trade-count
  exempt) — but is still vetoed if it would breach DLL or MLL.
