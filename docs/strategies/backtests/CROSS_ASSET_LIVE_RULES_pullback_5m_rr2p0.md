# Cross-asset backtest under LIVE RULES

- Daily loss limit: $750
- Per-trade caps: $150 (normal) / $200 (≥2-family confluence, qty×2)
- Max trades per Globex day: 3 (auto-reset at day rollover)
- Filters active: ContextFilter + LevelConfluenceFilter + ConfluenceGate
- Trading bindings: MGC only. Context-only bindings: MES, MNQ, MCL, SIL.

## Headline

| Metric | Value |
|--------|-------|
| Total fires | 28 |
| Total vetoes | 0 |
| Win rate | 25% |
| Gross $ | $-613.00 |
| Net $ (after commission) | **$-633.72** |
| Trading days | 45 |
| Avg net / day | $-14.08 |
| 3-trade-cap days | 1 of 45 |

## Fire log

| Day | Time ET | Side | Qty | Entry | Stop | TP | Outcome | $ | Note |
|-----|---------|------|-----|-------|------|----|---------|----|------|
| 2026-03-25 | 04:45 | BUY | 1 | 4597.00 | 4592.50 | 4606.00 | sl | $-45.00 | confluence(mgc) rate=1.15 kz=kz_london |
| 2026-03-25 | 10:55 | BUY | 1 | 4600.40 | 4594.40 | 4609.40 | sl | $-60.00 | confluence(mgc) rate=1.05 kz=kz_new_york |
| 2026-03-26 | 08:55 | SELL | 1 | 4463.60 | 4467.60 | 4455.60 | tp | $+80.00 | confluence(mgc) rate=1.06 kz=kz_new_york |
| 2026-03-30 | 10:20 | SELL | 1 | 4551.50 | 4558.70 | 4543.70 | tp | $+78.00 | confluence(mgc) rate=1.10 kz=kz_new_york |
| 2026-03-31 | 04:10 | BUY | 1 | 4596.20 | 4592.70 | 4603.20 | tp | $+70.00 | confluence(mgc) rate=1.07 kz=kz_london |
| 2026-04-02 | 05:05 | SELL | 1 | 4639.40 | 4648.90 | 4633.90 | sl | $-95.00 | confluence(mgc) rate=1.22 kz=kz_london |
| 2026-04-06 | 08:20 | SELL | 1 | 4694.70 | 4704.00 | 4689.00 | tp | $+57.00 | confluence(mgc) rate=1.12 kz=kz_new_york |
| 2026-04-06 | 10:55 | BUY | 1 | 4708.00 | 4705.80 | 4712.40 | sl | $-22.00 | confluence(mgc) rate=1.03 kz=kz_new_york |
| 2026-04-07 | 03:10 | BUY | 1 | 4680.70 | 4674.40 | 4689.40 | sl | $-63.00 | confluence(mgc) rate=1.20 kz=kz_london |
| 2026-04-07 | 03:35 | SELL | 1 | 4669.90 | 4672.80 | 4664.10 | tp | $+58.00 | confluence(mgc) rate=1.04 kz=kz_london |
| 2026-04-07 | 08:50 | SELL | 1 | 4672.70 | 4678.60 | 4663.60 | sl | $-59.00 | confluence(mgc) rate=1.21 kz=kz_new_york |
| 2026-04-08 | 04:35 | SELL | 1 | 4833.50 | 4835.10 | 4830.30 | tp | $+32.00 | confluence(mgc) rate=1.15 kz=kz_london |
| 2026-04-09 | 03:30 | SELL | 1 | 4736.70 | 4737.10 | 4735.90 | sl | $-4.00 | confluence(mgc) rate=1.23 kz=kz_london |
| 2026-04-10 | 05:35 | SELL | 1 | 4772.90 | 4775.60 | 4767.50 | sl | $-27.00 | confluence(mgc) rate=1.07 kz=kz_london |
| 2026-04-13 | 05:35 | SELL | 1 | 4736.50 | 4742.20 | 4726.90 | sl | $-57.00 | confluence(mgc) rate=1.25 kz=kz_london |
| 2026-04-15 | 08:20 | BUY | 1 | 4833.20 | 4831.40 | 4836.80 | tp | $+36.00 | confluence(mgc) rate=1.18 kz=kz_new_york |
| 2026-04-16 | 03:35 | BUY | 1 | 4849.30 | 4843.90 | 4858.90 | sl | $-54.00 | confluence(mgc) rate=1.19 kz=kz_london |
| 2026-04-16 | 08:00 | BUY | 1 | 4843.20 | 4838.80 | 4852.00 | sl | $-44.00 | confluence(mgc) rate=1.18 kz=kz_new_york |
| 2026-04-17 | 05:05 | BUY | 1 | 4818.30 | 4816.00 | 4822.90 | sl | $-23.00 | confluence(mgc) rate=1.13 kz=kz_london |
| 2026-04-21 | 05:30 | SELL | 1 | 4801.90 | 4806.10 | 4793.50 | sl | $-42.00 | confluence(mgc) rate=1.27 kz=kz_london |
| 2026-04-23 | 03:30 | SELL | 1 | 4721.60 | 4728.20 | 4712.60 | sl | $-66.00 | confluence(mgc) rate=1.18 kz=kz_london |
| 2026-04-23 | 10:25 | BUY | 1 | 4749.80 | 4743.00 | 4758.00 | sl | $-68.00 | confluence(mgc) rate=1.03 kz=kz_new_york |
| 2026-04-27 | 03:25 | BUY | 1 | 4732.70 | 4727.70 | 4742.70 | sl | $-50.00 | confluence(mgc) rate=1.02 kz=kz_london |
| 2026-05-04 | 09:30 | SELL | 1 | 4571.30 | 4576.60 | 4561.60 | sl | $-53.00 | confluence(mgc) rate=1.37 kz=kz_new_york |
| 2026-05-07 | 05:45 | BUY | 1 | 4747.00 | 4742.50 | 4756.00 | sl | $-45.00 | confluence(mgc) rate=1.07 kz=kz_london |
| 2026-05-08 | 05:45 | SELL | 1 | 4721.60 | 4727.90 | 4712.90 | sl | $-63.00 | confluence(mgc) rate=1.13 kz=kz_london |
| 2026-05-11 | 03:55 | SELL | 1 | 4677.20 | 4682.50 | 4667.50 | sl | $-53.00 | confluence(mgc) rate=1.15 kz=kz_london |
| 2026-05-14 | 08:15 | BUY | 1 | 4708.40 | 4705.30 | 4714.60 | sl | $-31.00 | confluence(mgc) rate=1.12 kz=kz_new_york |