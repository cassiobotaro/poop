"""`Sqlite3`, the injected class that mirrors Python's `sqlite3` module.

Built as `Re` is
(`doc/adr/0136-sqlite3-is-an-injected-class-mirroring-the-sqlite3-module.md`):
its constants are attributes, its functions are messages of the class, and
what they answer is POOP's. `Connection`, `Cursor`, `Row` and `Blob` answer
the methods Python's have, and Python's attributes are attributes (ADR 114).
A database on the disk is opened as `Path` reaches the disk (ADR 111): nothing
confines it.

Values cross in both directions: a parameter is handed to SQLite as the
native it wraps, and a column comes back as a POOP value. A block stands
wherever `sqlite3` takes a callable — a SQL function, a collation, a row
factory, an authorizer — and is handed POOP values.
"""

import builtins
import sqlite3
import weakref
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._alias import unalias
from poop.types._argument import a_block, an_int, bytes_like
from poop.types._at import indexing
from poop.types._bridge import to_poop, to_python
from poop.types._conversion import seconds_of
from poop.types._iterable_mixin import _IterableMixin
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._steps import Steps
from poop.types._taken import positions
from poop.types._unequal import programs_own, unequal
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.datetime_ import Date, DateTime, Time
from poop.types.default_dict import DefaultDict
from poop.types.exceptions import PoopExcMeta, module_mirror
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import entries_of
from poop.types.memory_view import MemoryView
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.slice import _resolve_py_slice
from poop.types.string import Str
from poop.types.tuple import Tuple
lazy from poop.types.dict import Dict

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types._index import Index
    from poop.types.float import Float
    from poop.types.none import NoneClass
    from poop.types.slice import Slice

    type Flag = Boolean | NoneClass | None


# `sqlite3`'s exceptions, reached as `Sqlite3.Error` and on a connection as
# `conn.Error`, as in Python; kept out of the builtin table, which every
# program's namespace is built from.
Warning = module_mirror(sqlite3.Warning, "Exception")  # noqa: A001 — sqlite3's own name
Error = module_mirror(sqlite3.Error, "Exception")
InterfaceError = module_mirror(sqlite3.InterfaceError, Error)
DatabaseError = module_mirror(sqlite3.DatabaseError, Error)
DataError = module_mirror(sqlite3.DataError, DatabaseError)
OperationalError = module_mirror(sqlite3.OperationalError, DatabaseError)
IntegrityError = module_mirror(sqlite3.IntegrityError, DatabaseError)
InternalError = module_mirror(sqlite3.InternalError, DatabaseError)
ProgrammingError = module_mirror(sqlite3.ProgrammingError, DatabaseError)
NotSupportedError = module_mirror(sqlite3.NotSupportedError, DatabaseError)

# Most specific first: a native matches the first row that takes it.
_SQLITE_ERRORS: tuple[tuple[type[Exception], type[Exception]], ...] = (
    (sqlite3.DataError, DataError),
    (sqlite3.OperationalError, OperationalError),
    (sqlite3.IntegrityError, IntegrityError),
    (sqlite3.InternalError, InternalError),
    (sqlite3.ProgrammingError, ProgrammingError),
    (sqlite3.NotSupportedError, NotSupportedError),
    (sqlite3.DatabaseError, DatabaseError),
    (sqlite3.InterfaceError, InterfaceError),
    (sqlite3.Error, Error),
    (sqlite3.Warning, Warning),
)

_NATIVE_ERRORS: tuple[tuple[type[Exception], type[Exception]], ...] = (
    (OverflowError, mirrors.OverflowError),
    (TypeError, mirrors.TypeError),
    (ValueError, mirrors.ValueError),
)


def _mirrored(exc: Exception) -> Exception | None:
    for native, mirror in _SQLITE_ERRORS:
        if isinstance(exc, native):
            raised = mirror(str(exc))
            # A caught error reads them as `e.sqlite_errorcode`, as in Python:
            # `Error` forwards the state an exception carries.
            code = getattr(exc, "sqlite_errorcode", None)
            if code is not None:
                raised.sqlite_errorcode = Int(code)  # ty: ignore[missing-attribute]
                raised.sqlite_errorname = Str(exc.sqlite_errorname)  # ty: ignore[missing-attribute]
            return raised
    if isinstance(exc, UnicodeError):
        # A `ValueError` with a mirror of its own (ADR 302): it goes on as it is.
        return None
    for native, mirror in _NATIVE_ERRORS:
        if isinstance(exc, native):
            return mirror(str(exc))
    return None


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    """`fn`'s answer, with a failure of `sqlite3`'s raised as its mirror.

    SQLite's sentences (`no such table: t`, `UNIQUE constraint failed: t.id`)
    name nothing POOP forbids, so they pass through unchanged (ADR 38). A POOP
    exception passes through untouched: a row factory runs a program's block,
    and what that block raises is the program's.
    """
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise
        mirrored = _mirrored(exc)
        if mirrored is None:
            raise
        raise mirrored from None


