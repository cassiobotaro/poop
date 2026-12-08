# Proposal

## Why

A POOP program that serves files through `Http.server`, attaches a file to an
`Email` or sorts a folder by kind has to tell a file's type from its name, and
`import mimetypes` is refused (ADR 9). The project owner asked for
`mimetypes` under the rules set for `Math` (ADR 94): the module is an
injected class, and a message lives on a POOP type only when Python has a
method of that type behind it. Python's `str` and `Path` have no
`guess_type`, so the functions live on `Mimetypes` alone.

## What Changes

- **`Mimetypes` is injected into every program**, beside the other injected
  classes, and has no instances: `Mimetypes()` answers `Mimetypes has no instances —
  send its functions to the class, as in Mimetypes.guess_type("page.html")`.
- **What the module offers is reached through `Mimetypes`**, under `mimetypes`'s names
  and with its parameters, as ADR 213 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import mimetypes` is told where mimetypes is**: `import is forbidden — mimetypes is
  already in scope as Mimetypes, as in Mimetypes.guess_type("page.html")`. Every other import's sentence
  lists `Mimetypes`.
- **New ADR 213.**
- **Docs**: `README.md` (a *Mimetypes* section), `MIGRATION.md` (the import row,
  a `mimetypes` section and a `Mimetypes` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `mimetypes-type`: the injected `Mimetypes` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Mimetypes`, and `import mimetypes` names
  `Mimetypes`.

## Impact

- Code: `poop/types/mimetypes_.py`, `poop/transformers/mimetypes_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_mimetypes.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0213-mimetypes-is-an-injected-class-mirroring-the-mimetypes-module.md`.

## Out of scope

- **The `MimeTypes` class.** A table of a program's own; the module's
  functions work on the one table the module keeps, which `add_type` and
  `init` change.
- **`types_map`, `common_types`, `encodings_map`, `suffix_map`, `knownfiles`
  and `inited`.** The module's state, which the functions read and change.
