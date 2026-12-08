# Proposal

## Why

A POOP program cannot draw a token for a password reset, a session key or an
invitation link: `Random` is not for secrets, as Python's `random` is not, and
`import secrets` is refused (ADR 9).

The project owner asked for Python's `secrets` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. No builtin type of Python has a
`token_hex` or a `randbelow`, so the functions live on `Secrets` alone.

## What Changes

- **`Secrets` is injected into every program**, beside the other mirrored
  modules, and has no instances: `Secrets()` answers `Secrets has no
  instances — send its functions to the class, as in Secrets.token_hex(16)`.
- **Every function of Python 3.15's `secrets` is a message of `Secrets`**,
  under its own name and with its own parameters: `choice`, `randbelow`,
  `randbits`, `token_bytes`, `token_hex`, `token_urlsafe` and
  `compare_digest`. They answer POOP values: `token_bytes` a `bytes`,
  `token_hex` and `token_urlsafe` a `str`, `randbelow` and `randbits` an
  `int`, `compare_digest` a `bool`, `choice` the element drawn.
- **`Secrets.DEFAULT_ENTROPY` is an `int` attribute**, `32`, the byte count a
  token takes when none is given.
- **`SystemRandom` is left out**: it is `random.SystemRandom` re-exported, and
  `Random` already leaves `random`'s generator classes out (ADR 95).
- **A wrong kind is refused in POOP's words**; a wrong value raises
  `ValueError` naming the message and the argument.
- **`import secrets` is told where secrets is**: `import is forbidden —
  secrets is already in scope as Secrets, as in Secrets.token_hex(16)`. Every
  other import's sentence lists `Secrets`.
- **New ADR 112** (101 and 105 to 111 are taken or reserved by the concurrent
  datetime, itertools, heapq, bisect, uuid, hashlib, base64 and pathlib
  changes).
- **Docs**: `README.md` (a *Secrets* section), `MIGRATION.md` (the import row,
  a `secrets` section and a `Secrets` reference), `AGENTS.md` (the injected
  names).

## Capabilities

### New Capabilities
- `secrets-type`: the injected `Secrets` class and its functions.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Secrets`, and `import secrets`
  names `Secrets`.

## Impact

- Code: `poop/types/secrets_.py`, `poop/transformers/secrets_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_secrets.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0112-*.md`.

## Out of scope

- **`Secrets.SystemRandom`.** A generator class is `random`'s decision, not
  `secrets`'s; ADR 95 left it out of `Random`.
- **Messages on `bytes` or `str`.** `b"x".compare_digest(b"y")` has no Python
  method behind it.
