# Cross-asset level-confluence backtest

Sum of net $ across all 5 assets per (strategy, bucket). Per-asset detail in each `<ASSET>/level_confluence_backtest.md`.

| Strategy | ALLOW (positive net, n≥10 across all assets) | BLOCK (negative net) |
|----------|-----------------------------------------------|----------------------|
| bdm_orb | near_pdl (+$192, n=10), above_pwh (+$1096, n=125), below_pdl (+$605, n=35), no_levels (+$102, n=19) | near_pdh ($-986, n=47), below_pwl ($-1733, n=34), above_pdh ($-652, n=32), mid_range ($-690, n=327), near_pwh ($-166, n=12) |
| consolidation | below_pdl (+$853, n=12), above_pwh (+$1312, n=45) | mid_range ($-730, n=67), near_pdh ($-70, n=38) |
| session_reversal | above_pwh (+$1252, n=40), below_pwl (+$1797, n=12), below_pdl (+$1760, n=16), mid_range (+$941, n=103), near_pdh (+$409, n=11) | above_pdh ($-358, n=17) |
| liquidity_sweep | below_pwl (+$527, n=142), no_levels (+$800, n=55) | near_pwh ($-181, n=26), near_pwl ($-39, n=11), near_pdh ($-1311, n=70), near_pdl ($-122, n=34), above_pwh ($-356, n=384), above_pdh ($-568, n=136), below_pdl ($-315, n=161), mid_range ($-4144, n=912) |
| fibonacci | *none* | mid_range ($-552, n=101), above_pwh ($-321, n=16) |
| vcp | near_pwh (+$524, n=86), near_pdl (+$489, n=62), above_pwh (+$3460, n=547), below_pwl (+$2068, n=142), above_pdh (+$1288, n=132), mid_range (+$6327, n=1255) | near_pwl ($-165, n=11), near_pdh ($-1092, n=195), below_pdl ($-440, n=147), no_levels ($-777, n=52), near_wk_swing_high ($-433, n=19) |