# Proposal

## Why

A POOP program that reads or writes a `.xz` file, the format most source
archives ship in, has no spelling for it, and `import lzma` is refused
(ADR 9). The project owner asked for `lzma` under the rules set for `Math`
(ADR 94), `Gzip` (ADR 126) and `Bz2` (ADR 214): the module is an injected
class, its `open` answers the `File` that `Path.open` answers, and the disk is
reached with no sandbox (ADR 111).

## What Changes

- **`Lzma` is injected into every program**, beside the other injected
  classes, and has no instances: `Lzma()` answers `Lzma has no instances —
  send its functions to the class, as in Lzma.compress(b"data")`.
- **What the module offers is reached through `Lzma`**, under `lzma`'s names
  and with its parameters, as ADR 215 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import lzma` is told where lzma is**: `import is forbidden — lzma is
  already in scope as Lzma, as in Lzma.compress(b"data")`. Every other import's sentence
  lists `Lzma`.
- **New ADR 215.**
- **Docs**: `README.md` (a *Lzma* section), `MIGRATION.md` (the import row,
  a `lzma` section and a `Lzma` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `lzma-type`: the injected `Lzma` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Lzma`, and `import lzma` names
  `Lzma`.

## Impact

- Code: `poop/types/lzma_.py`, `poop/transformers/lzma_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_lzma.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0215-lzma-is-an-injected-class-mirroring-the-lzma-module.md`.

## Out of scope

- **`LZMAFile` as a class of its own.** `open` answers its instances as a
  `File`, as `Bz2.open` does for `BZ2File`.
