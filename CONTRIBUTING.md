# Contributing

Thanks for your interest in contributing. This project is small and the
process is light, but two areas need care.

## Broker adapters

The single thing this repository explicitly does **not** ship is a
concrete broker adapter. We welcome adapter PRs that meet all of the
following:

1. **Venue ToS permits it.** Confirm in the PR description that the
   venue's developer terms permit you to publish (and the project to
   redistribute under MIT) a derivative work that calls the venue's
   public API. If you are unsure, ship the adapter under your own
   account in a separate repository and link to it from
   `src/propfirmbot/broker/README.md`'s "third-party adapters"
   section.
2. **No scraped vendor material.** Do not include vendor documentation,
   OpenAPI specs, or sample payloads whose redistribution license is
   unclear. Reference the official docs by URL; do not copy them.
3. **No real credentials, account ids, or sample API responses with
   identifiers.** Synthetic-only.
4. **The adapter implements `propfirmbot.broker.BrokerClient`** and
   keeps vendor-specific shapes inside the adapter package — the
   neutral dataclasses defined in `broker/base.py` are the only types
   that should cross the boundary.

## Strategies, indicators, risk

Smaller changes are welcome via standard pull request. Please:

- Keep strategies pure (no network, no globals).
- Add or update a test under `tests/`.
- For any time-windowed or session-gated logic, add or update a runbook
  under `docs/runbooks/`.

## Tests

```bash
PYTHONPATH=src python3 -m pytest -q
```

Pull requests should keep the suite green except for the one
pre-existing failure documented inline (`test_context_filter_drop_is_recorded`).
