# Proposal

## Why

A POOP program can name an error code only by its number, and `import errno`
is refused (ADR 9). The project owner asked for `errno` under the rules set
for `Math` (ADR 94).

## What Changes

- **`Errno` is injected into every program**, beside the other injected
  classes, and has no instances: `Errno()` answers `Errno has no instances —
  read its codes from the class, as in Errno.ENOENT`.
- **Every code is an `Int` attribute** of the class, read from the host's
  `errno`, and `errorcode` is a `Dict` from each code to its name.
- **`import errno` is told where errno is**: `import is forbidden — errno is
  already in scope as Errno, as in Errno.ENOENT`. Every other import's
  sentence lists `Errno`.
- **New ADR 268.**
- **Docs**: `README.md` (an *Errno* section), `MIGRATION.md` (the import row,
  an `errno` section and an `Errno` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `errno-type`: the injected `Errno` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Errno`, and `import errno` names
  `Errno`.

## Impact

- Code: `poop/types/errno_.py`, `poop/transformers/errno_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_errno.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0268-errno-is-an-injected-class-mirroring-the-errno-module.md`.

## Out of scope

- **A caught `OSError`'s `errno`.** It stays refused (ADR 33); reaching it is
  its own decision.
