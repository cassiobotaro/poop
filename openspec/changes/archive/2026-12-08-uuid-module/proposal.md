# Proposal

## Why

A POOP program cannot make a UUID: `import uuid` is refused (ADR 9), and no
POOP type answers one. The project owner asked for `uuid`, built as `Math`,
`Json` and `Re` are, under their two rules: a module's constants are
attributes, and a POOP type answers a message only if Python's own type has
the equivalent builtin or method.

## What Changes

- **`Uuid` is injected into every program** and has no instances: `Uuid()`
  answers `Uuid has no instances — send its functions to the class, as in
  Uuid.uuid4()`.
- **The generators that need nothing from the host are messages of `Uuid`**:
  `uuid3(namespace, name)`, `uuid4()`, `uuid5(namespace, name)`, `uuid7()` and
  `uuid8(a=None, b=None, c=None)`, with Python's parameters.
- **The constants are attributes**: `NAMESPACE_DNS`, `NAMESPACE_URL`,
  `NAMESPACE_OID`, `NAMESPACE_X500`, `NIL` and `MAX` are `UUID`s;
  `RESERVED_NCS`, `RFC_4122`, `RESERVED_MICROSOFT` and `RESERVED_FUTURE` are
  `str`s.
- **`Uuid.UUID` is a POOP type** built as Python's is, from one of `hex`,
  `bytes`, `bytes_le`, `fields` or `int`, with an optional `version`. Python's
  attributes are messages: `bytes()`, `bytes_le()`, `fields()`, `hex()`,
  `int()`, `urn()`, `version()`, `variant()`, `time_low()`, `time_mid()`,
  `time_hi_version()`, `clock_seq_hi_variant()`, `clock_seq_low()`, `node()`,
  `time()` and `clock_seq()`. It prints as its canonical text, compares and
  orders by value, hashes, and converts with `str(u)` and `int(u)`, as
  Python's builtins convert one.
- **`int(u)`**: POOP's `int` converter learns `UUID`, as it learned
  `Decimal`, since Python's `int()` takes a UUID.
- **Refusals**: a wrong kind in POOP's words (`#uuid5's namespace must be a
  UUID, got a str`), a wrong value in `uuid`'s sentence (`badly formed
  hexadecimal UUID string`).
- **`import uuid` names `Uuid`**, and every other import's sentence lists it.
- **New ADR 108.** Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `uuid-type`: the injected `Uuid` class and the `UUID` type it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Uuid`, and `import uuid` names
  `Uuid`.

## Impact

- Code: `poop/types/uuid_.py` (new), `poop/transformers/uuid_.py`,
  `poop/transformers/_registry.py`, `poop/transformers/int.py`,
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_uuid.py` (new), `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0108-*.md`.

## Out of scope

- **`uuid1`, `uuid6` and `getnode`.** Called without a `node`, `uuid1` and
  `uuid6` read the host's network hardware address through `getnode`, which
  may also run a system command. A POOP program does not reach the machine it
  runs on: it has no file I/O and no `os`. `uuid7` gives a time-ordered UUID
  without the address.
- **`SafeUUID` and `UUID.is_safe`**: only `uuid1` sets a value other than
  `unknown`.
- **`uuid.main`**, the command line.
