# Design

The decision, its alternatives and its consequences are ADR 160
(`doc/adr/0160-sqlite3-is-an-injected-class-mirroring-the-sqlite3-module.md`).
This file keeps what is specific to the change.

## 1. `Sqlite3` is built like `Re`

`poop/types/sqlite3_.py` holds a `@final` class `Sqlite3(Object,
name="Sqlite3")` with a refusing `__new__`, its constants as class
attributes, its functions as `@staticmethod`s, and the types it answers as
class attributes. The `SQLITE_*` constants are read off the module in a loop
after the class. `poop/transformers/sqlite3_.py` holds the namespace and
sets a connection's default `text_factory` to the `str` alias a program
names.

## 2. The natives point back weakly

`connect` passes `factory=_NativeConnection`, a subclass holding a weak
reference to its POOP `Connection`, so a row factory handed a native cursor
can wrap it with its connection. Nothing holds a strong cycle between a POOP
value and its native, and a cursor walks its rows through a generator over
the native: a statement held in a cycle would stay busy in SQLite until the
collector ran, and `create_aggregate` would fail where Python's succeeds.

## 3. Crossing values

A parameter crosses through `to_python`, or `_faithful` for the bytes-likes;
an instance of a class with a registered adapter crosses as itself, so
SQLite calls the adapter. A column comes back through `to_poop`, which
passes a converter's POOP answer through. A plain row is a `Tuple`, a native
`sqlite3.Row` a `Row`, and a row factory's answer is kept as it is.

## 4. Blocks

Each callable is a closure that wraps its arguments with `to_poop` and hands
its answer back through the same crossing as a parameter; a SQL function's
answer must be a SQLite type. An aggregate class is driven by a native class
that builds one instance per group and forwards `step`, `finalize`, `value`
and `inverse`.

## 5. Failures

Every native call goes through `_answer`, which raises a `sqlite3.Error` as
its module mirror with `sqlite_errorcode` and `sqlite_errorname` attached,
the native `TypeError`, `ValueError` and `OverflowError` as their mirrors,
and lets a POOP exception through. `Row.at` and `Blob.at` / `at_put` word a
missing index as every POOP sequence does.
