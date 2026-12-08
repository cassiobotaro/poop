# Proposal

## Why

A program that keeps its data in SQLite cannot be ported to POOP:
`import sqlite3` is refused (ADR 9). ADR 111 gave POOP the disk through
`Path`, with no sandbox, so a database file is within reach.

The project owner asked for Python's `sqlite3` module under the rules set for
`Math` (ADR 94) and ADR 115: the module is an injected class with its
constants as attributes, a message lives on a POOP type only when Python has
a method of that type behind it, and Python's attributes are attributes.

## What Changes

- **`Sqlite3` is injected into every program**, beside the other injected
  classes, and has no instances.
- **Its constants are attributes** (`apilevel`, `sqlite_version`,
  `PARSE_DECLTYPES`, every `SQLITE_*`), and its functions are messages
  (`connect`, `complete_statement`, `register_adapter`, `register_converter`,
  `enable_callback_tracebacks`, the DB-API constructors).
- **`Connection`, `Cursor`, `Row` and `Blob` are POOP types** with every
  method Python's have; their data attributes are attributes, read-only
  where Python's are.
- **Rows and values come back as POOP values**; parameters cross as their
  natives.
- **A block stands wherever `sqlite3` takes a callable**: SQL functions,
  collations, the authorizer, the progress handler, the trace callback, row
  and text factories, adapters and converters. Aggregates and window
  functions take a program's class.
- **`With` commits or rolls back a connection**, and closes a blob.
- **The ten exceptions are module mirrors**, on `Sqlite3` and on a
  connection.
- **`import sqlite3` names `Sqlite3`.**
- **New ADR 160.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `sqlite3-type`: the injected `Sqlite3` class and the objects it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Sqlite3`, and `import sqlite3`
  names `Sqlite3`.

## Impact

- Code: `poop/types/sqlite3_.py`, `poop/transformers/sqlite3_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_sqlite3.py`, and the sweeps in
  `test_no_python_wording.py`, `test_iterator_protocol.py`,
  `test_python_attributes.py`, `test_namespace.py`, `test_no_import.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0160-*.md`.

## Out of scope

- **`load_extension` and `enable_load_extension`.** They load native code
  into the interpreter.
- **`connect`'s `factory` and `PrepareProtocol`.** They take a native
  subclass or `__conform__`, which a program cannot write.
