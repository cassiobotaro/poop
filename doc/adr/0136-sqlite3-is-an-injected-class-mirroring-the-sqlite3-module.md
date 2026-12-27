# 136. Sqlite3 is an injected class mirroring the sqlite3 module

Date: 2026-12-08

## Status

Accepted

Amended by [341. What Python walks is walked in POOP too](0341-what-python-walks-is-walked-in-poop-too.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. ADR 111 gave POOP the disk through `Path`, with no sandbox, as Python has it, and ADR 114 made what is an attribute in Python an attribute in POOP. A program that keeps its data in SQLite cannot be ported: `import sqlite3` is refused (ADR 9).

The project owner asked for `sqlite3` under the rules set for `Math`: the module is a class with its constants as attributes, a message lives on a POOP type only when Python has a method of that type behind it, and Python's attributes are attributes. Python's `str` has no `connect`, so the functions live on `Sqlite3` alone. Unlike the modules mirrored before it, `sqlite3` answers objects that carry state across calls (a connection, a cursor, a row, a blob) and calls back into the program (SQL functions, aggregates, collations, row factories, authorizers).

## Decision

`Sqlite3` is injected into every program beside the other injected classes. It has no instances.

- **Constants are attributes**: `apilevel`, `paramstyle`, `threadsafety`, `sqlite_version`, `sqlite_version_info`, `PARSE_COLNAMES`, `PARSE_DECLTYPES`, `LEGACY_TRANSACTION_CONTROL` and every `SQLITE_*` constant of the module, read off it so a SQLite that adds one is mirrored with no edit.
- **Functions are messages of the class**, under their names and with their parameters: `connect`, `complete_statement`, `enable_callback_tracebacks`, `register_adapter`, `register_converter`, `DateFromTicks`, `TimeFromTicks` and `TimestampFromTicks`. `Date`, `Time`, `Timestamp` and `Binary` are POOP's `Date`, `Time`, `DateTime` and `memoryview`.
- **`Connection`, `Cursor`, `Row` and `Blob` are POOP types** answering every method Python's have, under the same names. Their data attributes are attributes, read-only where Python's are (`in_transaction`, `total_changes`, `description`, `lastrowid`, `rowcount`) and assignable where Python assigns them (`row_factory`, `text_factory`, `isolation_level`, `autocommit`, `arraysize`). A program cannot construct a connection, a cursor or a blob: `Sqlite3.connect`, `conn.cursor()` and `conn.blobopen(…)` answer them. `Sqlite3.Row(cursor, values)` builds a row, as in Python.
- **Values cross in both directions.** A parameter is handed to SQLite as the native it wraps; a column comes back as a POOP value. A plain row is a `tuple`, a cursor is its own iterator and so answers every collection message, `row.at("name")` reads a column by name, and `blob.at(i)`, `blob.at_put(i, n)` and `blob.slice(…)` stand for indexing, as on every POOP value.
- **A block stands wherever `sqlite3` takes a callable**: `create_function`, `create_collation`, `set_authorizer`, `set_progress_handler`, `set_trace_callback`, a row factory, a text factory, `backup`'s `progress`, `register_adapter` and `register_converter`. It is handed POOP values, and what it answers is handed back to SQLite as its native. `create_aggregate` and `create_window_function` take a program's class, whose instances answer `step` and `finalize` (and `value` and `inverse`), as in Python.
- **`With` commits a connection** when the body succeeds and rolls it back when it fails, and leaves it open, as Python's `with conn:` does. It closes a blob.
- **A database file is opened as `Path` reaches the disk**: nothing confines it (ADR 111). `":memory:"` and URIs work as in Python.
- **Errors**: `sqlite3`'s ten exceptions are module mirrors in Python's hierarchy, reached as `Sqlite3.Error`, `Sqlite3.IntegrityError`, … and on a connection (`conn.Error`), as in Python. A caught one answers `sqlite_errorcode` and `sqlite_errorname`. SQLite's sentences name nothing POOP forbids and pass through unchanged (ADR 38); a wrong kind of argument is refused in POOP's words (`#connect's database must be a str, a bytes or a path, got an int`).

Left out:

- **`enable_load_extension` and `load_extension`.** An extension is native code SQLite loads into the interpreter process, outside everything POOP holds a program to: it could do anything the language refuses, with no message in between.
- **`connect`'s `factory` and `PrepareProtocol`.** The first takes a subclass of the native connection, which a program cannot name; the second is the protocol of `__conform__`, a name POOP does not let a program define. `register_adapter` covers adaptation.

## Consequences

- `import sqlite3` is answered with `import is forbidden — sqlite3 is already in scope as Sqlite3, as in Sqlite3.connect(":memory:")`. The general sentence lists `Sqlite3`.
- A program's own class named `Sqlite3` is refused as a shadow of an injected name.
- A POOP program can create, read, change and delete database files anywhere the process can, as a Python program can.
- `register_adapter` and `register_converter` change process-wide tables, as in Python: one program's registration is seen by every connection after it in the same process.
- `tests/test_types/test_sqlite3.py` holds `Sqlite3` to `dir(sqlite3)`: a public name a later Python adds fails it until `Sqlite3` answers it or the test lists it as left out.
