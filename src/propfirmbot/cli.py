"""Operator CLI stubs — `propfirmbot <subcommand>`.

In this public release the CLI surface is intentionally minimal: it
exposes only commands that do not require a concrete broker adapter.
The discovery / live-trading commands (account listing, isolation audit,
position dump, level snapshot) are useful in your own deployment, but
they need a real `BrokerClient` implementation — write your adapter
first (see `propfirmbot.broker.README.md`), then wire it into a CLI
entrypoint downstream of this repo (the recommended pattern is a thin
script in your private deployment repo that imports this package).
"""

from __future__ import annotations

import argparse
import sys


def cmd_dropped(_: argparse.Namespace) -> int:
    """Stub note for inspecting the dropped-intent audit log.

    The coordinator's `coord.dropped_intents` deque is in-process state;
    introspect it from a live REPL or by wiring a periodic dump in your
    live runner. Each record carries:

        ts, asset, strategy, side, qty, layer, reason, stop, tp

    Layers: context_filter | level_filter | gate | risk_veto | router_error
    """
    print(
        "Dropped-intent log lives in the running coordinator's "
        "`coord.dropped_intents` deque (last 5000 entries)."
    )
    print(
        "Inspect from your live runner's REPL, or wire a periodic dump."
    )
    print()
    print(
        "Layers: context_filter | level_filter | gate | risk_veto | router_error"
    )
    print(
        "Each record: ts, asset, strategy, side, qty, layer, reason, stop, tp"
    )
    return 0


def cmd_reset_trades(_: argparse.Namespace) -> int:
    """Stub: the per-session trade counter lives in-process on the running bot."""
    print("Per-session trade counter is in-process state on the running bot.")
    print("To reset: restart the live runner, or call risk.manual_reset()")
    print("from the bot's REPL.")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="propfirmbot")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser(
        "dropped",
        help="Show stub note for inspecting the dropped-intent audit log",
    ).set_defaults(func=cmd_dropped)
    sub.add_parser(
        "reset-trades",
        help="Reset the per-session trade counter (manual gate after 3-trade cap)",
    ).set_defaults(func=cmd_reset_trades)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
