# Cross-asset backtest under LIVE RULES

- Daily loss limit: $750
- Per-trade caps: $150 (normal) / $200 (≥2-family confluence, qty×2)
- Max trades per Globex day: 3 (auto-reset at day rollover)
- Filters active: ContextFilter + LevelConfluenceFilter + ConfluenceGate
- Trading bindings: MGC only. Context-only bindings: MES, MNQ, MCL, SIL.

## Headline

| Metric | Value |
|--------|-------|
| Total fires | 3 |
| Total vetoes | 0 |
| Win rate | 0% |
| Gross $ | $-102.50 |
| Net $ (after commission) | **$-104.72** |
| Trading days | 45 |
| Avg net / day | $-2.33 |
| 3-trade-cap days | 0 of 45 |

## Fire log

| Day | Time ET | Side | Qty | Entry | Stop | TP | Outcome | $ | Note |
|-----|---------|------|-----|-------|------|----|---------|----|------|
| 2026-04-23 | 05:54 | SELL | 1 | 4713.10 | 4716.25 | 4708.38 | sl | $-31.50 | confluence(mgc) rate=1.01 kz=kz_london |
| 2026-05-01 | 03:06 | SELL | 1 | 4604.10 | 4605.80 | 4601.55 | sl | $-17.00 | confluence(mgc) rate=1.25 kz=kz_london |
| 2026-05-05 | 04:53 | BUY | 1 | 4566.30 | 4560.90 | 4574.40 | sl | $-54.00 | confluence(mgc) rate=1.30 kz=kz_london |