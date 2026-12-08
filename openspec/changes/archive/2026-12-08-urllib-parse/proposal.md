# Proposal

## Why

A POOP program that reads the parts of a URL, builds a query string or quotes
a path does it by hand, and `import urllib` is refused (ADR 9). The project
owner asked for Python's `urllib` and `http` packages. `urllib.parse` never
reaches the network, so it needs no decision about network access and comes
first.

## What Changes

- **`Urllib` is injected into every program** and has no instances. Its
  attribute `parse` is `urllib.parse`, as a class with no instances.
- **Every name of Python 3.15's `urllib.parse.__all__` is on
  `Urllib.parse`**: the fifteen functions as messages, under their names and
  parameters, and the six result classes as attributes.
- **Results are POOP named tuples** whose fields, `username`, `password`,
  `hostname` and `port` are attributes (ADRs 114 and 115), with `geturl`,
  `encode`, `decode` and `replace` as messages.
- **A wrong kind is refused in POOP's words**; `urllib.parse`'s own
  refusals keep its sentences as the mirrors.
- **`import urllib` is told where urllib is**: `import is forbidden — urllib
  is already in scope as Urllib, as in Urllib.parse.quote("a b")`. Every other
  import's sentence lists `Urllib`.
- **New ADR 171.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `urllib-type`: the injected `Urllib` class and `Urllib.parse`.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Urllib`, and `import urllib`
  names it.

## Impact

- Code: `poop/types/urllib_.py`, `poop/transformers/urllib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_urllib.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`,
  `test_python_attributes.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0171-*.md`.

## Out of scope

- **`urllib.request`, `urllib.error`, `urllib.robotparser`**: they reach the
  network and wait for the project owner's decision.
- **Messages on `str`**: Python's `str` has none of these methods.
