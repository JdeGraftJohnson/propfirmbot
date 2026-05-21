# Custom-windows × MES-vcp-confluence sweep (vcp-only)

## Spec
- Trading: only `mgc_vcp` on MGC. Context-only: `mgc_vcp` on MES.
- ContextFilter for vcp = require MES vcp same-direction within ±30min.
- DLL=$400/23h Globex day. Max 5 trades/day. Per-trade $300/$500. RR=3:1. Long+short.
- Custom 3-window: 08:00-09:00, 18:00-19:00, 21:00-22:00 ET.
- ICT killzones: Asian, London, NY, LondonClose, FuturesOpen.
- Entries+exits forced into the active window via window_close outcome.
- Pattern TF drives strategy.on_bar; Entry TF used for forward-scan TP/SL precision.

## Results matrix

| Mode | Pattern TF | Entry TF | Lookback | N | Wins | WR | TP | SL | EOD | WC | qty≥2 | Days | Cap-hit | Net $ |
|------|-----------|----------|----------|---|------|----|----|----|----|----|------|------|---------|-------|
| custom_3w | 5m | 1m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 5m | 1m | 45d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 5m | 5m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 5m | 5m | 45d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 15m | 1m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 15m | 1m | 45d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 15m | 5m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| custom_3w | 15m | 5m | 45d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| ict_kz_only | 5m | 1m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| ict_kz_only | 5m | 1m | 45d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| ict_kz_only | 5m | 5m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| ict_kz_only | 5m | 5m | 45d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| ict_kz_only | 15m | 1m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| ict_kz_only | 15m | 1m | 45d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| ict_kz_only | 15m | 5m | 30d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |
| ict_kz_only | 15m | 5m | 45d | 0 | 0 | 0% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | $+0.00 |

## Aggregate by time-mode

- **custom_3w**: 0 total fires, 0 wins (0% WR), total net **$+0.00** (across 8 cells)
- **ict_kz_only**: 0 total fires, 0 wins (0% WR), total net **$+0.00** (across 8 cells)

## Best cell

**custom_3w** pattern=5m entry=1m lookback=30d → **$+0.00** (n=0, wr=0%)

## Caveats

- VCP-only restricts the strategy universe. Trade volume will be much lower than the multi-strategy runs.
- Custom 3-window mode (~3hr/day) vs ICT killzones (~14hr/day) — expect a 4-5× volume gap before this constraint.
- MES vcp confluence requires MES vcp to fire same-direction within ±30min — additional ~50-70% reduction.
- Entries+exits in 1-hour windows at 3:1 RR: most trades will exit by `window_close` rather than TP/SL.
- Sample sizes will be small. N usually < 20 per cell.
