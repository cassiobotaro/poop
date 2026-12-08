# Proposal

## Why

A POOP program that asks for a password reads it with `"Password: ".input()`,
which echoes it, and `import getpass` is refused (ADR 9). The project owner
asked for the next batch of modules, `getpass` among them, under the rules set
for `Math` (ADR 94) and `Quopri` (ADR 232).

## What Changes

- **`Getpass` is injected into every program**, beside the other injected
  classes, and has no instances: `Getpass()` answers `Getpass has no instances —
  send its functions to the class, as in Getpass.getuser()`.
- **What the module offers is reached through `Getpass`**, under `getpass`'s
  names and with its parameters, as ADR 272 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import getpass` is told where getpass is**: `import is forbidden — getpass
  is already in scope as Getpass, as in Getpass.getuser()`. Every other
  import's sentence lists `Getpass`.
- **New ADR 272.**
- **Docs**: `README.md` (a *Getpass* section), `MIGRATION.md` (the import row,
  a `getpass` section and a `Getpass` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `getpass-type`: the injected `Getpass` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Getpass`, and `import getpass`
  names `Getpass`.

## Impact

- Code: `poop/types/getpass_.py`, `poop/transformers/getpass_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_getpass.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0272-getpass-is-an-injected-class-mirroring-the-getpass-module.md`.

## Out of scope

- **Nothing of `getpass.__all__`.** Every name is mirrored.
- **`warnings`**: `GetPassWarning` is a class a program can name, not a warning
  it can filter.
