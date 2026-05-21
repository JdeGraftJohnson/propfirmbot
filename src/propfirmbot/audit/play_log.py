"""Durable JSONL audit trail for every play the bot considers.

One line per event in `~/.local/state/propfirmbot/plays.jsonl` (override with
`PROPFIRMBOT_PLAY_LOG`). Survives restarts; the text log in `/tmp/` does not.

Event shape:

    {"ts": "2026-05-18T22:14:03.412+00:00", "action": "fired", ...}

Actions emitted today:

    skipped   strategy refused a rung pre-coordinator (e.g. over per-trade cap)
    emitted   strategy returned an OrderIntent (may still be vetoed downstream)
    dropped   coordinator filter / gate / risk-veto / router-error blocked it
    fired     router.submit succeeded — order is at the broker
    filled    UserHub GatewayUserTrade — broker-confirmed execution

`set_active(True)` is called once warmup finishes so the 12-day replay does
not pollute the audit file. Best-effort: any I/O failure is logged at WARNING
and dropped — the trading loop is never blocked by audit-write failure.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

_DEFAULT_PATH = Path.home() / ".local" / "state" / "propfirmbot" / "plays.jsonl"

_lock = threading.Lock()
_active = False
_path: Path | None = None
_warned = False  # warn-once on write failure


def path() -> Path:
    global _path
    if _path is None:
        env = os.environ.get("PROPFIRMBOT_PLAY_LOG")
        _path = Path(env).expanduser() if env else _DEFAULT_PATH
    return _path


def set_active(on: bool) -> None:
    """Enable/disable writes. Off during warmup, on for the live loop."""
    global _active
    _active = bool(on)
    if on:
        try:
            path().parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            log.exception("could not create play-log directory")


def is_active() -> bool:
    return _active


def _coerce(v: Any) -> Any:
    if isinstance(v, datetime):
        return v.isoformat()
    if hasattr(v, "value"):  # enum-ish (Side)
        return v.value
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    return repr(v)


def log_event(action: str, **fields: Any) -> None:
    """Append one JSONL event. No-op when inactive."""
    global _warned
    if not _active:
        return
    record = {"ts": datetime.now(timezone.utc).isoformat(), "action": action}
    for k, v in fields.items():
        record[k] = _coerce(v)
    line = json.dumps(record, separators=(",", ":")) + "\n"
    try:
        with _lock:
            with path().open("a", encoding="utf-8") as f:
                f.write(line)
    except Exception:
        if not _warned:
            log.exception("play-log write failed (warn-once); subsequent failures silent")
            _warned = True
