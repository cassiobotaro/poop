# Proposal

## Why

A POOP program that reads its settings from an `.ini` file, or writes one, has
no spelling for it, and `import configparser` is refused (ADR 9). The project
owner asked for `configparser` under the rules set for `Math` (ADR 94) and
`Zipfile` (ADR 218): the module is an injected class, the objects it answers
are POOP types with Python's methods, and files are read with no sandbox
(ADR 111). Python reads a parser and a section with `[]`, which POOP spells
`at`, so the two are mappings with `Dict`'s spelling.

## What Changes

- **`Configparser` is injected into every program**, beside the other injected
  classes, and has no instances: `Configparser()` answers `Configparser has no instances —
  send its functions to the class, as in Configparser.ConfigParser()`.
- **What the module offers is reached through `Configparser`**, under `configparser`'s names
  and with its parameters, as ADR 220 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import configparser` is told where configparser is**: `import is forbidden — configparser is
  already in scope as Configparser, as in Configparser.ConfigParser()`. Every other import's sentence
  lists `Configparser`.
- **New ADR 220.**
- **Docs**: `README.md` (a *Configparser* section), `MIGRATION.md` (the import row,
  a `configparser` section and a `Configparser` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `configparser-type`: the injected `Configparser` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Configparser`, and `import configparser` names
  `Configparser`.

## Impact

- Code: `poop/types/configparser_.py`, `poop/transformers/configparser_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_configparser.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0220-configparser-is-an-injected-class-mirroring-the-configparser-module.md`.

## Out of scope

- **`converters` and `ConverterMapping`.** A converter adds a `get` message
  per name to the parser and its sections, at run time.
- **`Interpolation`'s hooks and `dict_type`.** They are what a Python
  subclass or class supplies.
