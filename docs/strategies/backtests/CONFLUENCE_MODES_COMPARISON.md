# Confluence-mode comparison (live rules: $500 DLL, $300/$500 caps, unlimited trades)

## Configurations compared
- **Baseline**: family = first underscore segment (5 mgc_* strategies → one `mgc` family). High-conf = ≥2 families.
- **Mode A**: family = full strategy name (every strategy is its own family). High-conf = ≥2 families.
- **Mode B**: family unchanged (collapses to mgc). High-conf = ≥1 other-asset same-strategy signal in ±30min.

## Results

| Mode | N fires | Wins | WR | qty=1 | qty≥2 | high-conf | Net $ |
|------|--------:|-----:|---:|------:|------:|----------:|------:|
| baseline | 8 | 1 | 12% | 6 | 2 | 1 | $+298.58 |
| mode_a_per_strategy_families | 12 | 3 | 25% | 7 | 5 | 4 | $+1,283.62 |
| mode_b_cross_asset_high_conf | 8 | 1 | 12% | 5 | 3 | 3 | $+58.08 |