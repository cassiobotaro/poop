# Proposal

## Why

A POOP program that copies a tree, removes a directory with what it holds,
packs a folder into an archive or finds a program on the `PATH` has only
`Path`'s file-by-file messages, and `import shutil` is refused (ADR 9). The
project owner asked for `shutil` under the rules set for `Math` (ADR 94) and
`Path` (ADR 111): the module is an injected class, a path is a `str` or a
`Path`, and the disk is reached with no sandbox.

## What Changes

- **`Shutil` is injected into every program**, beside the other injected
  classes, and has no instances: `Shutil()` answers `Shutil has no instances —
  send its functions to the class, as in Shutil.copy("a.txt", "b.txt")`.
- **What the module offers is reached through `Shutil`**, under `shutil`'s names
  and with its parameters, as ADR 217 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import shutil` is told where shutil is**: `import is forbidden — shutil is
  already in scope as Shutil, as in Shutil.copy("a.txt", "b.txt")`. Every other import's sentence
  lists `Shutil`.
- **New ADR 217.**
- **Docs**: `README.md` (a *Shutil* section), `MIGRATION.md` (the import row,
  a `shutil` section and a `Shutil` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `shutil-type`: the injected `Shutil` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Shutil`, and `import shutil` names
  `Shutil`.

## Impact

- Code: `poop/types/shutil_.py`, `poop/transformers/shutil_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_shutil.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0217-shutil-is-an-injected-class-mirroring-the-shutil-module.md`.

## Out of scope

- **`register_archive_format`, `unregister_archive_format`,
  `register_unpack_format` and `unregister_unpack_format`.** They hand `shutil`
  a function of the program's own to keep for the process.
- **`rmtree`'s `onerror`, `onexc` and `dir_fd`, `chown`'s `dir_fd`, and
  `make_archive`'s `logger`.** The first two hand a block a native function
  and a traceback; a descriptor is an `int` no POOP message reads.
