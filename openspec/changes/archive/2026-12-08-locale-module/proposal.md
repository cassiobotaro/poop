# Proposal

## Why

A POOP program that formats numbers or money as its reader writes them,
or sorts words in their language's order, has no spelling for it, and
`import locale` is refused (ADR 9). The project owner asked for `locale`
under the rules set for `Math` (ADR 94).

## What Changes

- **`Locale` is injected into every program**, beside the other injected
  classes, and has no instances: `Locale()` answers `Locale has no instances —
  send its functions to the class, as in Locale.setlocale(Locale.LC_ALL, "")`.
- **What the module offers is reached through `Locale`**, under `locale`'s names
  and with its parameters, as ADR 236 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import locale` is told where locale is**: `import is forbidden — locale is
  already in scope as Locale, as in Locale.setlocale(Locale.LC_ALL, "")`. Every other import's sentence
  lists `Locale`.
- **New ADR 236.**
- **Docs**: `README.md` (a *Locale* section), `MIGRATION.md` (the import row,
  a `locale` section and a `Locale` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `locale-type`: the injected `Locale` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Locale`, and `import locale` names
  `Locale`.

## Impact

- Code: `poop/types/locale_.py`, `poop/transformers/locale_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_locale.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0236-locale-is-an-injected-class-mirroring-the-locale-module.md`.

## Out of scope

- **Nothing of `locale.__all__`.** Every name is mirrored.
