# Proposal

## Why

A POOP program that keeps a small key-value store on disk has `Sqlite3`,
but not `dbm`, the module that stores bytes under keys with no SQL, and
`import dbm` is refused (ADR 9). The project owner asked for `dbm` under the
rules set for `Math` (ADR 94) and `Sqlite3` (ADR 160): a database is a POOP
type read and written with `Dict`'s spelling, and the disk is reached with no
sandbox (ADR 111).

## What Changes

- **`Dbm` is injected into every program**, beside the other injected
  classes, and has no instances: `Dbm()` answers `Dbm has no instances —
  send its functions to the class, as in Dbm.open("cache", "c")`.
- **What the module offers is reached through `Dbm`**, under `dbm`'s names
  and with its parameters, as ADR 235 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import dbm` is told where dbm is**: `import is forbidden — dbm is
  already in scope as Dbm, as in Dbm.open("cache", "c")`. Every other import's sentence
  lists `Dbm`.
- **New ADR 235.**
- **Docs**: `README.md` (a *Dbm* section), `MIGRATION.md` (the import row,
  a `dbm` section and a `Dbm` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `dbm-type`: the injected `Dbm` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Dbm`, and `import dbm` names
  `Dbm`.

## Impact

- Code: `poop/types/dbm_.py`, `poop/transformers/dbm_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_dbm.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0235-dbm-is-an-injected-class-mirroring-the-dbm-module.md`.

## Out of scope

- **`dbm.sqlite3`, `dbm.gnu`, `dbm.ndbm` and `dbm.dumb`.** They are the backends `open` chooses among, and each one's own messages (`firstkey`, `reorganize`) are left with them.
