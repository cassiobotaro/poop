# Proposal

## Why

A POOP program that reads or writes a `.bz2` file, or packs data tighter than
`Zlib` and `Gzip` do, has no spelling for it, and `import bz2` is refused
(ADR 9). The project owner asked for `bz2` under the rules set for `Math`
(ADR 94) and `Gzip` (ADR 126): the module is an injected class, its `open`
answers the `File` that `Path.open` answers, and the disk is reached with no
sandbox (ADR 111).

## What Changes

- **`Bz2` is injected into every program**, beside the other injected
  classes, and has no instances: `Bz2()` answers `Bz2 has no instances —
  send its functions to the class, as in Bz2.compress(b"data")`.
- **What the module offers is reached through `Bz2`**, under `bz2`'s names
  and with its parameters, as ADR 214 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import bz2` is told where bz2 is**: `import is forbidden — bz2 is
  already in scope as Bz2, as in Bz2.compress(b"data")`. Every other import's sentence
  lists `Bz2`.
- **New ADR 214.**
- **Docs**: `README.md` (a *Bz2* section), `MIGRATION.md` (the import row,
  a `bz2` section and a `Bz2` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `bz2-type`: the injected `Bz2` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Bz2`, and `import bz2` names
  `Bz2`.

## Impact

- Code: `poop/types/bz2_.py`, `poop/transformers/bz2_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_bz2.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0214-bz2-is-an-injected-class-mirroring-the-bz2-module.md`.

## Out of scope

- **`BZ2File` as a class of its own.** `open` answers its instances as a
  `File`, as `Gzip.open` does for `GzipFile`.
