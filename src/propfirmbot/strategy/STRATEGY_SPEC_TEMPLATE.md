# Strategy spec template

Fill one of these out per strategy you want the bot to run, then translate
into a `Strategy` subclass under `src/propfirmbot/strategy/`.

```yaml
name:                 # short slug, used as Strategy.name
instrument:           # e.g. ES, NQ, MES, MNQ, CL, GC
contract_resolution:  # "front-month", "lead-quarter", or explicit symbol like ESM6
timeframe:            # "1m" | "5m" | "15m" | "1h" | "1d" | "tick"
session_window:       # local TZ + start–end, e.g. "America/Chicago 08:30-15:00"
warmup_bars:          # how many bars of history to seed before any signal

entry_rule: |
  English description of WHEN to enter long/short.
  Be specific enough to translate to code.
exit_rule: |
  Profit target rule (price level, R-multiple, time-based, opposite signal, ...).
stop_rule: |
  Initial stop placement + any trailing logic. Default: ATR(14) * 1.5 below entry.
position_sizing: |
  Risk-budget per trade as % of account equity (e.g. 0.5%) and the contract
  count derivation. Hard ceiling = PropFirmRules.max_contracts.

filters:              # optional extras
  - "no entries within 5 minutes of a scheduled news event"
  - "skip Mondays"
notes:                # anything else
```

Pseudocode for the Strategy subclass goes below the spec — the `on_bar` hook
returns an `OrderIntent` when the entry rule fires, `None` otherwise.
