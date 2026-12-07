# Proposal

## Why

A POOP program cannot encode bytes as Base64 or read them back. `import
base64` is refused (ADR 9), and no POOP type answers it: Python's `bytes` has
`hex()` and `fromhex()`, but no Base64 method. The project owner asked for
`base64`, built as `Math`, `Json` and `Re` are, under their two rules: a
module's constants are attributes, and a POOP type answers a message only if
Python's own type has the equivalent builtin or method.

## What Changes

- **`Base64` is injected into every program**, beside the other mirrored
  modules, and has no instances: `Base64()` answers `Base64 has no instances —
  send its functions to the class, as in Base64.b64encode(b"hi")`.
- **Every function of Python 3.15's `base64` but `encode` and `decode` is a
  message of `Base64`**, under its name and with its parameters:
  `b64encode`, `b64decode`, `standard_b64encode`, `standard_b64decode`,
  `urlsafe_b64encode`, `urlsafe_b64decode`, `b32encode`, `b32decode`,
  `b32hexencode`, `b32hexdecode`, `b16encode`, `b16decode`, `b85encode`,
  `b85decode`, `a85encode`, `a85decode`, `z85encode`, `z85decode`,
  `encodebytes` and `decodebytes`.
- **The constants are attributes**: `Base64.MAXLINESIZE` and
  `Base64.MAXBINSIZE`, each an `int`.
- **Bytes in, bytes out**: data is a `bytes`, `bytearray` or `memoryview`; a
  decoder also takes an ASCII `str`, as Python's does. Every function answers
  a POOP `bytes`.
- **A malformed encoding raises `binascii.Error`'s mirror**, a `ValueError`,
  with `base64`'s sentence (`Incorrect padding`). `base64` does not export the
  class, so `Base64` has no attribute for it: `except_(ValueError, …)` catches
  it.
- **No message on `bytes`.** Python's `bytes` has no Base64 method.
- **Refusals**: a wrong kind in POOP's words (`#b64encode's s must be a
  bytes-like object, got a str`), a wrong value in `base64`'s sentence.
- **`import base64` names `Base64`**, and every other import's sentence lists
  it.
- **New ADR 110.** Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `base64-type`: the injected `Base64` class, its constants and functions.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Base64`, and `import base64`
  names `Base64`.

## Impact

- Code: `poop/types/base64_.py` (new), `poop/transformers/base64_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_base64.py` (new), `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0110-*.md`.
- Runs beside the changes adding `uuid`, `hashlib` and other modules, which
  touch the same lists; whichever merges later rebases and appends its name.

## Out of scope

- **`base64.encode` and `base64.decode`**, which read and write file objects:
  POOP has no file I/O.
- **`base64.main`**, the command line, and `bytes_types` and `binascii`, which
  `base64` keeps for itself.
- **A `Base64.Error` attribute**: Python's `base64` has none.
