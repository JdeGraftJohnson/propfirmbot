# Cross-asset backtest under LIVE RULES

- Daily loss limit: $750
- Per-trade caps: $150 (normal) / $200 (≥2-family confluence, qty×2)
- Max trades per Globex day: 3 (auto-reset at day rollover)
- Filters active: ContextFilter + LevelConfluenceFilter + ConfluenceGate
- Trading bindings: MGC only. Context-only bindings: MES, MNQ, MCL, SIL.

## Headline

| Metric | Value |
|--------|-------|
| Total fires | 62 |
| Total vetoes | 0 |
| Win rate | 39% |
| Gross $ | $-100.00 |
| Net $ (after commission) | **$-145.88** |
| Trading days | 45 |
| Avg net / day | $-3.24 |
| 3-trade-cap days | 10 of 45 |

## Fire log

| Day | Time ET | Side | Qty | Entry | Stop | TP | Outcome | $ | Note |
|-----|---------|------|-----|-------|------|----|---------|----|------|
| 2026-03-23 | 08:19 | BUY | 1 | 4433.40 | 4428.40 | 4440.90 | sl | $-50.00 | confluence(mgc) rate=1.28 kz=kz_new_york |
| 2026-03-25 | 08:01 | BUY | 1 | 4613.70 | 4608.70 | 4621.20 | sl | $-50.00 | confluence(mgc) rate=1.11 kz=kz_new_york |
| 2026-03-25 | 08:06 | BUY | 1 | 4612.00 | 4607.00 | 4619.50 | sl | $-50.00 | confluence(mgc) rate=1.04 kz=kz_new_york |
| 2026-03-26 | 03:16 | SELL | 1 | 4474.70 | 4479.70 | 4467.20 | tp | $+75.00 | confluence(mgc) rate=1.14 kz=kz_london |
| 2026-03-26 | 05:30 | SELL | 1 | 4450.00 | 4455.00 | 4442.50 | sl | $-50.00 | confluence(mgc) rate=1.31 kz=kz_london |
| 2026-03-26 | 05:44 | SELL | 1 | 4454.10 | 4459.10 | 4446.60 | tp | $+75.00 | confluence(mgc) rate=1.02 kz=kz_london |
| 2026-03-30 | 08:11 | BUY | 1 | 4590.10 | 4585.10 | 4597.60 | tp | $+75.00 | confluence(mgc) rate=1.24 kz=kz_new_york |
| 2026-03-30 | 08:16 | BUY | 1 | 4588.00 | 4583.00 | 4595.50 | tp | $+75.00 | confluence(mgc) rate=1.14 kz=kz_new_york |
| 2026-03-30 | 08:57 | BUY | 1 | 4603.60 | 4598.60 | 4611.10 | sl | $-50.00 | confluence(mgc) rate=1.19 kz=kz_new_york |
| 2026-03-30 | 09:31 | BUY | 1 | 4598.60 | 4593.60 | 4606.10 | sl | $-50.00 | confluence(mgc) rate=1.32 kz=kz_new_york |
| 2026-03-31 | 08:00 | BUY | 1 | 4614.70 | 4609.70 | 4622.20 | tp | $+75.00 | confluence(mgc) rate=1.30 kz=kz_new_york |
| 2026-03-31 | 08:34 | BUY | 1 | 4613.20 | 4608.20 | 4620.70 | sl | $-50.00 | confluence(mgc) rate=1.26 kz=kz_new_york |
| 2026-03-31 | 09:15 | BUY | 1 | 4613.50 | 4608.50 | 4621.00 | sl | $-50.00 | confluence(mgc) rate=1.23 kz=kz_new_york |
| 2026-04-01 | 04:20 | BUY | 1 | 4754.60 | 4749.60 | 4762.10 | tp | $+75.00 | confluence(mgc) rate=1.07 kz=kz_london |
| 2026-04-02 | 08:11 | SELL | 1 | 4627.80 | 4632.80 | 4620.30 | sl | $-50.00 | confluence(mgc) rate=1.15 kz=kz_new_york |
| 2026-04-07 | 03:18 | BUY | 1 | 4679.40 | 4674.40 | 4686.90 | sl | $-50.00 | confluence(mgc) rate=1.18 kz=kz_london |
| 2026-04-07 | 09:10 | SELL | 1 | 4676.10 | 4681.10 | 4668.60 | sl | $-50.00 | confluence(mgc) rate=1.11 kz=kz_new_york |
| 2026-04-07 | 09:32 | SELL | 1 | 4675.00 | 4680.00 | 4667.50 | tp | $+75.00 | confluence(mgc) rate=1.05 kz=kz_new_york |
| 2026-04-08 | 05:34 | SELL | 1 | 4824.60 | 4829.60 | 4817.10 | tp | $+75.00 | confluence(mgc) rate=1.00 kz=kz_london |
| 2026-04-08 | 10:14 | SELL | 1 | 4806.80 | 4811.80 | 4799.30 | sl | $-50.00 | confluence(mgc) rate=1.01 kz=kz_new_york |
| 2026-04-08 | 10:19 | SELL | 1 | 4800.50 | 4805.50 | 4793.00 | sl | $-50.00 | confluence(mgc) rate=1.05 kz=kz_new_york |
| 2026-04-09 | 03:59 | BUY | 1 | 4748.40 | 4743.40 | 4755.90 | tp | $+75.00 | confluence(mgc) rate=1.21 kz=kz_london |
| 2026-04-09 | 10:58 | BUY | 1 | 4794.00 | 4789.00 | 4801.50 | sl | $-50.00 | confluence(mgc) rate=1.38 kz=kz_new_york |
| 2026-04-10 | 12:21 | SELL | 1 | 4781.30 | 4786.30 | 4773.80 | sl | $-50.00 | confluence(mgc) rate=1.02 kz=kz_london_close |
| 2026-04-13 | 03:18 | BUY | 1 | 4753.60 | 4748.60 | 4761.10 | tp | $+75.00 | confluence(mgc) rate=1.08 kz=kz_london |
| 2026-04-13 | 08:21 | SELL | 1 | 4729.80 | 4734.80 | 4722.30 | sl | $-50.00 | confluence(mgc) rate=1.18 kz=kz_new_york |
| 2026-04-14 | 10:59 | BUY | 1 | 4827.20 | 4822.20 | 4834.70 | sl | $-50.00 | confluence(mgc) rate=1.18 kz=kz_new_york |
| 2026-04-15 | 04:31 | SELL | 1 | 4830.40 | 4835.40 | 4822.90 | sl | $-50.00 | confluence(mgc) rate=1.13 kz=kz_london |
| 2026-04-15 | 10:26 | BUY | 1 | 4849.40 | 4844.40 | 4856.90 | sl | $-50.00 | confluence(mgc) rate=1.17 kz=kz_new_york |
| 2026-04-16 | 05:51 | SELL | 1 | 4831.70 | 4836.70 | 4824.20 | sl | $-50.00 | confluence(mgc) rate=1.15 kz=kz_london |
| 2026-04-17 | 03:44 | SELL | 1 | 4807.30 | 4812.30 | 4799.80 | sl | $-50.00 | confluence(mgc) rate=1.03 kz=kz_london |
| 2026-04-21 | 08:09 | BUY | 1 | 4814.90 | 4809.90 | 4822.40 | sl | $-50.00 | confluence(mgc) rate=1.17 kz=kz_new_york |
| 2026-04-22 | 08:11 | SELL | 1 | 4768.70 | 4773.70 | 4761.20 | sl | $-50.00 | confluence(mgc) rate=1.38 kz=kz_new_york |
| 2026-04-23 | 10:27 | BUY | 1 | 4750.70 | 4745.70 | 4758.20 | sl | $-50.00 | confluence(mgc) rate=1.25 kz=kz_new_york |
| 2026-04-27 | 04:54 | SELL | 1 | 4722.10 | 4727.10 | 4714.60 | tp | $+75.00 | confluence(mgc) rate=1.01 kz=kz_london |
| 2026-04-27 | 09:30 | SELL | 1 | 4712.90 | 4717.90 | 4705.40 | sl | $-50.00 | confluence(mgc) rate=1.05 kz=kz_new_york |
| 2026-04-27 | 10:26 | SELL | 1 | 4705.00 | 4710.00 | 4697.50 | sl | $-50.00 | confluence(mgc) rate=1.06 kz=kz_new_york |
| 2026-04-28 | 03:24 | SELL | 1 | 4643.60 | 4648.60 | 4636.10 | sl | $-50.00 | confluence(mgc) rate=1.12 kz=kz_london |
| 2026-04-29 | 03:08 | SELL | 1 | 4595.50 | 4600.50 | 4588.00 | tp | $+75.00 | confluence(mgc) rate=1.22 kz=kz_london |
| 2026-04-29 | 04:27 | SELL | 1 | 4579.70 | 4584.70 | 4572.20 | tp | $+75.00 | confluence(mgc) rate=1.04 kz=kz_london |
| 2026-04-30 | 03:27 | BUY | 1 | 4602.20 | 4597.20 | 4609.70 | tp | $+75.00 | confluence(mgc) rate=1.10 kz=kz_london |
| 2026-04-30 | 04:46 | BUY | 1 | 4629.00 | 4624.00 | 4636.50 | tp | $+75.00 | confluence(mgc) rate=1.12 kz=kz_london |
| 2026-04-30 | 05:50 | BUY | 1 | 4634.50 | 4629.50 | 4642.00 | tp | $+75.00 | confluence(mgc) rate=1.03 kz=kz_london |
| 2026-04-30 | 12:57 | SELL | 1 | 4619.80 | 4624.80 | 4612.30 | sl | $-50.00 | confluence(mgc) rate=1.16 kz=kz_london_close |
| 2026-05-01 | 03:05 | SELL | 1 | 4604.30 | 4609.30 | 4596.80 | sl | $-50.00 | confluence(mgc) rate=1.10 kz=kz_london |
| 2026-05-04 | 03:04 | SELL | 1 | 4599.10 | 4604.10 | 4591.60 | sl | $-50.00 | confluence(mgc) rate=1.04 kz=kz_london |
| 2026-05-04 | 03:06 | SELL | 1 | 4598.80 | 4603.80 | 4591.30 | sl | $-50.00 | confluence(mgc) rate=1.07 kz=kz_london |
| 2026-05-05 | 04:15 | BUY | 1 | 4561.20 | 4556.20 | 4568.70 | tp | $+75.00 | confluence(mgc) rate=1.02 kz=kz_london |
| 2026-05-05 | 04:50 | BUY | 1 | 4563.20 | 4558.20 | 4570.70 | sl | $-50.00 | confluence(mgc) rate=1.22 kz=kz_london |
| 2026-05-05 | 09:02 | BUY | 1 | 4581.00 | 4576.00 | 4588.50 | tp | $+75.00 | confluence(mgc) rate=1.16 kz=kz_new_york |
| 2026-05-06 | 03:28 | BUY | 1 | 4678.10 | 4673.10 | 4685.60 | tp | $+75.00 | confluence(mgc) rate=1.11 kz=kz_london |
| 2026-05-06 | 10:42 | BUY | 1 | 4723.50 | 4718.50 | 4731.00 | sl | $-50.00 | confluence(mgc) rate=1.38 kz=kz_new_york |
| 2026-05-07 | 03:43 | BUY | 1 | 4751.90 | 4746.90 | 4759.40 | sl | $-50.00 | confluence(mgc) rate=1.16 kz=kz_london |
| 2026-05-07 | 09:30 | BUY | 1 | 4756.90 | 4751.90 | 4764.40 | tp | $+75.00 | confluence(mgc) rate=1.11 kz=kz_new_york |
| 2026-05-07 | 12:37 | SELL | 1 | 4725.20 | 4730.20 | 4717.70 | tp | $+75.00 | confluence(mgc) rate=1.08 kz=kz_london_close |
| 2026-05-08 | 09:19 | BUY | 1 | 4734.50 | 4729.50 | 4742.00 | tp | $+75.00 | confluence(mgc) rate=1.00 kz=kz_new_york |
| 2026-05-11 | 08:21 | BUY | 1 | 4688.90 | 4683.90 | 4696.40 | tp | $+75.00 | confluence(mgc) rate=1.31 kz=kz_new_york |
| 2026-05-11 | 10:23 | BUY | 1 | 4741.70 | 4736.70 | 4749.20 | sl | $-50.00 | confluence(mgc) rate=1.24 kz=kz_new_york |
| 2026-05-12 | 05:52 | SELL | 1 | 4707.50 | 4712.50 | 4700.00 | sl | $-50.00 | confluence(mgc) rate=1.05 kz=kz_london |
| 2026-05-14 | 03:24 | BUY | 1 | 4706.20 | 4701.20 | 4713.70 | tp | $+75.00 | confluence(mgc) rate=1.10 kz=kz_london |
| 2026-05-14 | 08:56 | BUY | 1 | 4710.50 | 4705.50 | 4718.00 | sl | $-50.00 | confluence(mgc) rate=1.14 kz=kz_new_york |
| 2026-05-14 | 10:46 | SELL | 1 | 4691.60 | 4696.60 | 4684.10 | sl | $-50.00 | confluence(mgc) rate=1.32 kz=kz_new_york |