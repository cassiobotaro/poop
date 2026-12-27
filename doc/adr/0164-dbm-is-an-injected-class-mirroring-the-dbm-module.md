# 164. Dbm is an injected class mirroring the dbm module

Date: 2026-12-08

## Status

Accepted

Amended by [341. What Python walks is walked in POOP too](0341-what-python-walks-is-walked-in-poop-too.md)

## Context

A POOP program that keeps a small store of values under keys on disk has `Sqlite3` (ADR 136), which asks for SQL, but not `dbm`, and `import dbm` is refused (ADR 9).

The project owner asked for `dbm` under the rules set for `Math` (ADR 94). `dbm.__all__` holds `open`, `whichdb` and `error`. `open` chooses a backend, `dbm.sqlite3` by default since Python 3.13, and answers that backend's database: a mapping of `bytes` to `bytes`, read and written with `[]`, which POOP spells `at` and `at_put`. `dbm.error` is a tuple of `dbm`'s own class and `OSError`, and each backend raises its own error class, an `OSError`.

## Decision

`Dbm` is injected into every program beside the other injected classes. It has no instances. It is built as `Sqlite3` is.

- `open(file, flag, mode)` takes a `str` or a `Path` and answers a `Database`, a POOP type with `Dict`'s spelling: `at`, `at_put`, `includes`, `keys`, `values`, `items` and `len`, with `get`, `setdefault`, `pop`, `popitem` and `clear` as a Python database answers them, and `close`. `del db[key]` is `db.pop(key)`, as it is on a `Dict`. A `Database` is a context manager for `With`, which closes it.
- A key or a value is a `str` or a `bytes`; a `str` is stored as its UTF-8 bytes, and every value is read back as a `bytes`, as in Python.
- `whichdb(filename)` answers a `str` naming the backend, `""`, or `None`.
- `error` mirrors `dbm`'s own class, under `Exception`. A backend's failure, such as `attempt to write a readonly database`, is raised as `Dbm.error` too, so one handler catches what Python's tuple catches. Any other failure on the disk is worded as `Path`'s are.
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111).

Left out: the backends' modules, `dbm.sqlite3`, `dbm.gnu`, `dbm.ndbm` and `dbm.dumb`, and each backend's own messages, such as `firstkey` or `reorganize`.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `db.at(5)` answers `#at's key must be a str or bytes, got an int`. A missing key is `Database has no key b'x'`, as a `Dict` words it.

## Consequences

- `import dbm` is answered with `import is forbidden — dbm is already in scope as Dbm, as in Dbm.open("cache", "c")`. The general sentence lists `Dbm` among the injected names.
- A program's own class named `Dbm` is refused as a shadow of an injected name.
- `Dbm.error` is one class where Python's `dbm.error` is a tuple: a handler for `OSError` does not catch a backend's failure, which arrives as `Dbm.error`.
- `tests/test_types/test_dbm.py` holds `Dbm` to `dbm.__all__`: a name a later Python adds fails it until `Dbm` answers it.
