---
source_url: https://innercircletrader.net/tutorials/master-ict-kill-zones/
scraped_at: 2026-05-14
purpose: Trading-framework reference for the bot. All entries should be timed against an ICT killzone unless the strategy explicitly opts out.
---

# ICT Kill Zones — Trading Framework

ICT kill zones are the four high-volatility windows of the trading day. The
bot's session-aware strategies (BDM ORB, MGC Session Reversal, Liquidity
Sweep, Fibonacci Probability) all default to firing only inside a killzone
and only after the killzone's expected sweep + market-structure-shift have
played out.

All times are New York local (EST/EDT — the windows themselves do not
shift with DST; only the label changes).

## Kill-zone windows

**DST note**: ICT's source values are EST. We follow operator preference and
shift +1h during EDT (the table below is **EDT-current**; during winter
subtract 1 from each row).

| Killzone | NY Time (EDT) | NY Time (EST) | Primary Pairs / Instruments | Headline behaviour |
|----------|---------------|---------------|------------------------------|--------------------|
| **Asian**       | 20:00 – 23:00 | 19:00 – 22:00 | AUD/JPY, NZD/JPY, AUD/USD, JPY crosses | Lowest volatility; tight ranges; USD consolidates. Optimal entries are short-term retracements on JPY crosses. |
| **London**      | 03:00 – 06:00 | 02:00 – 05:00 | GBP/USD, EUR/USD, EUR/GBP | Highest single-window volatility. London usually sets the day's high (bull) or low (bear). |
| **New York**    | 08:00 – 11:00 | 07:00 – 10:00 | USD majors, NQ, ES, XAU/USD (MGC) | London/NY overlap. Price typically *retraces* into the London range, providing the day's cleanest OTE entry. The 09:50 NY-AM macro is one of the highest-probability windows of the week. |
| **London Close**| 11:00 – 13:00 | 10:00 – 12:00 | USD majors, indices | Position-squaring window. After the day's HoD/LoD prints, price retraces back into the daily range — short OTE scalps (15–20 pip equivalent). |
| **Futures Open**| 18:00 – 22:00 | 17:00 – 21:00 | Micro futures (MGC/MES/MNQ/MCL/SIL) | Globex re-open after the 17:00 maintenance break. Operator-added 2026-05-14 after BDM ORB backtest showed +14pt-higher WR vs ny-open ORB across all 5 micros. Lower k_eff (0.7) than NY because flow is thinner. |

## Nine-step execution flow

1. **Set daily bias** the night before (HTF: bullish / bearish / neutral).
2. **Mark draw on liquidity**: relative equal H/L, prior-day H/L, prior-session H/L, unfilled FVGs.
3. **Wait for the killzone to open.** Pre-positioning kills the edge.
4. **Watch for the sweep.** First killzone leg is usually a sweep of the *prior* session's liquidity (Asian H/L for London KZ; London H/L for NY KZ).
5. **Wait for MSS** (market structure shift) on the lower timeframe — confirms intent.
6. **Enter on retracement** into the FVG / order block / OTE 0.62–0.79 zone left behind by displacement.
7. **Stop loss** above the swept high (shorts) or below the swept low (longs), with a small buffer.
8. **TP at the external pool** (opposite side of prior session, REH/REL, projected next-day H/L).
9. **Manage at first liquidity**: move to break-even at first internal pool, then trail.

## Setup primitives

- **Fair Value Gap (FVG)** — three-candle imbalance left after a displacement leg. The Liquidity Sweep strategy already detects these.
- **Order Block (OB)** — last opposite-color candle before the displacement leg.
- **Optimal Trade Entry (OTE)** — Fibonacci 0.618 / 0.786 retracement of the displacement leg. The Fibonacci Probability strategy tracks hit-rate at these levels.
- **Sweep / liquidity grab** — wick beyond a known liquidity pool, close back inside. The Liquidity Sweep strategy fires on these.
- **Market Structure Shift (MSS)** — change of character on the entry timeframe (LL→HH for bull, HH→LL for bear).

## Common mistakes (gates the bot must enforce)

| Mistake | Bot enforcement |
|---------|-----------------|
| Pre-positioning before the killzone | Strategies refuse to emit `OrderIntent` if `now ∉ killzone`. |
| Trading every killzone | Confluence filter: only fire when an HTF bias and a marked liquidity pool exist for that killzone. |
| Wrong pair for wrong KZ | Strategy ↔ instrument pairing fixed in `STRATEGY_PAIRINGS` (futures-only — MGC for gold KZ flow, ES/NQ for NY KZ). |
| Ignoring the sweep | Entry trigger requires sweep **then** MSS — never on the sweep itself. |
| No MSS confirmation | Hard requirement in entry logic. |
| Forgetting DST | Session windows are stored as wall-clock NY local time via `zoneinfo("America/New_York")` — DST handled by tzdata. |

## Mapping killzones → instruments → strategies

| Killzone | Instrument | Strategy module |
|----------|-----------|-----------------|
| Asian        | MGC | `mgc_session_reversal` (Tokyo sub-window: 20:00–21:30) |
| London       | MGC | `mgc_session_reversal` (London sub-window: 03:00–04:30); `mgc_liquidity_sweep` |
| New York     | ES / NQ / MES / MNQ | `bdm_orb` (09:30–09:45 ORB, trade 09:45–16:00) |
| New York     | MGC | `mgc_fibonacci`, `mgc_session_reversal` (NYT sub-window: 06:00–07:30) |
| London Close | MGC | `mgc_vcp` for breakout-direction; OTE retracements off morning HoD/LoD |

## Code touchpoints

- Killzone windows are defined in `src/propfirmbot/indicators/killzones.py` as
  `SessionWindow` instances (same type as the MGC named windows).
- The `Strategy` base class gains a `killzone_filter` field — when set, any
  generated `OrderIntent` is dropped if `bar.timestamp` is outside the
  killzone. Strategies opt out by leaving `killzone_filter=None`.
- The `risk/prop_firm.py` veto layer is independent and runs *after* the
  killzone filter; the killzone filter is purely about edge, not risk.
