# Proposal

## Why

A POOP program cannot hash anything: `import hashlib` is refused (ADR 9), and
`obj.hash()` is Python's `hash()`, not a digest. The project owner asked for
`hashlib`, built as `Math`, `Json` and `Re` are, under their two rules: a
module's constants are attributes, and a POOP type answers a message only if
Python's own type has the equivalent builtin or method. Python's `bytes` has
no digest method, so the hashing lives on the module and on the hash objects
it answers.

## What Changes

- **`Hashlib` is injected into every program** and has no instances:
  `Hashlib()` answers `Hashlib has no instances — send its functions to the
  class, as in Hashlib.sha256(b"poop")`.
- **Every name of Python 3.15's `hashlib.__all__` but `file_digest` is on
  `Hashlib`**: the constructors `md5`, `sha1`, `sha224`, `sha256`, `sha384`,
  `sha512`, `sha3_224`, `sha3_256`, `sha3_384`, `sha3_512`, `shake_128`,
  `shake_256`, `blake2b` and `blake2s`; `new`, `pbkdf2_hmac` and `scrypt`;
  and the attributes `algorithms_guaranteed` and `algorithms_available`.
- **Hash objects are POOP types named as Python's**: `HASH` (what
  `sha256` and the other fixed-size constructors answer), `HASHXOF` (`shake_128`
  and `shake_256`, whose `digest` and `hexdigest` take a length), and the
  classes `blake2b` and `blake2s`, which a program builds with every BLAKE2
  parameter and which carry `SALT_SIZE`, `PERSON_SIZE`, `MAX_KEY_SIZE` and
  `MAX_DIGEST_SIZE`. Each answers `update`, `digest`, `hexdigest`, `copy`,
  and, as messages, Python's attributes `name()`, `digest_size()` and
  `block_size()`.
- **Bytes in, bytes out**: data is a `bytes`, `bytearray` or `memoryview`;
  `digest()`, `pbkdf2_hmac` and `scrypt` answer a POOP `bytes`, `hexdigest()` a
  `str`. A `str` is refused, as Python refuses one.
- **No message on `bytes`.**
- **Refusals**: a wrong kind in POOP's words (`#sha256's data must be a
  bytes-like object, got a str`), a wrong value in `hashlib`'s sentence
  (`unsupported hash algorithm nope`).
- **`import hashlib` names `Hashlib`**, and every other import's sentence lists
  it.
- **New ADR 109.** Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `hashlib-type`: the injected `Hashlib` class and the hash types it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Hashlib`, and `import hashlib`
  names `Hashlib`.

## Impact

- Code: `poop/types/hashlib_.py` (new), `poop/transformers/hashlib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_hashlib.py` (new), `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0109-*.md`.

## Out of scope

- **`hashlib.file_digest`**, which reads a file object: POOP has no file I/O.
- **The `string` keyword** of the constructors, which Python keeps only as a
  deprecated alias of `data`.
- **`hmac`**, a module of its own.
