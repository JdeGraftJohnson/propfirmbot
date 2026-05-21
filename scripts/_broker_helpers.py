"""Backtest-only broker shims for the public release.

The full bot ships with no concrete broker adapter (see
`src/propfirmbot/broker/README.md`). The backtest harness in
`scripts/backtest_lib.py` predates the broker abstraction and still
calls a legacy `client.retrieve_bars(...)` shape directly. To keep the
backtest scripts runnable off a local bar cache without forcing every
implementer to ship a full adapter, these helpers provide:

  - `build_http_client()` — returns `None`. The legacy scripts only use
    the return value as an opaque token to pass into the next call.
  - `get_config()` — returns a tiny object with `.live_data = False`,
    enough to satisfy the scripts that read it.
  - `PropFirmClient` — a backwards-compatible stub whose
    `retrieve_bars(...)` raises `NotImplementedError` with a clear
    message. Run a backtest with a populated `scripts/.bar_cache/`
    directory and nothing in here will ever be called.

To run a backtest that actually pulls fresh history, write a concrete
`BrokerClient` adapter (see `src/propfirmbot/broker/README.md`) and
replace `PropFirmClient` below with a thin wrapper that calls into it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class _Config:
    live_data: bool = False


def get_config() -> _Config:
    return _Config()


def build_http_client() -> None:
    """Opaque token passed into PropFirmClient(); not used by the cache path."""
    return None


class PropFirmClient:
    """Legacy backtest-only client shim. Network calls raise NotImplementedError."""

    def __init__(self, _http: Any = None) -> None:
        self._http = _http

    def retrieve_bars(
        self,
        *,
        contract_id: str,
        live: bool,
        start_time: datetime,
        end_time: datetime,
        unit: int,
        unit_number: int,
        limit: int = 20_000,
        include_partial_bar: bool = False,
    ) -> list[dict]:
        raise NotImplementedError(
            "Backtest cache miss: this public release ships no broker "
            "adapter, so historical bars cannot be pulled from the wire. "
            "Either pre-populate scripts/.bar_cache/ with cached bars, or "
            "wire a concrete BrokerClient adapter (see "
            "src/propfirmbot/broker/README.md) and replace "
            "scripts/_broker_helpers.PropFirmClient with a thin shim that "
            "calls it."
        )
