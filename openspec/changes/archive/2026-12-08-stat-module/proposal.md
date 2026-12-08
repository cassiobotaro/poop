# Proposal

## Why

A POOP program reads a file's mode from `Path(...).stat().st_mode`, but has
no way to name the bits in it: `stat`, the module that holds `S_ISDIR`,
`S_IRWXU` and `filemode`, is refused by `import stat` (ADR 9). The project
owner asked for `stat` under the rules set for `Math` (ADR 94).

## What Changes

- **`Stat` is injected into every program**, beside the other injected
  classes, and has no instances: `Stat()` answers `Stat has no instances —
  send its functions to the class, as in Stat.filemode(Path("a.txt").stat().st_mode)`.
- **Every public name of `stat` is reached through `Stat`**: its constants are
  `Int` attributes of the class, and `S_IMODE`, `S_IFMT`, the ten `S_IS*` tests
  and `filemode` are messages, as ADR 267 lists.
- **A wrong mode is refused in POOP's words**, naming the message.
- **`import stat` is told where stat is**: `import is forbidden — stat is
  already in scope as Stat, as in Stat.filemode(Path("a.txt").stat().st_mode)`.
  Every other import's sentence lists `Stat`.
- **New ADR 267.**
- **Docs**: `README.md` (a *Stat* section), `MIGRATION.md` (the import row,
  a `stat` section and a `Stat` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `stat-type`: the injected `Stat` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Stat`, and `import stat` names
  `Stat`.

## Impact

- Code: `poop/types/stat_.py`, `poop/transformers/stat_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_stat.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0267-stat-is-an-injected-class-mirroring-the-stat-module.md`.

## Out of scope

- **Nothing of the `stat` module.** Every public name is mirrored.