def _kind(value: object) -> str:
    return article(type(value).__name__)


# --- values crossing into SQLite ---


def _adapted(value: object) -> bool:
    # A class with an adapter registered through `register_adapter` crosses as
    # itself, and SQLite hands it to the adapter, as in Python.
    return (type(value), sqlite3.PrepareProtocol) in sqlite3.adapters


def _to_sql(value: object) -> object:
    """The native SQLite binds for a POOP value.

    `int`, `float`, `str`, `bytes`, `None` and the bytes-likes are SQLite's
    own; a value of another kind crosses as its native too, so SQLite refuses
    it in its own words (`type 'list' is not supported`), as in Python.
    """
    if _adapted(value):
        return value
    native = to_python(value)
    if native is value:
        native = _faithful(value)
    return native


class _Defaulting(dict[object, object]):
    """Named parameters of a `dict` that answers for a name it does not hold."""

    def __init__(self, given: dict[object, object], source: Dict) -> None:
        super().__init__(given)
        self._source = source

    def __missing__(self, name: object) -> object:
        return _to_sql(self._source.at(Str(cast("str", name))))


def _parameters(value: object, selector: str) -> object:
    """The parameters as `sqlite3` takes them: a sequence, or a mapping by name."""
    if _is_absent(value):
        return ()
    if (entries := entries_of(value)) is not None:
        given = {to_python(k): _to_sql(v) for k, v in entries.items()}
        answers_missing = isinstance(value, DefaultDict) or programs_own(
            type(value), "__missing__"
        )
        return _Defaulting(given, cast("Dict", value)) if answers_missing else given
    if (given := positions(value)) is not None:
        return tuple(map(_to_sql, given))
    raise mirrors.TypeError(
        f"#{selector}'s parameters must be a tuple, a list or a dict, "
        f"got {_kind(value)}"
    )


def _sql(value: object, selector: str, role: str = "sql") -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _from_sql(value: object) -> Object:
    """A column's POOP value; a converter already answered one."""
    return cast("Object", to_poop(value))


def _row(native: object) -> object:
    """A fetched row as POOP holds it.

    A plain row is a `tuple`, an `Sqlite3.Row` a `Row`, and a row a program's
    factory built is already its own.
    """
    if isinstance(native, sqlite3.Row):
        return Row._of(native)
    if isinstance(native, tuple):
        return Tuple(*(_from_sql(v) for v in native))
    return native


def _sql_result(answer: object, role: str) -> object:
    """What a block answered, as SQLite takes it back."""
    native = _to_sql(answer)
    if native is None or isinstance(native, int | float | str | bytes):
        return native
    raise mirrors.TypeError(
        f"{role} must answer an int, a float, a str, a bytes or none, "
        f"got {_kind(answer)}"
    )


# --- blocks standing for `sqlite3`'s callables ---


def _function(block: Callable[..., object], name: str) -> Callable[..., object]:
    def call(*args: object) -> object:
        return _sql_result(
            block(*(_from_sql(a) for a in args)), f"the SQL function {name}"
        )

    return call


def _aggregate(cls: object, name: str, *, window: bool) -> type:
    """A native aggregate class driving an instance of the program's class.

    SQLite builds one per group and sends it `step` and `finalize` (and
    `value` and `inverse` for a window), so the program's class answers those
    messages, as in Python, and is handed POOP values.
    """
    if not isinstance(cls, type):
        raise mirrors.TypeError(
            f"#create_{'window_function' if window else 'aggregate'}'s "
            f"aggregate_class must be a class, got {_kind(cls)}"
        )
    role = f"the aggregate {name}"

    class Native:
        def __init__(self) -> None:
            self.inner: Any = cls()

        def step(self, *args: object) -> None:
            self.inner.step(*(_from_sql(a) for a in args))

        def finalize(self) -> object:
            return _sql_result(self.inner.finalize(), role)

    if not window:
        return Native

    class NativeWindow(Native):
        def value(self) -> object:
            return _sql_result(self.inner.value(), role)

        def inverse(self, *args: object) -> None:
            self.inner.inverse(*(_from_sql(a) for a in args))

    return NativeWindow


def _int_answer(block: Callable[..., object], role: str) -> Callable[..., int]:
    def call(*args: object) -> int:
        answer = block(*(_from_sql(a) for a in args))
        raw = _faithful(answer)
        # `lambda a, b: a > b` answers a `bool`, which is an int to Python.
        if isinstance(raw, int) or isinstance(answer, Boolean):
            return int(cast("int", raw))
        raise mirrors.TypeError(f"{role} must answer an int, got {_kind(answer)}")

    return call


