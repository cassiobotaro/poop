# Proposal

## Why

A POOP program that reads or writes a property list, the settings format
of macOS and iOS, has no spelling for it, and `import plistlib` is refused
(ADR 9). The project owner asked for `plistlib` under the rules set for
`Math` (ADR 94) and `Json` (ADR 100): a property list crosses as POOP's own
values.

## What Changes

- **`Plistlib` is injected into every program**, beside the other injected
  classes, and has no instances: `Plistlib()` answers `Plistlib has no instances —
  send its functions to the class, as in Plistlib.loads(data)`.
- **What the module offers is reached through `Plistlib`**, under `plistlib`'s names
  and with its parameters, as ADR 234 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import plistlib` is told where plistlib is**: `import is forbidden — plistlib is
  already in scope as Plistlib, as in Plistlib.loads(data)`. Every other import's sentence
  lists `Plistlib`.
- **New ADR 234.**
- **Docs**: `README.md` (a *Plistlib* section), `MIGRATION.md` (the import row,
  a `plistlib` section and a `Plistlib` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `plistlib-type`: the injected `Plistlib` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Plistlib`, and `import plistlib` names
  `Plistlib`.

## Impact

- Code: `poop/types/plistlib_.py`, `poop/transformers/plistlib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_plistlib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0234-plistlib-is-an-injected-class-mirroring-the-plistlib-module.md`.

## Out of scope

- **`dict_type`.** It takes a Python class.
