# Proposal

## Why

A POOP program that speaks its reader's language has no way to read a
translation catalog, and `import gettext` is refused (ADR 9). The project
owner asked for `gettext` under the rules set for `Math` (ADR 94). `install`
binds `_` into Python's builtins, which a POOP program cannot reach.

## What Changes

- **`Gettext` is injected into every program**, beside the other injected
  classes, and has no instances: `Gettext()` answers `Gettext has no instances —
  send its functions to the class, as in Gettext.translation("app", "locale")`.
- **What the module offers is reached through `Gettext`**, under `gettext`'s names
  and with its parameters, as ADR 237 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import gettext` is told where gettext is**: `import is forbidden — gettext is
  already in scope as Gettext, as in Gettext.translation("app", "locale")`. Every other import's sentence
  lists `Gettext`.
- **New ADR 237.**
- **Docs**: `README.md` (a *Gettext* section), `MIGRATION.md` (the import row,
  a `gettext` section and a `Gettext` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `gettext-type`: the injected `Gettext` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Gettext`, and `import gettext` names
  `Gettext`.

## Impact

- Code: `poop/types/gettext_.py`, `poop/transformers/gettext_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_gettext.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0237-gettext-is-an-injected-class-mirroring-part-of-the-gettext-module.md`.

## Out of scope

- **`install` and a catalog's `install`.** They bind `_` into Python's builtins.
- **`translation`'s `class_`.** It takes a Python class.