def _optional_block(
    value: object, selector: str, wrap: Callable[[Callable[..., object]], object]
) -> object:
    """`None` to clear a callback, as in Python, or the block wrapped."""
    if _is_absent(value):
        return None
    return wrap(a_block(value, selector, "a block or none", "…"))


def _database(value: object) -> str | bytes | object:
    value = pathed(value)
    if isinstance(value, PurePath):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#connect's database must be a str, a bytes or a path, got {_kind(value)}"
    )


# What a new connection answers to `text_factory`: the object a program's bare
# `str` names, which `poop/transformers/sqlite3_.py` sets once the transformers
# have built it, so `conn.text_factory` answers `str`, as in Python. `Str`
# until then, for a connection made outside a program.
default_text_factory: list[object] = [Str]


# --- the natives, which point back at their POOP values ---


class _NativeConnection(sqlite3.Connection):
    """A native connection that knows its POOP value, for a row factory's cursor.

    Weakly: a strong reference both ways would be a cycle, and a connection
    or a statement held in one is only released when the collector runs, so
    SQLite would see it busy where Python's would be done.
    """

    poop: weakref.ref[Connection]


# Python names it in the warning for a connection nobody closed.
_NativeConnection.__module__ = "sqlite3"
_NativeConnection.__qualname__ = "Connection"


def _cursor_of(native: sqlite3.Cursor) -> Cursor:
    """The cursor a row factory is handed, wrapped afresh as Python hands its own."""
    connection = cast("_NativeConnection", native.connection).poop()
    return Cursor._of(native, cast("Connection", connection))


def _factory_of(value: object, selector: str) -> object:
    """A row factory as `sqlite3` takes it: absent, `Sqlite3.Row`, or a block."""
    if _is_absent(value):
        return None
    if value is Row:
        return sqlite3.Row
    block = a_block(value, selector, "a block, Sqlite3.Row or none", "cursor, row")

    def build(native: sqlite3.Cursor, row: tuple[object, ...]) -> object:
        return block(_cursor_of(native), Tuple(*(_from_sql(v) for v in row)))

    return build


def _text_factory_of(value: object) -> object:
    kind = unalias(value)
    if kind is Str:
        return str
    if kind is Bytes:
        return bytes
    block = a_block(value, "text_factory", "str, bytes or a block", "data")

    def build(data: bytes) -> object:
        return block(Bytes(data))

    return build


def _transaction_control(value: object) -> bool | int:
    if isinstance(value, Boolean):
        return bool(value)
    raw = _faithful(value)
    if isinstance(raw, int) and raw == sqlite3.LEGACY_TRANSACTION_CONTROL:
        return raw
    raise mirrors.ValueError(
        "autocommit must be True, False, or Sqlite3.LEGACY_TRANSACTION_CONTROL"
    )


@final
class Row(_IterableMixin[Object], Object, name="Row"):
    """Python's `sqlite3.Row`: a row read by column name or by position.

    `row["name"]` is `row.at("name")`, case-insensitively, as in Python, and
    `row.keys()` answers the column names.
    """

    __slots__ = ("_native",)

    _native: sqlite3.Row

    def __new__(cls, cursor: object, data: object) -> Row:
        if not isinstance(cursor, Cursor):
            raise mirrors.TypeError(
                f"#Row's cursor must be a Cursor, got {_kind(cursor)}"
            )
        if not isinstance(data, Tuple):
            raise mirrors.TypeError(f"#Row's data must be a tuple, got {_kind(data)}")
        native = _answer(sqlite3.Row, cursor._native, tuple(_to_sql(v) for v in data))
        return cls._of(native)

    def __init__(self, *_args: object) -> None:
        pass

    @classmethod
    def _of(cls, native: sqlite3.Row) -> Row:
        row = object.__new__(cls)
        row._native = native
        return row

    def __iter__(self) -> Iterator[Object]:
        return (_from_sql(v) for v in self._native)

    def keys(self) -> List:
        return List(
            *(
                Str(k)
                for k in self._native.keys()  # noqa: SIM118 — a Row, not a dict
            )
        )

    def at(self, key: Int | Str) -> object:
        raw = _faithful(key)
        if isinstance(raw, str):
            # sqlite3 says `No item with that key`; POOP names the row and key.
            if raw.lower() not in (k.lower() for k in self._native.keys()):  # noqa: SIM118 — a Row, not a dict
                # An `IndexError`, as Python's row is a sequence.
                raise mirrors.IndexError(f"Row has no key {raw!r}")
            return _from_sql(self._native[raw])
        if isinstance(raw, int) and not isinstance(raw, bool):
            with indexing(self, self._native, raw):
                return _from_sql(self._native[raw])
        raise mirrors.TypeError(f"#at's key must be an int or a str, got {_kind(key)}")

    def slice(
        self,
        start_or_slice: Index | Slice | NoneClass | None,
        stop: Index | NoneClass | None = None,
        step: Index | NoneClass | None = None,
    ) -> Tuple:
        return Tuple(
            *map(_from_sql, self._native[_resolve_py_slice(start_or_slice, stop, step)])
        )

    def includes(self, value: object) -> Boolean:
        return to_boolean(any(each is value or each == value for each in self))

    def reversed(self) -> Tuple:
        return Tuple(*map(_from_sql, reversed(self._native)))

    def len(self) -> Int:
        return Int(len(self._native))

    def __len__(self) -> int:
        return len(self._native)

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, Row):
            return unequal(other)
        return to_boolean(self._native == other._native)

    def __hash__(self) -> int:
        return hash(self._native)

    def __str__(self) -> str:
        return str(tuple(self._native))


