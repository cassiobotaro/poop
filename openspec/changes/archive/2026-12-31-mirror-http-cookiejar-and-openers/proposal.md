# Proposal

## Why

ADR 139 left the openers of `urllib.request` out, so a POOP program cannot log
in to a site, keep its cookies or choose a proxy. The project owner asked for
the openers and `http.cookiejar`, last of the four deliveries chosen from the
survey of the modules POOP does not mirror.

## What Changes

- **`Urllib.request`** answers every name of Python's `__all__`: the openers,
  the handlers and the password managers.
- **`Http.cookiejar`**: jars, cookies and policies.
- A response answers `code`, and an `HTTPResponse` `msg`.
- **New ADRs 364 and 365**, which amend ADRs 139 and 140.
- **Docs**: `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `urllib-request-type`: the openers.
- `http-package-type`: `Http.cookiejar`.

## Impact

- Code: `poop/types/urllib_openers.py`, `http_cookiejar.py`,
  `urllib_crossing.py`, `urllib_request.py`, `urllib_.py`, `http_.py` and
  `exceptions.py`.
- Tests: `tests/test_types/test_urllib_openers.py`, `test_http_cookiejar.py`,
  and two programs run in both languages in `tests/test_python_parity.py`.

## Out of scope

- What hands out Python's own machinery, which ADR 364 lists.
