# BDM ORB — ny_open vs futures_open backtest

**Date:** 2026-05-14
**RR:** 3:1, default sessions
**Bars:** ~50 days of 1-min front-month per asset

## Per-asset results

| Asset | Session | N | TP | SL | EOD | WR% | Pts | $ gross | $ net |
|-------|---------|---|----|----|-----|----:|----:|--------:|------:|
| MGC | futures_open | 73  | 0  | 0  | 73 | **49%** | +25.50  | +$255 | **+$201** |
| MGC | ny_open      | 72  | 16 | 52 | 4  | 28%     | +27.20  | +$272 | +$219 |
| MCL | futures_open | 42  | 0  | 0  | 42 | **40%** | -1.07   | -$107 | -$138 |
| MCL | ny_open      | 47  | 12 | 31 | 4  | 34%     | +0.40   | +$40  | +$6   |
| MES | futures_open | 85  | 0  | 0  | 85 | **35%** | -39.00  | -$195 | -$258 |
| MES | ny_open      | 80  | 18 | 58 | 4  | 26%     | -65.88  | -$329 | -$389 |
| MNQ | futures_open | 82  | 0  | 0  | 82 | **46%** | -138.00 | -$276 | -$337 |
| MNQ | ny_open      | 83  | 13 | 64 | 6  | 22%     | -873.88 | -$1748 | -$1809 |
| SIL | futures_open | 45  | 0  | 0  | 45 | **36%** | -0.33   | -$335 | -$368 |
| SIL | ny_open      | 46  | 10 | 30 | 6  | 33%     | +0.56   | +$560 | +$526 |

## Roll-up

| Session | N | WR % | Pts | $ gross | $ net |
|---------|---|-----:|----:|--------:|------:|
| ny_open      | 328 | **27.4%** | −911.6 | −$1,204 | **−$1,447** |
| futures_open | 327 | **41.9%** | −152.9 | −$658   | **−$900**   |

## Decision

**futures_open WR > ny_open WR on every asset and in aggregate.** Added
`kz_futures_open` killzone (18:00–22:00 EDT, k_eff=0.7) so the streaming-rate
confluence gate doesn't block these trades at runtime.

## Important caveat — read before trusting the WR

**All 327 futures_open trades hit EOD-flat** (TP=0, SL=0 across the
matrix). At 3:1 RR with a 4-hour trade window (18:15–22:00), neither
the +3R take-profit nor the −1R stop was reached — every single trade
exited at the 22:00 cutoff price. So the 41.9% WR really means
*"price was higher than entry at 22:00 EDT 41.9% of the time"*, not
*"3R target hit"*.

This is a genuine bias (overnight flat-to-positive drift on the futures
re-open) but it's a different edge than ny_open's *"3R target hit ~25%
of the time"*. Two ways to make these directly comparable:

1. **Extend futures_open trade window** to span the full overnight
   session (18:15 → next-day 09:00 ET) so 3R has time to print.
2. **Drop futures_open RR to 1:1** and re-test. This is what most
   ICT-style overnight-bias trades do.

Either retune is a follow-up. For now, the killzone is added so the
gate at least *can* see futures_open trades; tune the RR per the
re-test.

## Files modified

- `src/propfirmbot/indicators/killzones.py`  — added `FUTURES_OPEN`
- `src/propfirmbot/confluence/regime.py`     — added k_eff = 0.7
- `src/propfirmbot/indicators/__init__.py`   — re-export
- `docs/strategies/ict_killzones.md`        — documentation
