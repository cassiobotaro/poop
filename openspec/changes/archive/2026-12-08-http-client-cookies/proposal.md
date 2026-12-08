# Proposal

## Why

The project owner asked for the modules not yet requested. ADR 170 brought
`http` in as its two enums only, and ADR 172 opened the network to
`Urllib.request`. `http.client` and `http.cookies` are the rest of `http` a
program sends requests and reads cookies with.

## What Changes

- **`Http`**, a new injected class with no instances: `Http.client`,
  `Http.cookies`, `Http.HTTPStatus` and `Http.HTTPMethod`. `HTTPStatus` and
  `HTTPMethod` stay in scope under their own names.
- **`Http.client`**: `HTTPConnection`, `HTTPSConnection`, `HTTPResponse`,
  `HTTPMessage`, `responses`, `HTTP_PORT`, `HTTPS_PORT`, `error`, and
  `HTTPException` with its thirteen subclasses mirrored in Python's tree.
- **`Http.cookies`**: `SimpleCookie`, `BaseCookie`, `Morsel`, `CookieError`.
- **`Urllib.request`** raises `http.client`'s exceptions as their mirrors,
  where it raised `ValueError`.
- **`import http`** names `Http` in its refusal; the list of injected names
  gains `Http`.
- **New ADR 173.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `http-package-type`: `Http`, `Http.client` and `Http.cookies`.

### Modified Capabilities
- `no-import-validator`: the injected names gain `Http`, and importing
  `http` names it.

## Impact

- Code: `poop/types/http_.py`, `poop/types/http_client.py`,
  `poop/types/http_cookies.py`, `poop/types/http_errors.py`,
  `poop/types/urllib_request.py`, `poop/transformers/http_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_http_client.py`,
  `tests/test_types/test_http_cookies.py`, `test_no_python_wording.py`,
  `test_python_attributes.py`, `test_namespace.py`, `test_no_import.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0173-*.md`.

## Out of scope

- **`http.server`**: serving requests means subclassing a handler; its own
  decision.
- **`ssl` contexts**: `HTTPSConnection`'s `context` takes none only.
- **`BaseCookie.js_output`**: deprecated in Python 3.15.
