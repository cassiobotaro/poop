# Proposal

## Why

A POOP program that builds a CSV in memory, captures what it prints or
reads bytes it holds as text has no spelling for it, and `import io` is
refused (ADR 9). The project owner asked for `io` under the rules set for
`Math` (ADR 94). A stream in memory is a `File`, so it goes wherever a `File`
goes; `open` stays banned, and a file on disk is opened by `Path` (ADR 111).

## What Changes

- **`Io` is injected into every program**, beside the other injected
  classes, and has no instances: `Io()` answers `Io has no instances —
  send its functions to the class, as in Io.StringIO()`.
- **What the module offers is reached through `Io`**, under `io`'s names
  and with its parameters, as ADR 230 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import io` is told where io is**: `import is forbidden — io is
  already in scope as Io, as in Io.StringIO()`. Every other import's sentence
  lists `Io`.
- **New ADR 230.**
- **Docs**: `README.md` (a *Io* section), `MIGRATION.md` (the import row,
  a `io` section and a `Io` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `io-type`: the injected `Io` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Io`, and `import io` names
  `Io`.

## Impact

- Code: `poop/types/io_.py`, `poop/transformers/io_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`, `poop/types/file.py` (no longer final).
- Tests: `tests/test_types/test_io.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0230-io-is-an-injected-class-mirroring-part-of-the-io-module.md`.

## Out of scope

- **`open`, `open_code`, `FileIO` and the buffered classes.** They open a file by its name, which only `Path` does.
- **`IOBase`, `RawIOBase`, `BufferedIOBase`, `TextIOBase`, `Reader`, `Writer` and `IncrementalNewlineDecoder`.** They are what a Python class builds on.
