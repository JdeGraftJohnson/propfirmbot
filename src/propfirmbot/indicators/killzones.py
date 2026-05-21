"""ICT Kill Zones — wall-clock NY local windows.

Source: docs/strategies/ict_killzones.md (mirror of innercircletrader.net).

ICT's published killzones are anchored to **EST** (winter time). When the
NY clock is on EDT (mid-March to early November) the same UTC moment maps
to wall-clock-time + 1 hour. Operator preference is to keep the killzones
aligned with the underlying market mechanics (UTC), so we shift the NY
local times +1h during DST.

Below are the **EDT-current** values. When DST ends in November, subtract
1 from every `time(h, ...)` value (or wire DST detection in
`SessionWindow.contains` — Phase 2).
"""

from __future__ import annotations

from datetime import time

from .session import SessionWindow

# Asian:         EST 19:00–22:00 → EDT 20:00–23:00
# London:        EST 02:00–05:00 → EDT 03:00–06:00
# New York:      EST 07:00–10:00 → EDT 08:00–11:00
# London Close:  EST 10:00–12:00 → EDT 11:00–13:00
# Futures Open:  18:00–22:00 EDT — added 2026-05-14 after BDM ORB backtest
#   showed futures-open ORB has +14pts higher WR than ny-open ORB across
#   all 5 micro futures (41.9% vs 27.4%). Bridges the gap between
#   London Close end (13:00) and Asian open (20:00) for the Globex re-open.
ASIAN        = SessionWindow("kz_asian",        time(20, 0), time(23, 0))
LONDON       = SessionWindow("kz_london",       time(3, 0),  time(6, 0))
NEW_YORK     = SessionWindow("kz_new_york",     time(8, 0),  time(11, 0))
LONDON_CLOSE = SessionWindow("kz_london_close", time(11, 0), time(13, 0))
FUTURES_OPEN = SessionWindow("kz_futures_open", time(18, 0), time(22, 0))

ALL_KILLZONES = (ASIAN, LONDON, NEW_YORK, LONDON_CLOSE, FUTURES_OPEN)
