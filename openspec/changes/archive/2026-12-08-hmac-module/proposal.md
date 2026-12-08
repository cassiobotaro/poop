# Proposal

## Why

A POOP program cannot sign a message with a key: `import hmac` is refused
(ADR 9), and `Hashlib.pbkdf2_hmac` derives a key but answers no MAC. The
project owner asked for the next batch of modules, `hmac` among them.

## What Changes

- **`Hmac` is injected into every program**, beside the other injected
  classes, and has no instances: `Hmac()` answers `Hmac has no instances —
  send its functions to the class, as in Hmac.new(b"key", b"msg", "sha256")`.
- **Every public name of `hmac` is on `Hmac`**: `new`, `digest` and
  `compare_digest` as messages, `HMAC`, `trans_36`, `trans_5C` and
  `digest_size` as attributes. `HMAC` is a POOP type a program builds, as in
  Python, answering `update`, `digest`, `hexdigest`, `copy` and its data
  attributes.
- **The digest is a `str` or one of `Hashlib`'s constructors**, as in
  `Hmac.new(key, msg, Hashlib.sha256)`.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import hmac` is told where hmac is**: `import is forbidden — hmac is
  already in scope as Hmac, as in Hmac.new(b"key", b"msg", "sha256")`. Every
  other import's sentence lists `Hmac`.
- **New ADR 260.**
- **Docs**: `README.md` (a *Hmac* section), `MIGRATION.md` (the import row,
  a `hmac` section and a `Hmac` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `hmac-type`: the injected `Hmac` class and the `HMAC` it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Hmac`, and `import hmac` names
  `Hmac`.

## Impact

- Code: `poop/types/hmac_.py`, `poop/transformers/hmac_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_hmac.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0260-hmac-is-an-injected-class-mirroring-the-hmac-module.md`.

## Out of scope

- **A digest given as a program's block or as a module.** `hmac` feeds its
  inner and outer hashes Python's bytes and reads Python's digests back.
