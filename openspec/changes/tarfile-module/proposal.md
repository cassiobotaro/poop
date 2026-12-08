# Proposal

## Why

A POOP program that packs a tree into a `.tar.gz`, unpacks a release it
downloaded or lists what an archive holds has no spelling for it, and
`import tarfile` is refused (ADR 9). The project owner asked for `tarfile`
under the rules set for `Math` (ADR 94) and `Zipfile` (ADR 218): the module
is an injected class, the objects it answers are POOP types with Python's
methods, and the disk is reached with no sandbox (ADR 111). A `TarInfo` is
built and then filled in, so its fields are assigned as ADR 115 asks, and
`ZipInfo`'s, left read-only by ADR 218, follow.

## What Changes

- **`Tarfile` is injected into every program**, beside the other injected
  classes, and has no instances: `Tarfile()` answers `Tarfile has no instances —
  send its functions to the class, as in Tarfile.open("a.tar.gz")`.
- **What the module offers is reached through `Tarfile`**, under `tarfile`'s names
  and with its parameters, as ADR 219 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import tarfile` is told where tarfile is**: `import is forbidden — tarfile is
  already in scope as Tarfile, as in Tarfile.open("a.tar.gz")`. Every other import's sentence
  lists `Tarfile`.
- **A `ZipInfo`'s fields and a `ZipFile`'s `comment` are assigned as Python's
  are**, amending ADR 218, through the field `TarInfo` also uses.
- **New ADR 219**, amending ADR 218.
- **Docs**: `README.md` (a *Tarfile* section), `MIGRATION.md` (the import row,
  a `tarfile` section and a `Tarfile` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `tarfile-type`: the injected `Tarfile` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Tarfile`, and `import tarfile` names
  `Tarfile`.
- `zipfile-type`: a `ZipInfo`'s fields are assigned as Python's are.

## Impact

- Code: `poop/types/tarfile_.py`, `poop/types/_field.py`, `poop/types/zipfile_.py`, `poop/transformers/tarfile_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_tarfile.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0219-tarfile-is-an-injected-class-mirroring-the-tarfile-module.md`.

## Out of scope

- **`tarfile.main`.** The command line of `python -m tarfile`; POOP has no
  module to run.
- **`TarFile`'s `tarinfo`, `fileobject` and `extraction_filter` hooks.**
  They take Python classes a subclass supplies.
