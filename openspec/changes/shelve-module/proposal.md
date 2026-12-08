# Proposal

## Why

A POOP program that keeps a dictionary of objects on disk has `Dbm`, whose
values are bytes, and `import shelve` is refused (ADR 9). The project owner
asked for `shelve` under the rules set for `Math` (ADR 94), with the
restriction chosen for `Pickle` (ADR 239), since a shelf reads its values with
`pickle`.

## What Changes

- **`Shelve` is injected into every program**, beside the other injected
  classes, and has no instances: `Shelve()` answers `Shelve has no instances —
  send its functions to the class, as in Shelve.open("cache")`.
- **What the module offers is reached through `Shelve`**, under `shelve`'s names
  and with its parameters, as ADR 240 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import shelve` is told where shelve is**: `import is forbidden — shelve is
  already in scope as Shelve, as in Shelve.open("cache")`. Every other import's sentence
  lists `Shelve`.
- **New ADR 240.**
- **Docs**: `README.md` (a *Shelve* section), `MIGRATION.md` (the import row,
  a `shelve` section and a `Shelve` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `shelve-type`: the injected `Shelve` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Shelve`, and `import shelve` names
  `Shelve`.

## Impact

- Code: `poop/types/shelve_.py`, `poop/transformers/shelve_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_shelve.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0240-shelve-is-an-injected-class-mirroring-part-of-the-shelve-module.md`.

## Out of scope

- **`Shelf`'s constructor over a mapping, `BsdDbShelf` and `DbfilenameShelf`.** No POOP mapping holds bytes for a shelf, `BsdDbShelf` needs a database no stdlib backend gives, and `DbfilenameShelf` is `open` again.
- **`serializer` and `deserializer`.** They would replace the restricted reader of ADR 239.
