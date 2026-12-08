# Proposal

## Why

The project owner asked for the modules not yet requested, with network
access as in Python. ADR 173 brought `http.client` and `http.cookies` in and
left `http.server`, which serves requests through a program's handler class,
to a decision of its own.

## What Changes

- **`Http.server`**, an attribute of `Http`: `HTTPServer`,
  `ThreadingHTTPServer`, `BaseHTTPRequestHandler`,
  `SimpleHTTPRequestHandler`.
- **A program's handler class**: a subclass of `BaseHTTPRequestHandler` or
  `SimpleHTTPRequestHandler`, whose `do_*` methods, log overrides and class
  settings the server reaches through a native handler built per class.
- **New ADR 200.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `http-server-type`: `Http.server`, its servers and its handlers.

### Modified Capabilities
None at the spec level: `no-import-validator` already names `Http`.

## Impact

- Code: `poop/types/http_server.py`, `poop/types/http_.py`.
- Tests: `tests/test_types/test_http_server.py`, `test_no_python_wording.py`,
  `test_python_attributes.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0200-*.md`.

## Out of scope

- **`HTTPSServer` and `ThreadingHTTPSServer`**: POOP has no `ssl`.
