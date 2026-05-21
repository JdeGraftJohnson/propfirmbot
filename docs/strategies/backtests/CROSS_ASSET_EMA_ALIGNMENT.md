# Cross-asset EMA-alignment backtest

Sum of net $ across all 5 assets per (strategy, side+stack).

| Strategy | BUY bull | BUY mixed | BUY bear | SELL bull | SELL mixed | SELL bear | Recommendation |
|----------|---------:|----------:|---------:|----------:|-----------:|----------:|----------------|
| bdm_orb | $-680<br>n=164 | $+97<br>n=61 | $+1,693<br>n=109 | $-2,138<br>n=121 | $+1,967<br>n=63 | $-3,237<br>n=131 | **`trend_or_mixed`** (counter-trend works; only block extreme stacks) |
| consolidation | $+1,461<br>n=94 | $-42<br>n=5 | $+0<br>n=0 | $+0<br>n=0 | $-25<br>n=4 | $-340<br>n=79 | None |
| session_reversal | $+3,371<br>n=51 | $+254<br>n=34 | $-80<br>n=19 | $+273<br>n=26 | $+5,159<br>n=43 | $-316<br>n=48 | None |
| liquidity_sweep | $-735<br>n=63 | $+1,618<br>n=239 | $-459<br>n=739 | $-1,926<br>n=634 | $-2,127<br>n=205 | $-1,846<br>n=65 | **`trend_or_mixed`** (counter-trend works; only block extreme stacks) |
| fibonacci | $+292<br>n=27 | $-47<br>n=9 | $-95<br>n=28 | $+106<br>n=37 | $-183<br>n=5 | $-882<br>n=24 | **`trend_or_mixed`** (counter-trend works; only block extreme stacks) |
| vcp | $+8,092<br>n=986 | $+949<br>n=328 | $+678<br>n=97 | $+617<br>n=105 | $+77<br>n=365 | $+1,058<br>n=773 | None |