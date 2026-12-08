# Proposal

## Why

A POOP program that reads or writes Zstandard data, the format Python 3.14
added to the standard library as `compression.zstd`, has no spelling for it,
and `import compression.zstd` is refused (ADR 9). The project owner asked for
it in the batch that follows the network modules, under the rules set for
`Math` (ADR 94), `Bz2` (ADR 214) and `Lzma` (ADR 215): the module is an
injected class, its `open` answers the `File` that `Path.open` answers, and the
disk is reached with no sandbox (ADR 111).

## What Changes

- **`Zstd` is injected into every program**, beside the other injected
  classes, and has no instances: `Zstd()` answers `Zstd has no instances —
  send its functions to the class, as in Zstd.compress(b"data")`.
- **What the module offers is reached through `Zstd`**, under
  `compression.zstd`'s names and with its parameters, as ADR 262 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import compression.zstd` is told where it is**: `import is forbidden —
  compression.zstd is already in scope as Zstd, as in Zstd.compress(b"data")`,
  for `from compression import zstd` too. The rest of `compression` keeps the
  general sentence, which lists `Zstd`.
- **New ADR 262.**
- **Docs**: `README.md` (a *Zstd* section), `MIGRATION.md` (the import row,
  a `compression.zstd` section and a `Zstd` reference), `AGENTS.md` (the
  injected names).

## Capabilities

### New Capabilities
- `zstd-type`: the injected `Zstd` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Zstd`, and an import of
  `compression.zstd` names `Zstd`.

## Impact

- Code: `poop/types/zstd_.py`, `poop/transformers/zstd_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_zstd.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0262-zstd-is-an-injected-class-mirroring-the-compression-zstd-module.md`.

## Out of scope

- **`ZstdFile` as a class of its own.** `open` answers its instances as a
  `File`, as `Lzma.open` does for `LZMAFile`.
- **The other modules of `compression`** (`gzip`, `bz2`, `lzma`, `zlib`),
  which re-export modules POOP already mirrors under their own names.
