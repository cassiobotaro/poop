# Proposal

## Why

A POOP program that names an HTTP status or method writes the number or the
text by hand, and `import http` is refused (ADR 9). The project owner asked
for Python's `http` and `urllib` packages. The two enums of the `http`
package reach nothing and compute nothing, so they need no decision about the
network and come first.

## What Changes

- **`HTTPStatus` and `HTTPMethod` are injected into every program**, under
  Python's spelling, as `from http import HTTPStatus` makes them (ADR 103's
  shape).
- **They are POOP enums**: `HTTPStatus` an `IntEnum`, `HTTPMethod` a
  `StrEnum`, with every member, value and alias of CPython's, read off it at
  start-up.
- **Python's attributes are attributes** (ADR 115): `phrase`, `description`
  and the five `is_*` checks of a status, and `description` of a method.
- **`import http` is told where http is**: `import is forbidden — http is
  already in scope as HTTPStatus and HTTPMethod, as in HTTPStatus.NOT_FOUND`.
  Every other import's sentence lists both names.
- **New ADR 170.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `http-type`: the injected `HTTPStatus` and `HTTPMethod` enums.

### Modified Capabilities
- `no-import-validator`: the sentence lists `HTTPStatus` and `HTTPMethod`,
  and `import http` names them.

## Impact

- Code: `poop/types/http_.py`, `poop/transformers/http_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_http.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`,
  `test_python_attributes.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0170-*.md`.

## Out of scope

- **`http.client`, `http.server`, `http.cookies`** and the network parts of
  `urllib`: they wait for the project owner's decision on network access.
- **`urllib.parse`**: its own change.
