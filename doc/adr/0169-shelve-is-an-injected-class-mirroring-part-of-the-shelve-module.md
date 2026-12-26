# 169. Shelve is an injected class mirroring part of the shelve module

Date: 2026-12-08

## Status

Accepted

Amended by [217. Pickle loads any global Python's pickle loads](0217-pickle-loads-any-global-python-s-pickle-loads.md)

Amended by [337. What Python counts as a dict, a path or a base counts as one](0337-what-python-counts-as-a-dict-a-path-or-a-base-counts-as-one.md)

## Context

A POOP program that keeps a dictionary of objects on disk has `Dbm` (ADR 164), whose keys and values are bytes, so every value is encoded by hand. `import shelve` is refused (ADR 9).

A shelf is a `dbm` database whose values are written by `pickle.dumps` and read by `pickle.loads`, so it reads back whatever the stored bytes name. ADR 168 holds `Pickle` to POOP's values and the program's own classes; a shelf that read with Python's `pickle` would reopen what that decision closed.

`shelve.__all__` holds `open`, `Shelf`, its subclasses `BsdDbShelf` and `DbfilenameShelf`, and `ShelveError`. Since Python 3.15, `open` and `Shelf` take a `serializer` and a `deserializer` in place of `pickle`'s.

The project owner chose the same restriction for `shelve` as for `pickle`.

## Decision

`Shelve` is injected into every program beside the other injected classes. It has no instances.

- `open(filename, flag="c", protocol=None, writeback=False)` opens the database as `shelve.open` does, with `serializer` and `deserializer` set to `Pickle`'s restricted writer and reader (ADR 168). `filename` is a `str` or a `Path`. The disk is reached with no sandbox (ADR 111).
- It answers a `Shelf`, a POOP type with no constructor, read and written with `Dict`'s spelling, as `Dbm`'s `Database` is: `at`, `at_put`, `includes`, `get`, `setdefault`, `pop`, `popitem`, `keys`, `values`, `items`, `len` and `clear`, and `sync` and `close`. It is a context manager for `With`, which closes it.
- A key is a `str`. A value is anything `Pickle.dumps` writes, and what is read back is a POOP value; with `writeback`, a value changed in place is written back by `sync` or `close`, as in Python.
- `ShelveError` is a mirror under `Exception`, and `Shelf` is reachable as `Shelve.Shelf`.

A missing key is a `KeyError` in POOP's words, `Shelf has no key 'z'`, and an empty shelf's `popitem` is refused as `Dict`'s is. A closed shelf keeps Python's sentence, `invalid operation on closed shelf`, as a `ValueError`. A failure of the database is raised as `Dbm.error`, through `Dbm`'s handler. A value `Pickle` refuses to write or read is refused with `Pickle.PicklingError` or `Pickle.UnpicklingError`.

Left out: `Shelf`'s constructor over a mapping, since no POOP mapping stores a shelf's bytes; `BsdDbShelf`, which needs a database with a cursor that no stdlib backend gives; `DbfilenameShelf`, which is `open` again; and `serializer` and `deserializer`, which would replace the restricted reader.

A wrong kind is refused in POOP's words, naming the message, as ADR 38 asks: `db.at(1)` answers `#at's key must be a str, got an int`.

## Consequences

- `import shelve` is answered with `import is forbidden — shelve is already in scope as Shelve, as in Shelve.open("cache")`. The general sentence lists `Shelve` among the injected names.
- A program's own class named `Shelve` is refused as a shadow of an injected name.
- A shelf Python wrote with builtins' values opens in POOP; one holding any other class is refused when that key is read, not when the shelf opens.
- `tests/test_types/test_shelve.py` holds `Shelve` to `shelve.__all__` less `BsdDbShelf` and `DbfilenameShelf`: a name a later Python adds fails it until `Shelve` answers it.
