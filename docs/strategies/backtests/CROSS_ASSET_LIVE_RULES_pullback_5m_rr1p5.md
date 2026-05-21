# Cross-asset backtest under LIVE RULES

- Daily loss limit: $750
- Per-trade caps: $150 (normal) / $200 (≥2-family confluence, qty×2)
- Max trades per Globex day: 3 (auto-reset at day rollover)
- Filters active: ContextFilter + LevelConfluenceFilter + ConfluenceGate
- Trading bindings: MGC only. Context-only bindings: MES, MNQ, MCL, SIL.

## Headline

| Metric | Value |
|--------|-------|
| Total fires | 31 |
| Total vetoes | 0 |
| Win rate | 26% |
| Gross $ | $-786.00 |
| Net $ (after commission) | **$-808.94** |
| Trading days | 45 |
| Avg net / day | $-17.98 |
| 3-trade-cap days | 1 of 45 |

## Fire log

| Day | Time ET | Side | Qty | Entry | Stop | TP | Outcome | $ | Note |
|-----|---------|------|-----|-------|------|----|---------|----|------|
| 2026-03-25 | 04:45 | BUY | 1 | 4597.00 | 4592.50 | 4603.75 | sl | $-45.00 | confluence(mgc) rate=1.15 kz=kz_london |
| 2026-03-25 | 10:55 | BUY | 1 | 4600.40 | 4594.40 | 4606.90 | sl | $-60.00 | confluence(mgc) rate=1.05 kz=kz_new_york |
| 2026-03-26 | 08:55 | SELL | 1 | 4463.60 | 4467.60 | 4457.60 | tp | $+60.00 | confluence(mgc) rate=1.06 kz=kz_new_york |
| 2026-03-30 | 10:20 | SELL | 1 | 4551.50 | 4558.70 | 4546.20 | tp | $+53.00 | confluence(mgc) rate=1.11 kz=kz_new_york |
| 2026-03-31 | 04:10 | BUY | 1 | 4596.20 | 4592.70 | 4601.45 | tp | $+52.50 | confluence(mgc) rate=1.08 kz=kz_london |
| 2026-04-02 | 05:05 | SELL | 1 | 4639.40 | 4648.90 | 4636.40 | sl | $-95.00 | confluence(mgc) rate=1.23 kz=kz_london |
| 2026-04-06 | 08:20 | SELL | 1 | 4694.70 | 4704.00 | 4691.50 | tp | $+32.00 | confluence(mgc) rate=1.13 kz=kz_new_york |
| 2026-04-06 | 10:55 | BUY | 1 | 4708.00 | 4705.80 | 4711.30 | sl | $-22.00 | confluence(mgc) rate=1.03 kz=kz_new_york |
| 2026-04-07 | 03:10 | BUY | 1 | 4680.70 | 4674.40 | 4686.90 | sl | $-63.00 | confluence(mgc) rate=1.21 kz=kz_london |
| 2026-04-07 | 03:35 | SELL | 1 | 4669.90 | 4672.80 | 4665.55 | tp | $+43.50 | confluence(mgc) rate=1.04 kz=kz_london |
| 2026-04-07 | 08:50 | SELL | 1 | 4672.70 | 4678.60 | 4666.10 | sl | $-59.00 | confluence(mgc) rate=1.17 kz=kz_new_york |
| 2026-04-08 | 04:35 | SELL | 1 | 4833.50 | 4835.10 | 4831.10 | tp | $+24.00 | confluence(mgc) rate=1.17 kz=kz_london |
| 2026-04-09 | 03:30 | SELL | 1 | 4736.70 | 4737.10 | 4736.10 | sl | $-4.00 | confluence(mgc) rate=1.25 kz=kz_london |
| 2026-04-10 | 05:35 | SELL | 1 | 4772.90 | 4775.60 | 4768.85 | sl | $-27.00 | confluence(mgc) rate=1.08 kz=kz_london |
| 2026-04-13 | 05:35 | SELL | 1 | 4736.50 | 4742.20 | 4729.45 | sl | $-57.00 | confluence(mgc) rate=1.26 kz=kz_london |
| 2026-04-15 | 08:20 | BUY | 1 | 4833.20 | 4831.40 | 4835.90 | tp | $+27.00 | confluence(mgc) rate=1.20 kz=kz_new_york |
| 2026-04-16 | 03:35 | BUY | 1 | 4849.30 | 4843.90 | 4856.40 | sl | $-54.00 | confluence(mgc) rate=1.20 kz=kz_london |
| 2026-04-16 | 08:00 | BUY | 1 | 4843.20 | 4838.80 | 4849.80 | sl | $-44.00 | confluence(mgc) rate=1.18 kz=kz_new_york |
| 2026-04-17 | 05:05 | BUY | 1 | 4818.30 | 4816.00 | 4821.75 | sl | $-23.00 | confluence(mgc) rate=1.14 kz=kz_london |
| 2026-04-20 | 03:20 | BUY | 1 | 4824.00 | 4817.50 | 4830.00 | sl | $-65.00 | confluence(mgc) rate=1.00 kz=kz_london |
| 2026-04-21 | 05:30 | SELL | 1 | 4801.90 | 4806.10 | 4795.60 | sl | $-42.00 | confluence(mgc) rate=1.28 kz=kz_london |
| 2026-04-23 | 03:30 | SELL | 1 | 4721.60 | 4728.20 | 4715.20 | sl | $-66.00 | confluence(mgc) rate=1.20 kz=kz_london |
| 2026-04-23 | 10:25 | BUY | 1 | 4749.80 | 4743.00 | 4755.50 | sl | $-68.00 | confluence(mgc) rate=1.04 kz=kz_new_york |
| 2026-04-27 | 03:25 | BUY | 1 | 4732.70 | 4727.70 | 4740.20 | sl | $-50.00 | confluence(mgc) rate=1.03 kz=kz_london |
| 2026-04-29 | 05:25 | SELL | 1 | 4582.60 | 4590.20 | 4577.70 | tp | $+49.00 | confluence(mgc) rate=1.00 kz=kz_london |
| 2026-05-04 | 09:30 | SELL | 1 | 4571.30 | 4576.60 | 4564.10 | sl | $-53.00 | confluence(mgc) rate=1.38 kz=kz_new_york |
| 2026-05-07 | 05:45 | BUY | 1 | 4747.00 | 4742.50 | 4753.75 | sl | $-45.00 | confluence(mgc) rate=1.08 kz=kz_london |
| 2026-05-08 | 05:45 | SELL | 1 | 4721.60 | 4727.90 | 4715.40 | sl | $-63.00 | confluence(mgc) rate=1.15 kz=kz_london |
| 2026-05-08 | 08:15 | SELL | 1 | 4715.20 | 4719.00 | 4709.50 | sl | $-38.00 | confluence(mgc) rate=1.01 kz=kz_new_york |
| 2026-05-11 | 03:55 | SELL | 1 | 4677.20 | 4682.50 | 4670.00 | sl | $-53.00 | confluence(mgc) rate=1.16 kz=kz_london |
| 2026-05-14 | 08:15 | BUY | 1 | 4708.40 | 4705.30 | 4713.05 | sl | $-31.00 | confluence(mgc) rate=1.14 kz=kz_new_york |