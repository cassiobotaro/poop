# Proposal

## Why

A POOP program that packs data, checks a CRC, or reads a stream another
program compressed has no way to do it, and `import zlib` is refused (ADR 9).

The project owner asked for Python's `zlib` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's `bytes` has no `compress`, so the
functions live on `Zlib` alone.

## What Changes

- **`Zlib` is injected into every program**, beside the other injected
  classes, and has no instances.
- **Every constant of Python 3.15's `zlib` is an attribute of `Zlib`**:
  `Zlib.MAX_WBITS`, `Zlib.Z_BEST_COMPRESSION`, `Zlib.ZLIB_VERSION`, ….
- **Every function is a message of `Zlib`**, under its name and with its
  parameters: `compress`, `decompress`, `crc32`, `adler32`, `crc32_combine`,
  `adler32_combine`, `compressobj` and `decompressobj`.
- **`compressobj` and `decompressobj` answer a `Compress` and a `Decompress`**,
  with `zlib`'s methods and, on `Decompress`, the attributes `eof`,
  `unused_data` and `unconsumed_tail`.
- **`Zlib.error` is the mirror of `zlib.error`**, under `Exception`.
- **`import zlib` is told where zlib is.** Every other import's sentence lists
  `Zlib`.
- **New ADR 125.**
- **Docs**: `README.md` (a *Zlib* section), `MIGRATION.md` (the import row, a
  `zlib` section and a `Zlib` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `zlib-type`: the injected `Zlib` class, its constants and functions, and the
  `Compress` and `Decompress` objects it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Zlib`, and `import zlib` names
  `Zlib`.

## Impact

- Code: `poop/types/zlib_.py`, `poop/transformers/zlib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_zlib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0125-*.md`.

## Out of scope

- **Messages on `bytes`.** `b"x".compress()` has no Python method behind it.
- **`gzip`**, which reads and writes files; it is its own change.
