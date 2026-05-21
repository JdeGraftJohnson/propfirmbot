"""Session windows used across the MGC strategies.

All windows are defined in America/New_York. The MGC futures Globex day runs
18:00 ET → 17:00 ET the next calendar day. Named windows (NYT / Tokyo /
London) come straight from the Pine `MGC_Session_Reversal_Probability` script.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")


@dataclass(frozen=True)
class SessionWindow:
    name: str
    start: time
    end: time              # exclusive
    crosses_midnight: bool = False  # for windows like 18:00–17:00

    def contains(self, ts: datetime) -> bool:
        local = ts.astimezone(ET).time()
        if not self.crosses_midnight:
            return self.start <= local < self.end
        return local >= self.start or local < self.end


# MGC Globex day — 18:00 ET → 17:00 ET (next day). Crosses midnight.
MGC_SESSION = SessionWindow("mgc", time(18, 0), time(17, 0), crosses_midnight=True)

# Named windows (consolidation → reversal). Sources: Pine script ② Named Sessions.
NYT_CONSOL = SessionWindow("nyt_consol",   time(6, 0),  time(7, 0))
NYT_REV    = SessionWindow("nyt_rev",      time(7, 0),  time(7, 30))
TOKYO_CONSOL = SessionWindow("tokyo_consol", time(20, 0), time(21, 0))
TOKYO_REV    = SessionWindow("tokyo_rev",    time(21, 0), time(21, 30))
LONDON_CONSOL = SessionWindow("london_consol", time(3, 0), time(4, 0))
LONDON_REV    = SessionWindow("london_rev",    time(4, 0), time(4, 30))


def in_window(window: SessionWindow, ts: datetime) -> bool:
    return window.contains(ts)


def in_mgc_session(ts: datetime) -> bool:
    return MGC_SESSION.contains(ts)


def is_new_mgc_day(ts: datetime, prev_ts: datetime | None) -> bool:
    """True when `ts` is at/after 18:00 ET and `prev_ts` was before."""
    if prev_ts is None:
        return False
    cur = ts.astimezone(ET).time()
    prev = prev_ts.astimezone(ET).time()
    return cur >= time(18, 0) and prev < time(18, 0)