def _rows(native: sqlite3.Cursor) -> Iterator[Object]:
    # Over the native, not the POOP cursor: an iterator holding its own
    # cursor is a cycle, and a statement held in one stays busy in SQLite
    # until the collector runs.
    def step() -> Object:
        row = _answer(native.fetchone)
        if row is None:
            raise mirrors.StopIteration
        return cast("Object", _row(row))

    return Steps(step)


@final
class Cursor(_IteratorBase[Object], name="Cursor"):
    """Python's `sqlite3.Cursor`: runs statements and walks their rows.

    It is its own iterator, as Python's is, so every collection message walks
    the rows it has left: `cur.execute("SELECT …").map(lambda row: …)`.
    """

    __slots__ = ("__weakref__", "_connection", "_native", "_row_factory")

    _native: sqlite3.Cursor
    _connection: Connection
    _row_factory: object

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Cursor has no constructor — a connection answers one, as in conn.cursor()"
        )

    @classmethod
    def _of(cls, native: sqlite3.Cursor, connection: Connection) -> Cursor:
        cursor = object.__new__(cls)
        cursor._native = native
        cursor._connection = connection
        cursor._row_factory = none
        _IteratorBase.__init__(cursor, _rows(native))
        return cursor

    # --- statements ---

    def execute(self, sql: Str, parameters: object = None, /) -> Cursor:
        _answer(
            self._native.execute,
            _sql(sql, "execute"),
            _parameters(parameters, "execute"),
        )
        return self

    def executemany(self, sql: Str, seq_of_parameters: object, /) -> Cursor:
        rows = _many(seq_of_parameters, "executemany")
        _answer(self._native.executemany, _sql(sql, "executemany"), rows)
        return self

    def executescript(self, sql_script: Str, /) -> Cursor:
        _answer(
            self._native.executescript,
            _sql(sql_script, "executescript", "sql_script"),
        )
        return self

    # --- rows ---

    def fetchone(self) -> object:
        native = _answer(self._native.fetchone)
        return none if native is None else _row(native)

    def fetchmany(self, size: Int | None = None) -> List:
        count = an_int(size, "fetchmany", "size", self._native.arraysize)
        return List(
            *(cast("Object", _row(n)) for n in _answer(self._native.fetchmany, count))
        )

    def fetchall(self) -> List:
        return List(*(cast("Object", _row(n)) for n in _answer(self._native.fetchall)))

    def close(self) -> NoneClass:
        _answer(self._native.close)
        return none

    def setinputsizes(self, sizes: object, /) -> NoneClass:
        # A no-op in `sqlite3`, as the DB-API allows; called for its refusals.
        _answer(self._native.setinputsizes, _faithful(sizes))
        return none

    def setoutputsize(self, size: object, column: object = None, /) -> NoneClass:
        _answer(self._native.setoutputsize, _faithful(size), _faithful(column))
        return none

    # --- attributes ---

    @property
    def arraysize(self) -> Int:
        return Int(self._native.arraysize)

    @arraysize.setter
    def arraysize(self, value: Int) -> None:
        self._native.arraysize = an_int(value, "arraysize", "value")

    @property
    def connection(self) -> Connection:
        return self._connection

    @property
    def description(self) -> Tuple | NoneClass:
        native = self._native.description
        return none if native is None else cast("Tuple", to_poop(native))

    @property
    def lastrowid(self) -> Int | NoneClass:
        native = self._native.lastrowid
        return none if native is None else Int(native)

    @property
    def rowcount(self) -> Int:
        return Int(self._native.rowcount)

    @property
    def row_factory(self) -> object:
        return self._row_factory

    @row_factory.setter
    def row_factory(self, value: object) -> None:
        self._native.row_factory = cast("Any", _factory_of(value, "row_factory"))
        self._row_factory = none if _is_absent(value) else value

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


