"""Account position tracker — "is the account flat right now?"

Polls `/api/Position/searchOpen`. The MGC-only bot has no other instruments,
so any open position on the account means the bot is holding a trade.

Used to flat-gate the ORB3 breakout and the level-reclaim reversal — both
fire only when the account is flat — and to let the reversal detect that a
level-targeting play has closed.

Fail-safe: if the position query errors, the tracker reports NOT flat. A
flat-gated entry then stands down rather than risk doubling a position whose
state is unknown.
"""

from __future__ import annotations

import logging

log = logging.getLogger(__name__)


class PositionTracker:
    def __init__(self, client, account_id: int) -> None:
        self.client = client
        self.account_id = account_id
        self._flat = True
        self._count = 0

    def refresh(self) -> bool:
        """Re-query open positions. Returns the current flat state."""
        try:
            positions = self.client.search_open_positions(self.account_id)
        except Exception:
            log.exception("position refresh failed — reporting NOT flat (fail-safe)")
            self._flat = False
            return False
        self._count = len(positions)
        self._flat = (self._count == 0)
        return self._flat

    @property
    def is_flat(self) -> bool:
        return self._flat

    @property
    def open_count(self) -> int:
        return self._count
