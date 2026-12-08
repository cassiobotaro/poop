# Proposal

## Why

A POOP program that needs a scratch file or directory, for a test, a download
or an archive it unpacks, picks a name by hand and removes it by hand, and
`import tempfile` is refused (ADR 9). The project owner asked for `tempfile`
under the rules set for `Math` (ADR 94) and `Gzip` (ADR 126): the module is
an injected class, a file it opens is the `File` that `Path.open` answers, and
the disk is reached with no sandbox (ADR 111).

## What Changes

- **`Tempfile` is injected into every program**, beside the other injected
  classes, and has no instances: `Tempfile()` answers `Tempfile has no instances —
  send its functions to the class, as in Tempfile.TemporaryFile()`.
- **What the module offers is reached through `Tempfile`**, under `tempfile`'s names
  and with its parameters, as ADR 216 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import tempfile` is told where tempfile is**: `import is forbidden — tempfile is
  already in scope as Tempfile, as in Tempfile.TemporaryFile()`. Every other import's sentence
  lists `Tempfile`.
- **New ADR 216.**
- **Docs**: `README.md` (a *Tempfile* section), `MIGRATION.md` (the import row,
  a `tempfile` section and a `Tempfile` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `tempfile-type`: the injected `Tempfile` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Tempfile`, and `import tempfile` names
  `Tempfile`.

## Impact

- Code: `poop/types/tempfile_.py`, `poop/transformers/tempfile_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_tempfile.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0216-tempfile-is-an-injected-class-mirroring-the-tempfile-module.md`.

## Out of scope

- **`mkstemp`.** It answers an operating-system file descriptor, which no POOP
  message reads or closes.
- **`tempdir`.** The module's setting that `gettempdir` reads.
