# Cross-asset backtest under LIVE RULES

- Daily loss limit: $750
- Per-trade caps: $150 (normal) / $200 (≥2-family confluence, qty×2)
- Max trades per Globex day: 3 (auto-reset at day rollover)
- Filters active: ContextFilter + LevelConfluenceFilter + ConfluenceGate
- Trading bindings: MGC only. Context-only bindings: MES, MNQ, MCL, SIL.

## Headline

| Metric | Value |
|--------|-------|
| Total fires | 2 |
| Total vetoes | 0 |
| Win rate | 50% |
| Gross $ | $+1,221.50 |
| Net $ (after commission) | **$+1,220.02** |
| Trading days | 45 |
| Avg net / day | $+27.11 |
| 3-trade-cap days | 0 of 45 |

## Fire log

| Day | Time ET | Side | Qty | Entry | Stop | TP | Outcome | $ | Note |
|-----|---------|------|-----|-------|------|----|---------|----|------|
| 2026-03-23 | 04:30 | BUY | 1 | 4272.60 | 4128.50 | 4704.90 | eod | $+1,462.00 | confluence(mgc) rate=1.32 kz=kz_london |
| 2026-03-23 | 09:51 | BUY | 1 | 4485.70 | 4461.65 | 4557.85 | sl | $-240.50 | confluence(bdm) rate=1.50 kz=kz_new_york |