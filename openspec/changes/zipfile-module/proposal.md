# Proposal

## Why

A POOP program that packs files into a `.zip`, reads one it downloaded or
lists what an archive holds has no spelling for it, and `import zipfile` is
refused (ADR 9). The project owner asked for `zipfile` under the rules set for
`Math` (ADR 94) and `Sqlite3` (ADR 160): the module is an injected class, the
objects it answers are POOP types with Python's methods, and the disk is
reached with no sandbox (ADR 111).

## What Changes

- **`Zipfile` is injected into every program**, beside the other injected
  classes, and has no instances: `Zipfile()` answers `Zipfile has no instances —
  send its functions to the class, as in Zipfile.ZipFile("a.zip")`.
- **What the module offers is reached through `Zipfile`**, under `zipfile`'s names
  and with its parameters, as ADR 218 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import zipfile` is told where zipfile is**: `import is forbidden — zipfile is
  already in scope as Zipfile, as in Zipfile.ZipFile("a.zip")`. Every other import's sentence
  lists `Zipfile`.
- **New ADR 218.**
- **Docs**: `README.md` (a *Zipfile* section), `MIGRATION.md` (the import row,
  a `zipfile` section and a `Zipfile` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `zipfile-type`: the injected `Zipfile` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Zipfile`, and `import zipfile` names
  `Zipfile`.

## Impact

- Code: `poop/types/zipfile_.py`, `poop/transformers/zipfile_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_zipfile.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0218-zipfile-is-an-injected-class-mirroring-the-zipfile-module.md`.

## Out of scope

- **`PyZipFile`.** It compiles Python modules into an archive.
- **`zipfile.Path`.** A second path type over an archive; `ZipFile`'s
  messages read and write the same members.
- **Assigning a `ZipInfo`'s fields or a `ZipFile`'s `comment`.** POOP has no
  attribute a program assigns on a library value.
