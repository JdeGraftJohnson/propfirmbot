# Cross-asset backtest under LIVE RULES

- Daily loss limit: $750
- Per-trade caps: $150 (normal) / $200 (≥2-family confluence, qty×2)
- Max trades per Globex day: 3 (auto-reset at day rollover)
- Filters active: ContextFilter + LevelConfluenceFilter + ConfluenceGate
- Trading bindings: MGC only. Context-only bindings: MES, MNQ, MCL, SIL.

## Headline

| Metric | Value |
|--------|-------|
| Total fires | 105 |
| Total vetoes | 0 |
| Win rate | 29% |
| Gross $ | $-750.00 |
| Net $ (after commission) | **$-827.70** |
| Trading days | 45 |
| Avg net / day | $-18.39 |
| 3-trade-cap days | 19 of 45 |

## Fire log

| Day | Time ET | Side | Qty | Entry | Stop | TP | Outcome | $ | Note |
|-----|---------|------|-----|-------|------|----|---------|----|------|
| 2026-03-23 | 04:29 | BUY | 1 | 4265.30 | 4260.30 | 4275.30 | sl | $-50.00 | confluence(mgc) rate=1.30 kz=kz_london |
| 2026-03-23 | 08:19 | BUY | 1 | 4433.40 | 4428.40 | 4443.40 | sl | $-50.00 | confluence(mgc) rate=1.10 kz=kz_new_york |
| 2026-03-23 | 09:26 | SELL | 1 | 4447.70 | 4452.70 | 4437.70 | sl | $-50.00 | confluence(mgc) rate=1.09 kz=kz_new_york |
| 2026-03-24 | 08:23 | SELL | 1 | 4440.00 | 4445.00 | 4430.00 | tp | $+100.00 | confluence(mgc) rate=1.13 kz=kz_new_york |
| 2026-03-25 | 04:11 | BUY | 1 | 4590.00 | 4585.00 | 4600.00 | tp | $+100.00 | confluence(mgc) rate=1.28 kz=kz_london |
| 2026-03-25 | 08:01 | BUY | 1 | 4613.70 | 4608.70 | 4623.70 | sl | $-50.00 | confluence(mgc) rate=1.11 kz=kz_new_york |
| 2026-03-25 | 08:06 | BUY | 1 | 4612.00 | 4607.00 | 4622.00 | sl | $-50.00 | confluence(mgc) rate=1.18 kz=kz_new_york |
| 2026-03-25 | 08:18 | SELL | 1 | 4596.90 | 4601.90 | 4586.90 | tp | $+100.00 | confluence(mgc) rate=1.31 kz=kz_new_york |
| 2026-03-25 | 09:24 | BUY | 1 | 4590.20 | 4585.20 | 4600.20 | tp | $+100.00 | confluence(mgc) rate=1.24 kz=kz_new_york |
| 2026-03-25 | 11:09 | SELL | 1 | 4582.10 | 4587.10 | 4572.10 | sl | $-50.00 | confluence(mgc) rate=1.14 kz=kz_london_close |
| 2026-03-25 | 11:34 | BUY | 1 | 4594.80 | 4589.80 | 4604.80 | sl | $-50.00 | confluence(mgc) rate=1.11 kz=kz_london_close |
| 2026-03-25 | 12:34 | SELL | 1 | 4584.30 | 4589.30 | 4574.30 | sl | $-50.00 | confluence(mgc) rate=1.05 kz=kz_london_close |
| 2026-03-26 | 03:16 | SELL | 1 | 4474.70 | 4479.70 | 4464.70 | sl | $-50.00 | confluence(mgc) rate=1.04 kz=kz_london |
| 2026-03-26 | 05:30 | SELL | 1 | 4450.00 | 4455.00 | 4440.00 | sl | $-50.00 | confluence(mgc) rate=1.05 kz=kz_london |
| 2026-03-26 | 08:16 | BUY | 1 | 4470.80 | 4465.80 | 4480.80 | sl | $-50.00 | confluence(mgc) rate=1.05 kz=kz_new_york |
| 2026-03-27 | 08:12 | BUY | 1 | 4451.00 | 4446.00 | 4461.00 | tp | $+100.00 | confluence(mgc) rate=1.16 kz=kz_new_york |
| 2026-03-30 | 08:11 | BUY | 1 | 4590.10 | 4585.10 | 4600.10 | tp | $+100.00 | confluence(mgc) rate=1.18 kz=kz_new_york |
| 2026-03-30 | 08:16 | BUY | 1 | 4588.00 | 4583.00 | 4598.00 | tp | $+100.00 | confluence(mgc) rate=1.10 kz=kz_new_york |
| 2026-03-30 | 08:57 | BUY | 1 | 4603.60 | 4598.60 | 4613.60 | sl | $-50.00 | confluence(mgc) rate=1.19 kz=kz_new_york |
| 2026-03-30 | 09:21 | SELL | 1 | 4593.50 | 4598.50 | 4583.50 | sl | $-50.00 | confluence(mgc) rate=1.26 kz=kz_new_york |
| 2026-03-30 | 09:31 | BUY | 1 | 4598.60 | 4593.60 | 4608.60 | sl | $-50.00 | confluence(mgc) rate=1.29 kz=kz_new_york |
| 2026-03-30 | 09:34 | SELL | 1 | 4587.40 | 4592.40 | 4577.40 | tp | $+100.00 | confluence(mgc) rate=1.39 kz=kz_new_york |
| 2026-03-31 | 08:00 | BUY | 1 | 4614.70 | 4609.70 | 4624.70 | tp | $+100.00 | confluence(mgc) rate=1.27 kz=kz_new_york |
| 2026-03-31 | 08:34 | BUY | 1 | 4613.20 | 4608.20 | 4623.20 | sl | $-50.00 | confluence(mgc) rate=1.24 kz=kz_new_york |
| 2026-03-31 | 08:47 | SELL | 1 | 4600.70 | 4605.70 | 4590.70 | sl | $-50.00 | confluence(mgc) rate=1.21 kz=kz_new_york |
| 2026-03-31 | 09:15 | BUY | 1 | 4613.50 | 4608.50 | 4623.50 | sl | $-50.00 | confluence(mgc) rate=1.19 kz=kz_new_york |
| 2026-03-31 | 09:32 | SELL | 1 | 4598.80 | 4603.80 | 4588.80 | sl | $-50.00 | confluence(mgc) rate=1.06 kz=kz_new_york |
| 2026-03-31 | 10:55 | SELL | 1 | 4627.70 | 4632.70 | 4617.70 | sl | $-50.00 | confluence(mgc) rate=1.01 kz=kz_new_york |
| 2026-04-01 | 04:16 | SELL | 1 | 4745.30 | 4750.30 | 4735.30 | sl | $-50.00 | confluence(mgc) rate=1.07 kz=kz_london |
| 2026-04-01 | 09:27 | BUY | 1 | 4769.40 | 4764.40 | 4779.40 | sl | $-50.00 | confluence(mgc) rate=1.16 kz=kz_new_york |
| 2026-04-02 | 04:47 | SELL | 1 | 4654.30 | 4659.30 | 4644.30 | tp | $+100.00 | confluence(mgc) rate=1.18 kz=kz_london |
| 2026-04-02 | 05:29 | SELL | 1 | 4646.60 | 4651.60 | 4636.60 | sl | $-50.00 | confluence(mgc) rate=1.00 kz=kz_london |
| 2026-04-02 | 08:11 | SELL | 1 | 4627.80 | 4632.80 | 4617.80 | sl | $-50.00 | confluence(mgc) rate=1.15 kz=kz_new_york |
| 2026-04-02 | 08:21 | BUY | 1 | 4649.40 | 4644.40 | 4659.40 | sl | $-50.00 | confluence(mgc) rate=1.07 kz=kz_new_york |
| 2026-04-07 | 03:18 | BUY | 1 | 4679.40 | 4674.40 | 4689.40 | sl | $-50.00 | confluence(mgc) rate=1.16 kz=kz_london |
| 2026-04-07 | 08:48 | SELL | 1 | 4673.20 | 4678.20 | 4663.20 | sl | $-50.00 | confluence(mgc) rate=1.03 kz=kz_new_york |
| 2026-04-07 | 09:32 | SELL | 1 | 4675.00 | 4680.00 | 4665.00 | tp | $+100.00 | confluence(mgc) rate=1.03 kz=kz_new_york |
| 2026-04-07 | 11:00 | SELL | 1 | 4658.20 | 4663.20 | 4648.20 | sl | $-50.00 | confluence(mgc) rate=1.04 kz=kz_london_close |
| 2026-04-08 | 10:19 | SELL | 1 | 4800.50 | 4805.50 | 4790.50 | sl | $-50.00 | confluence(mgc) rate=1.01 kz=kz_new_york |
| 2026-04-09 | 03:08 | BUY | 1 | 4749.80 | 4744.80 | 4759.80 | sl | $-50.00 | confluence(mgc) rate=1.20 kz=kz_london |
| 2026-04-09 | 03:59 | BUY | 1 | 4748.40 | 4743.40 | 4758.40 | tp | $+100.00 | confluence(mgc) rate=1.04 kz=kz_london |
| 2026-04-09 | 08:15 | SELL | 1 | 4767.80 | 4772.80 | 4757.80 | sl | $-50.00 | confluence(mgc) rate=1.12 kz=kz_new_york |
| 2026-04-09 | 08:59 | BUY | 1 | 4771.60 | 4766.60 | 4781.60 | sl | $-50.00 | confluence(mgc) rate=1.34 kz=kz_new_york |
| 2026-04-09 | 10:58 | BUY | 1 | 4794.00 | 4789.00 | 4804.00 | sl | $-50.00 | confluence(mgc) rate=1.14 kz=kz_new_york |
| 2026-04-10 | 11:31 | SELL | 1 | 4799.80 | 4804.80 | 4789.80 | tp | $+100.00 | confluence(mgc) rate=1.09 kz=kz_london_close |
| 2026-04-10 | 12:21 | SELL | 1 | 4781.30 | 4786.30 | 4771.30 | sl | $-50.00 | confluence(mgc) rate=1.04 kz=kz_london_close |
| 2026-04-10 | 12:42 | SELL | 1 | 4782.10 | 4787.10 | 4772.10 | sl | $-50.00 | confluence(mgc) rate=1.06 kz=kz_london_close |
| 2026-04-13 | 03:18 | BUY | 1 | 4753.60 | 4748.60 | 4763.60 | sl | $-50.00 | confluence(mgc) rate=1.06 kz=kz_london |
| 2026-04-13 | 08:15 | BUY | 1 | 4738.30 | 4733.30 | 4748.30 | sl | $-50.00 | confluence(mgc) rate=1.18 kz=kz_new_york |
| 2026-04-13 | 10:49 | SELL | 1 | 4738.40 | 4743.40 | 4728.40 | sl | $-50.00 | confluence(mgc) rate=1.00 kz=kz_new_york |
| 2026-04-14 | 03:53 | SELL | 1 | 4799.80 | 4804.80 | 4789.80 | sl | $-50.00 | confluence(mgc) rate=1.18 kz=kz_london |
| 2026-04-14 | 10:59 | BUY | 1 | 4827.20 | 4822.20 | 4837.20 | sl | $-50.00 | confluence(mgc) rate=1.02 kz=kz_new_york |
| 2026-04-15 | 04:31 | SELL | 1 | 4830.40 | 4835.40 | 4820.40 | sl | $-50.00 | confluence(mgc) rate=1.10 kz=kz_london |
| 2026-04-15 | 10:26 | BUY | 1 | 4849.40 | 4844.40 | 4859.40 | sl | $-50.00 | confluence(mgc) rate=1.15 kz=kz_new_york |
| 2026-04-15 | 10:34 | SELL | 1 | 4842.10 | 4847.10 | 4832.10 | tp | $+100.00 | confluence(mgc) rate=1.03 kz=kz_new_york |
| 2026-04-16 | 05:51 | SELL | 1 | 4831.70 | 4836.70 | 4821.70 | sl | $-50.00 | confluence(mgc) rate=1.12 kz=kz_london |
| 2026-04-16 | 08:48 | SELL | 1 | 4837.50 | 4842.50 | 4827.50 | sl | $-50.00 | confluence(mgc) rate=1.04 kz=kz_new_york |
| 2026-04-16 | 09:30 | SELL | 1 | 4836.70 | 4841.70 | 4826.70 | sl | $-50.00 | confluence(mgc) rate=1.04 kz=kz_new_york |
| 2026-04-17 | 03:44 | SELL | 1 | 4807.30 | 4812.30 | 4797.30 | sl | $-50.00 | confluence(mgc) rate=1.01 kz=kz_london |
| 2026-04-20 | 08:52 | SELL | 1 | 4821.90 | 4826.90 | 4811.90 | sl | $-50.00 | confluence(mgc) rate=1.12 kz=kz_new_york |
| 2026-04-21 | 08:09 | BUY | 1 | 4814.90 | 4809.90 | 4824.90 | sl | $-50.00 | confluence(mgc) rate=1.15 kz=kz_new_york |
| 2026-04-22 | 08:11 | SELL | 1 | 4768.70 | 4773.70 | 4758.70 | sl | $-50.00 | confluence(mgc) rate=1.35 kz=kz_new_york |
| 2026-04-23 | 04:33 | SELL | 1 | 4728.30 | 4733.30 | 4718.30 | tp | $+100.00 | confluence(mgc) rate=1.09 kz=kz_london |
| 2026-04-23 | 10:27 | BUY | 1 | 4750.70 | 4745.70 | 4760.70 | sl | $-50.00 | confluence(mgc) rate=1.28 kz=kz_new_york |
| 2026-04-24 | 05:27 | SELL | 1 | 4700.90 | 4705.90 | 4690.90 | tp | $+100.00 | confluence(mgc) rate=1.18 kz=kz_london |
| 2026-04-24 | 08:12 | BUY | 1 | 4723.90 | 4718.90 | 4733.90 | sl | $-50.00 | confluence(mgc) rate=1.02 kz=kz_new_york |
| 2026-04-24 | 11:08 | SELL | 1 | 4738.50 | 4743.50 | 4728.50 | sl | $-50.00 | confluence(mgc) rate=1.04 kz=kz_london_close |
| 2026-04-27 | 03:22 | BUY | 1 | 4730.40 | 4725.40 | 4740.40 | sl | $-50.00 | confluence(mgc) rate=1.06 kz=kz_london |
| 2026-04-27 | 08:11 | BUY | 1 | 4721.00 | 4716.00 | 4731.00 | sl | $-50.00 | confluence(mgc) rate=1.10 kz=kz_new_york |
| 2026-04-28 | 03:24 | SELL | 1 | 4643.60 | 4648.60 | 4633.60 | sl | $-50.00 | confluence(mgc) rate=1.10 kz=kz_london |
| 2026-04-28 | 04:57 | BUY | 1 | 4643.10 | 4638.10 | 4653.10 | sl | $-50.00 | confluence(mgc) rate=1.06 kz=kz_london |
| 2026-04-29 | 03:08 | SELL | 1 | 4595.50 | 4600.50 | 4585.50 | tp | $+100.00 | confluence(mgc) rate=1.20 kz=kz_london |
| 2026-04-29 | 04:27 | SELL | 1 | 4579.70 | 4584.70 | 4569.70 | sl | $-50.00 | confluence(mgc) rate=1.03 kz=kz_london |
| 2026-04-29 | 04:53 | BUY | 1 | 4587.50 | 4582.50 | 4597.50 | sl | $-50.00 | confluence(mgc) rate=1.23 kz=kz_london |
| 2026-04-29 | 08:18 | BUY | 1 | 4581.30 | 4576.30 | 4591.30 | sl | $-50.00 | confluence(mgc) rate=1.26 kz=kz_new_york |
| 2026-04-29 | 10:55 | BUY | 1 | 4552.40 | 4547.40 | 4562.40 | tp | $+100.00 | confluence(mgc) rate=1.04 kz=kz_new_york |
| 2026-04-30 | 03:27 | BUY | 1 | 4602.20 | 4597.20 | 4612.20 | tp | $+100.00 | confluence(mgc) rate=1.07 kz=kz_london |
| 2026-04-30 | 04:46 | BUY | 1 | 4629.00 | 4624.00 | 4639.00 | tp | $+100.00 | confluence(mgc) rate=1.10 kz=kz_london |
| 2026-04-30 | 05:50 | BUY | 1 | 4634.50 | 4629.50 | 4644.50 | tp | $+100.00 | confluence(mgc) rate=1.03 kz=kz_london |
| 2026-04-30 | 11:26 | BUY | 1 | 4634.60 | 4629.60 | 4644.60 | sl | $-50.00 | confluence(mgc) rate=1.11 kz=kz_london_close |
| 2026-04-30 | 12:57 | SELL | 1 | 4619.80 | 4624.80 | 4609.80 | sl | $-50.00 | confluence(mgc) rate=1.14 kz=kz_london_close |
| 2026-05-01 | 03:05 | SELL | 1 | 4604.30 | 4609.30 | 4594.30 | sl | $-50.00 | confluence(mgc) rate=1.07 kz=kz_london |
| 2026-05-04 | 03:04 | SELL | 1 | 4599.10 | 4604.10 | 4589.10 | sl | $-50.00 | confluence(mgc) rate=1.01 kz=kz_london |
| 2026-05-04 | 03:06 | SELL | 1 | 4598.80 | 4603.80 | 4588.80 | sl | $-50.00 | confluence(mgc) rate=1.04 kz=kz_london |
| 2026-05-05 | 04:50 | BUY | 1 | 4563.20 | 4558.20 | 4573.20 | sl | $-50.00 | confluence(mgc) rate=1.14 kz=kz_london |
| 2026-05-06 | 03:28 | BUY | 1 | 4678.10 | 4673.10 | 4688.10 | tp | $+100.00 | confluence(mgc) rate=1.07 kz=kz_london |
| 2026-05-06 | 10:42 | BUY | 1 | 4723.50 | 4718.50 | 4733.50 | sl | $-50.00 | confluence(mgc) rate=1.35 kz=kz_new_york |
| 2026-05-06 | 10:58 | SELL | 1 | 4714.80 | 4719.80 | 4704.80 | tp | $+100.00 | confluence(mgc) rate=1.14 kz=kz_new_york |
| 2026-05-07 | 03:43 | BUY | 1 | 4751.90 | 4746.90 | 4761.90 | sl | $-50.00 | confluence(mgc) rate=1.12 kz=kz_london |
| 2026-05-07 | 09:30 | BUY | 1 | 4756.90 | 4751.90 | 4766.90 | tp | $+100.00 | confluence(mgc) rate=1.08 kz=kz_new_york |
| 2026-05-07 | 12:37 | SELL | 1 | 4725.20 | 4730.20 | 4715.20 | tp | $+100.00 | confluence(mgc) rate=1.06 kz=kz_london_close |
| 2026-05-11 | 04:19 | BUY | 1 | 4684.10 | 4679.10 | 4694.10 | sl | $-50.00 | confluence(mgc) rate=1.08 kz=kz_london |
| 2026-05-11 | 08:21 | BUY | 1 | 4688.90 | 4683.90 | 4698.90 | tp | $+100.00 | confluence(mgc) rate=1.13 kz=kz_new_york |
| 2026-05-11 | 10:23 | BUY | 1 | 4741.70 | 4736.70 | 4751.70 | sl | $-50.00 | confluence(mgc) rate=1.19 kz=kz_new_york |
| 2026-05-11 | 10:29 | SELL | 1 | 4734.60 | 4739.60 | 4724.60 | tp | $+100.00 | confluence(mgc) rate=1.30 kz=kz_new_york |
| 2026-05-11 | 10:56 | SELL | 1 | 4735.30 | 4740.30 | 4725.30 | sl | $-50.00 | confluence(mgc) rate=1.22 kz=kz_new_york |
| 2026-05-12 | 05:40 | BUY | 1 | 4709.10 | 4704.10 | 4719.10 | sl | $-50.00 | confluence(mgc) rate=1.17 kz=kz_london |
| 2026-05-13 | 09:14 | BUY | 1 | 4697.20 | 4692.20 | 4707.20 | sl | $-50.00 | confluence(mgc) rate=1.13 kz=kz_new_york |
| 2026-05-14 | 03:24 | BUY | 1 | 4706.20 | 4701.20 | 4716.20 | tp | $+100.00 | confluence(mgc) rate=1.06 kz=kz_london |
| 2026-05-14 | 05:48 | BUY | 1 | 4705.50 | 4700.50 | 4715.50 | sl | $-50.00 | confluence(mgc) rate=1.22 kz=kz_london |
| 2026-05-14 | 08:11 | BUY | 1 | 4705.70 | 4700.70 | 4715.70 | tp | $+100.00 | confluence(mgc) rate=1.19 kz=kz_new_york |
| 2026-05-14 | 08:56 | BUY | 1 | 4710.50 | 4705.50 | 4720.50 | sl | $-50.00 | confluence(mgc) rate=1.14 kz=kz_new_york |
| 2026-05-14 | 09:04 | SELL | 1 | 4703.90 | 4708.90 | 4693.90 | sl | $-50.00 | confluence(mgc) rate=1.30 kz=kz_new_york |
| 2026-05-14 | 09:17 | SELL | 1 | 4706.90 | 4711.90 | 4696.90 | tp | $+100.00 | confluence(mgc) rate=1.23 kz=kz_new_york |
| 2026-05-14 | 10:46 | SELL | 1 | 4691.60 | 4696.60 | 4681.60 | sl | $-50.00 | confluence(mgc) rate=1.35 kz=kz_new_york |