def _many(value: object, selector: str) -> Iterable[object]:
    if not isinstance(value, Iterable):
        raise mirrors.TypeError(
            f"#{selector}'s parameters must be a collection, got {_kind(value)}"
        )
    return (_parameters(row, selector) for row in value)


class _Sized:
    """A blob's length, read only when a refusal names it.

    A closed blob refuses `len` too, and the refusal it owes is SQLite's.
    """

    __slots__ = ("_blob",)

    def __init__(self, blob: Blob) -> None:
        self._blob = blob

    def __len__(self) -> int:
        return len(self._blob)


@final
class Blob(Object, name="Blob"):
    """Python's `sqlite3.Blob`: a column's bytes, read and written in place.

    `blob[i]` is `blob.at(i)` and `blob[i] = n` is `blob.at_put(i, n)`, as
    on every POOP value; `With` closes it.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: sqlite3.Blob

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Blob has no constructor — a connection opens one, "
            'as in conn.blobopen("t", "data", 1)'
        )

    @classmethod
    def _of(cls, native: sqlite3.Blob) -> Blob:
        blob = object.__new__(cls)
        blob._native = native
        return blob

    def read(self, length: Int | None = None, /) -> Bytes:
        return Bytes(_answer(self._native.read, an_int(length, "read", "length", -1)))

    def write(self, data: object, /) -> NoneClass:
        _answer(self._native.write, bytes_like(data, "write"))
        return none

    def seek(self, offset: Int, origin: Int | None = None, /) -> NoneClass:
        _answer(
            self._native.seek,
            an_int(offset, "seek", "offset"),
            an_int(origin, "seek", "origin", 0),
        )
        return none

    def tell(self) -> Int:
        return Int(_answer(self._native.tell))

    def close(self) -> NoneClass:
        _answer(self._native.close)
        return none

    def len(self) -> Int:
        return Int(_answer(len, self._native))

    def __len__(self) -> int:
        return _answer(len, self._native)

    def at(self, index: Int) -> Int:
        raw = an_int(index, "at", "index")
        with indexing(self, _Sized(self), raw):
            return Int(_answer(self._native.__getitem__, raw))

    def at_put(self, index: Int, value: Int) -> Blob:
        raw = an_int(index, "at_put", "index")
        with indexing(self, _Sized(self), raw, "at_put"):
            _answer(self._native.__setitem__, raw, an_int(value, "at_put", "value"))
        return self

    def slice(
        self, start: Int | None = None, stop: Int | None = None, step: Int | None = None
    ) -> Bytes:
        bounds = slice(
            None if _is_absent(start) else an_int(start, "slice", "start"),
            None if _is_absent(stop) else an_int(stop, "slice", "stop"),
            None if _is_absent(step) else an_int(step, "slice", "step"),
        )
        return Bytes(_answer(self._native.__getitem__, bounds))

    def __enter__(self) -> Blob:
        _answer(self._native.__enter__)
        return self

    def __exit__(self, *_exc: object) -> None:
        self._native.close()

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class Connection(Object, name="Connection"):
    """Python's `sqlite3.Connection`: what `Sqlite3.connect` answers.

    `With` commits it when the body succeeds and rolls it back when it fails,
    and leaves it open, as Python's `with conn:` does.
    """

    __slots__ = ("__weakref__", "_native", "_row_factory", "_text_factory")

    _native: _NativeConnection
    _row_factory: object
    _text_factory: object

    Warning = Warning
    Error = Error
    InterfaceError = InterfaceError
    DatabaseError = DatabaseError
    DataError = DataError
    OperationalError = OperationalError
    IntegrityError = IntegrityError
    InternalError = InternalError
    ProgrammingError = ProgrammingError
    NotSupportedError = NotSupportedError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Connection has no constructor — Sqlite3.connect answers one, "
            'as in Sqlite3.connect(":memory:")'
        )

    @classmethod
    def _of(cls, native: _NativeConnection) -> Connection:
        connection = object.__new__(cls)
        connection._native = native
        connection._row_factory = none
        connection._text_factory = default_text_factory[0]
        native.poop = weakref.ref(connection)
        return connection

    # --- statements ---

    def cursor(self) -> Cursor:
        native = _answer(self._native.cursor)
        cursor = Cursor._of(native, self)
        cursor._row_factory = self._row_factory
        return cursor

    def execute(self, sql: Str, parameters: object = None, /) -> Cursor:
        return self.cursor().execute(sql, parameters)

    def executemany(self, sql: Str, parameters: object, /) -> Cursor:
        return self.cursor().executemany(sql, parameters)

    def executescript(self, sql_script: Str, /) -> Cursor:
        return self.cursor().executescript(sql_script)

    # --- transactions ---

    def commit(self) -> NoneClass:
        _answer(self._native.commit)
        return none

    def rollback(self) -> NoneClass:
        _answer(self._native.rollback)
        return none

    def close(self) -> NoneClass:
        _answer(self._native.close)
        return none

    def interrupt(self) -> NoneClass:
        _answer(self._native.interrupt)
        return none

    # --- the program's own SQL ---

    def create_function(
        self, name: Str, narg: Int, func: object, /, *, deterministic: Flag = None
    ) -> NoneClass:
        raw = _sql(name, "create_function", "name")
        wrapped = _optional_block(
            func, "create_function", lambda block: _function(block, raw)
        )
        _answer(
            self._native.create_function,
            raw,
            an_int(narg, "create_function", "narg"),
            wrapped,
            deterministic=_unwrap_bool(deterministic, False),
        )
        return none

    def create_aggregate(
        self, name: Str, n_arg: Int, aggregate_class: object, /
    ) -> NoneClass:
        raw = _sql(name, "create_aggregate", "name")
        native = (
            None
            if _is_absent(aggregate_class)
            else _aggregate(aggregate_class, raw, window=False)
        )
        _answer(
            self._native.create_aggregate,
            raw,
            an_int(n_arg, "create_aggregate", "n_arg"),
            native,
        )
        return none

    def create_window_function(
        self, name: Str, num_params: Int, aggregate_class: object, /
    ) -> NoneClass:
        raw = _sql(name, "create_window_function", "name")
        native = (
            None
            if _is_absent(aggregate_class)
            else _aggregate(aggregate_class, raw, window=True)
        )
        _answer(
            self._native.create_window_function,
            raw,
            an_int(num_params, "create_window_function", "num_params"),
            native,
        )
        return none

    def create_collation(self, name: Str, callback: object, /) -> NoneClass:
        raw = _sql(name, "create_collation", "name")
        wrapped = _optional_block(
            callback,
            "create_collation",
            lambda block: _int_answer(block, f"the collation {raw}"),
        )
        _answer(self._native.create_collation, raw, wrapped)
        return none

    def set_authorizer(self, authorizer_callback: object, /) -> NoneClass:
        wrapped = _optional_block(
            authorizer_callback,
            "set_authorizer",
            lambda block: _int_answer(block, "the authorizer"),
        )
        _answer(self._native.set_authorizer, wrapped)
        return none

    def set_progress_handler(self, progress_handler: object, /, n: Int) -> NoneClass:
        def wrap(block: Callable[..., object]) -> Callable[[], bool]:
            return lambda: bool(block())

        wrapped = _optional_block(progress_handler, "set_progress_handler", wrap)
        _answer(
            self._native.set_progress_handler,
            wrapped,
            an_int(n, "set_progress_handler", "n"),
        )
        return none

    def set_trace_callback(self, trace_callback: object, /) -> NoneClass:
        def wrap(block: Callable[..., object]) -> Callable[[str], None]:
            def trace(statement: str) -> None:
                block(Str(statement))

            return trace

        wrapped = _optional_block(trace_callback, "set_trace_callback", wrap)
        _answer(self._native.set_trace_callback, wrapped)
        return none

    # `enable_load_extension` and `load_extension` are left out: an extension
    # is native code SQLite loads into the interpreter, outside everything
    # POOP holds a program to (ADR 136).

    # --- the database as a whole ---

    def iterdump(self, *, filter: Str | None = None) -> DumpIterator:  # noqa: A002 — sqlite3's own name
        pattern = None if _is_absent(filter) else _sql(filter, "iterdump", "filter")
        natives = _answer(self._native.iterdump, filter=pattern)
        return DumpIterator(Str(line) for line in natives)

    def backup(
        self,
        target: Connection,
        *,
        pages: Int | None = None,
        progress: object = None,
        name: Str | None = None,
        sleep: Float | Int | None = None,
    ) -> NoneClass:
        if not isinstance(target, Connection):
            raise mirrors.TypeError(
                f"#backup's target must be a Connection, got {_kind(target)}"
            )
        callback = _optional_block(
            progress,
            "backup",
            lambda block: (
                lambda status, remaining, total: block(
                    Int(status), Int(remaining), Int(total)
                )
            ),
        )
        _answer(
            self._native.backup,
            target._native,
            pages=an_int(pages, "backup", "pages", -1),
            progress=callback,
            name="main" if _is_absent(name) else _sql(name, "backup", "name"),
            sleep=0.25 if _is_absent(sleep) else _seconds(sleep, "backup", "sleep"),
        )
        return none

    def blobopen(
        self,
        table: Str,
        column: Str,
        rowid: Int,
        /,
        *,
        readonly: Flag = None,
        name: Str | None = None,
    ) -> Blob:
        native = _answer(
            self._native.blobopen,
            _sql(table, "blobopen", "table"),
            _sql(column, "blobopen", "column"),
            an_int(rowid, "blobopen", "rowid"),
            readonly=_unwrap_bool(readonly, False),
            name="main" if _is_absent(name) else _sql(name, "blobopen", "name"),
        )
        return Blob._of(native)

    def serialize(self, *, name: Str | None = None) -> Bytes:
        schema = "main" if _is_absent(name) else _sql(name, "serialize", "name")
        return Bytes(_answer(self._native.serialize, name=schema))

    def deserialize(self, data: object, /, *, name: Str | None = None) -> NoneClass:
        schema = "main" if _is_absent(name) else _sql(name, "deserialize", "name")
        _answer(self._native.deserialize, bytes_like(data, "deserialize"), name=schema)
        return none

    def getlimit(self, category: Int, /) -> Int:
        return Int(
            _answer(self._native.getlimit, an_int(category, "getlimit", "category"))
        )

    def setlimit(self, category: Int, limit: Int, /) -> Int:
        return Int(
            _answer(
                self._native.setlimit,
                an_int(category, "setlimit", "category"),
                an_int(limit, "setlimit", "limit"),
            )
        )

    def getconfig(self, op: Int, /) -> Boolean:
        return to_boolean(
            _answer(self._native.getconfig, an_int(op, "getconfig", "op"))
        )

    def setconfig(self, op: Int, enable: Flag = None, /) -> NoneClass:
        _answer(
            self._native.setconfig,
            an_int(op, "setconfig", "op"),
            _unwrap_bool(enable, True),
        )
        return none

    # --- attributes ---

    @property
    def autocommit(self) -> Boolean | Int:
        native = self._native.autocommit
        return to_boolean(native) if isinstance(native, bool) else Int(native)

    @autocommit.setter
    def autocommit(self, value: object) -> None:
        _answer(setattr, self._native, "autocommit", _transaction_control(value))

    @property
    def in_transaction(self) -> Boolean:
        return to_boolean(self._native.in_transaction)

    @property
    def isolation_level(self) -> Str | NoneClass:
        native = self._native.isolation_level
        return none if native is None else Str(native)

    @isolation_level.setter
    def isolation_level(self, value: object) -> None:
        level = None if _is_absent(value) else _sql(value, "isolation_level", "value")
        _answer(setattr, self._native, "isolation_level", level)

    @property
    def row_factory(self) -> object:
        return self._row_factory

    @row_factory.setter
    def row_factory(self, value: object) -> None:
        self._native.row_factory = cast("Any", _factory_of(value, "row_factory"))
        self._row_factory = none if _is_absent(value) else value

    @property
    def text_factory(self) -> object:
        return self._text_factory

    @text_factory.setter
    def text_factory(self, value: object) -> None:
        self._native.text_factory = cast("Any", _text_factory_of(value))
        self._text_factory = value

    @property
    def total_changes(self) -> Int:
        return Int(_answer(getattr, self._native, "total_changes"))

    # --- `With` ---

    def __enter__(self) -> Connection:
        _answer(self._native.__enter__)
        return self

    def __exit__(self, kind: object, *_rest: object) -> bool:
        # `With` hands `none` for the kind on success; the native commits on
        # `None` and rolls back on anything else.
        failed = None if _is_absent(kind) else kind
        _answer(self._native.__exit__, failed, None, None)
        return False

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class DumpIterator(_IteratorBase[Str], name="dump_iterator"):
    """What `iterdump` answers: the SQL that rebuilds the database, one line at a time."""

    __slots__ = ()


def _seconds(value: object, selector: str, role: str = "ticks") -> float:
    raw = seconds_of(value)
    if raw is not MISSING:
        return float(raw)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a number, got {_kind(value)}"
    )


@final
class Sqlite3(Object, name="Sqlite3"):
    """Python's `sqlite3`, as a class: `Sqlite3.connect(":memory:")`.

    Every documented name of Python 3.15's `sqlite3` but `PrepareProtocol`,
    the adaptation protocol of `__conform__`, a name POOP does not let a
    program define, and `enable_load_extension` / `load_extension`, which
    load native code. `tests/test_types/test_sqlite3.py` holds the class to
    `dir(sqlite3)`, so a name a later Python adds fails the suite instead of
    going unmirrored.
    """

    __slots__ = ()

    apilevel = Str(sqlite3.apilevel)
    paramstyle = Str(sqlite3.paramstyle)
    threadsafety = Int(sqlite3.threadsafety)
    sqlite_version = Str(sqlite3.sqlite_version)
    sqlite_version_info = Tuple(*(Int(n) for n in sqlite3.sqlite_version_info))
    PARSE_COLNAMES = Int(sqlite3.PARSE_COLNAMES)
    PARSE_DECLTYPES = Int(sqlite3.PARSE_DECLTYPES)
    LEGACY_TRANSACTION_CONTROL = Int(sqlite3.LEGACY_TRANSACTION_CONTROL)

    # The DB-API constructors are the POOP types of what they build.
    Date = Date
    Time = Time
    Timestamp = DateTime
    Binary = MemoryView

    Connection = Connection
    Cursor = Cursor
    Row = Row
    Blob = Blob

    Warning = Warning
    Error = Error
    InterfaceError = InterfaceError
    DatabaseError = DatabaseError
    DataError = DataError
    OperationalError = OperationalError
    IntegrityError = IntegrityError
    InternalError = InternalError
    ProgrammingError = ProgrammingError
    NotSupportedError = NotSupportedError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Sqlite3 has no instances — send its functions to the class, "
            'as in Sqlite3.connect(":memory:")'
        )

    @staticmethod
    def connect(  # noqa: PLR0913 — sqlite3.connect's own parameters
        database: Str,
        *,
        timeout: Float | Int | None = None,
        detect_types: Int | None = None,
        isolation_level: object = Str(""),
        check_same_thread: Flag = None,
        cached_statements: Int | None = None,
        uri: Flag = None,
        autocommit: object = None,
    ) -> Connection:
        # `factory` is left out: it takes a subclass of the native connection,
        # which a program cannot name.
        level = (
            None
            if _is_absent(isolation_level)
            else _sql(isolation_level, "connect", "isolation_level")
        )
        native = _answer(
            sqlite3.connect,
            _database(database),
            timeout=5.0
            if _is_absent(timeout)
            else _seconds(timeout, "connect", "timeout"),
            detect_types=an_int(detect_types, "connect", "detect_types", 0),
            isolation_level=level,
            check_same_thread=_unwrap_bool(check_same_thread, True),
            factory=_NativeConnection,
            cached_statements=an_int(
                cached_statements, "connect", "cached_statements", 128
            ),
            uri=_unwrap_bool(uri, False),
            autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL
            if _is_absent(autocommit)
            else _transaction_control(autocommit),
        )
        return Connection._of(native)

    @staticmethod
    def complete_statement(statement: Str) -> Boolean:
        return to_boolean(
            sqlite3.complete_statement(
                _sql(statement, "complete_statement", "statement")
            )
        )

    @staticmethod
    def enable_callback_tracebacks(enable: Boolean, /) -> NoneClass:
        sqlite3.enable_callback_tracebacks(_unwrap_bool(enable, False))
        return none

    @staticmethod
    def register_adapter(type: object, adapter: object, /) -> NoneClass:  # noqa: A002 — sqlite3's own name
        kind = unalias(type)
        if not isinstance(kind, builtins.type):
            raise mirrors.TypeError(
                f"#register_adapter's type must be a class, got {_kind(type)}"
            )
        block = a_block(adapter, "register_adapter", "a block", "value")

        def adapt(value: object) -> Any:  # noqa: ANN401 — whichever SQLite type the block chose
            return _sql_result(block(value), "the adapter")

        sqlite3.register_adapter(kind, adapt)
        return none

    @staticmethod
    def register_converter(typename: Str, converter: object, /) -> NoneClass:
        name = _sql(typename, "register_converter", "typename")
        block = a_block(converter, "register_converter", "a block", "data")
        sqlite3.register_converter(name, lambda data: block(Bytes(data)))
        return none

    @staticmethod
    def DateFromTicks(ticks: Int | Float) -> Date:
        return cast(
            "Date",
            to_poop(_answer(sqlite3.DateFromTicks, _seconds(ticks, "DateFromTicks"))),
        )

    @staticmethod
    def TimeFromTicks(ticks: Int | Float) -> Time:
        return cast(
            "Time",
            to_poop(_answer(sqlite3.TimeFromTicks, _seconds(ticks, "TimeFromTicks"))),
        )

    @staticmethod
    def TimestampFromTicks(ticks: Int | Float) -> DateTime:
        return cast(
            "DateTime",
            to_poop(
                _answer(
                    sqlite3.TimestampFromTicks, _seconds(ticks, "TimestampFromTicks")
                )
            ),
        )


# SQLite's result codes, authorizer actions, limits and configuration options:
# every `SQLITE_*` constant of the module, read off it so a SQLite that adds
# one is mirrored with no edit here.
for _name in dir(sqlite3):
    if _name.startswith("SQLITE_"):
        _value = getattr(sqlite3, _name)
        if isinstance(_value, int):
            type.__setattr__(Sqlite3, _name, Int(_value))
        elif isinstance(_value, str):
            type.__setattr__(  # pragma: no cover — this sqlite3 has no str SQLITE_* constant
                Sqlite3, _name, Str(_value)
            )
        else:
            type.__setattr__(Sqlite3, _name, Tuple(*(Str(v) for v in _value)))
