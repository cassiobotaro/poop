"""`Dbm`, the injected class that mirrors Python's `dbm` module.

Built as `Sqlite3` is
(`doc/adr/0164-dbm-is-an-injected-class-mirroring-the-dbm-module.md`): `open`
and `whichdb` are messages of the class and `error` is its attribute. A
database is a POOP type read and written with `Dict`'s spelling, `at`,
`at_put`, `includes`, `keys` and `len`, whose keys and values are `bytes`; a
`str` is taken as its UTF-8 bytes, as in Python. The disk is reached with no
sandbox (ADR 111).
"""

import dbm
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._at import no_key, nothing_to_remove
from poop.types._keyed import _KeyedMixin
from poop.types._mapping import given
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import BUFFERS, _faithful
from poop.types._sentinel import MISSING
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import _mirrored, a_segment
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass

    type Native = Any


# `dbm.error` is a tuple of `dbm`'s own class and `OSError`. A mirror is one
# class, so `Dbm.error` is the first, and a backend's failure, an `OSError`
# such as `attempt to write a readonly database`, is raised as it too.
error = module_mirror(dbm.error[0], "Exception")


def _backend_errors() -> tuple[type[BaseException], ...]:
    found: list[type[BaseException]] = []
    for name in ("dbm.sqlite3", "dbm.gnu", "dbm.ndbm"):
        try:
            module = __import__(name, fromlist=["error"])
        except ImportError:
            continue
        found.append(module.error)
    return tuple(found)


_BACKEND = _backend_errors()


def answer(fn: Callable[..., Any], *args: object) -> Any:  # noqa: ANN401 — dbm answers many kinds
    """`fn`'s answer, with a failure raised as its mirror.

    `dbm`'s sentences name the file or the database, never a call (`db file
    doesn't exist; use 'c' or 'n' flag to create a new db`), so they pass
    through unchanged (ADR 38).
    """
    try:
        return fn(*args)
    except (dbm.error[0], *_BACKEND) as exc:
        reraise_programs_own(exc)
        raise error(str(exc)) from None
    except OSError as exc:
        reraise_programs_own(exc)
        raise _mirrored(exc) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _key(value: object, selector: str, role: str = "key") -> bytes:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw.encode("utf-8")
    if isinstance(raw, BUFFERS):
        return bytes(raw)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or bytes, "
        f"got {article(type(value).__name__)}"
    )


@final
class Database(_KeyedMixin, Object, name="Database"):
    """An open database: `Dbm.open("cache", "c")`.

    A context manager for `With`, which closes it.
    """

    __slots__ = ("_native",)

    _native: Native

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            'Database has no constructor — Dbm opens one, as in Dbm.open("cache", "c")'
        )

    @classmethod
    def _of(cls, native: Native) -> Database:
        db = object.__new__(cls)
        db._native = native
        return db

    def at(self, key: object) -> Bytes:
        native = _key(key, "at")
        try:
            return Bytes(answer(self._native.__getitem__, native))
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, native) from None

    def at_put(self, key: object, value: object) -> object:
        answer(
            self._native.__setitem__,
            _key(key, "at_put"),
            _key(value, "at_put", "value"),
        )
        return value

    def includes(self, key: object) -> Boolean:
        return to_boolean(answer(self._native.__contains__, _key(key, "includes")))

    def get(self, key: object, default: object = None) -> object:
        found = answer(self._native.get, _key(key, "get"))
        if found is None:
            return none if default is None else default
        return Bytes(found)

    def setdefault(self, key: object, default: object = b"") -> Bytes:
        native = _key(key, "setdefault")
        found = answer(self._native.get, native)
        if found is not None:
            return Bytes(found)
        value = _key(default, "setdefault", "default")
        answer(self._native.__setitem__, native, value)
        return Bytes(value)

    def pop(self, key: object, default: object = MISSING) -> object:
        native = _key(key, "pop")
        found = answer(self._native.get, native)
        if found is None:
            if default is MISSING:
                raise no_key(self, native)
            return none if default is None else default
        answer(self._native.__delitem__, native)
        return Bytes(found)

    def popitem(self) -> Tuple:
        keys = answer(self._native.keys)
        if not keys:
            raise nothing_to_remove(self)
        key = keys[0]
        value = answer(self._native.__getitem__, key)
        answer(self._native.__delitem__, key)
        return Tuple(Bytes(key), Bytes(value))

    def update(self, other: object = None, /, **pairs: object) -> NoneClass:
        """Stores each entry of a mapping, of pairs or of the keywords."""
        for key, value in given(other, cast("Any", pairs), "update"):
            self.at_put(key, value)
        return none

    def keys(self) -> List:
        return List(*(Bytes(k) for k in answer(self._native.keys)))

    def values(self) -> List:
        return List(*(Bytes(self._native[k]) for k in answer(self._native.keys)))

    def items(self) -> List:
        return List(
            *(
                Tuple(Bytes(k), Bytes(self._native[k]))
                for k in answer(self._native.keys)
            )
        )

    def len(self) -> Int:
        return Int(answer(len, self._native))

    def clear(self) -> NoneClass:
        for key in answer(self._native.keys):
            answer(self._native.__delitem__, key)
        return none

    def close(self) -> NoneClass:
        answer(self._native.close)
        return none

    def __enter__(self) -> Database:
        return self

    def __exit__(self, *_exc: object) -> None:
        answer(self._native.close)

    def __str__(self) -> str:
        return "<Database>"


@final
class Dbm(Object, name="Dbm"):
    """Python's `dbm`, as a class: `Dbm.open("cache", "c")`.

    Every name in Python 3.15's `dbm.__all__`. `tests/test_types/test_dbm.py`
    holds the class to it, so a name a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    error = error

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Dbm has no instances — send its functions to the class, "
            'as in Dbm.open("cache", "c")'
        )

    @staticmethod
    def open(file: object, flag: Str | str = "r", mode: Int | int = 0o666) -> Database:
        return Database._of(
            answer(
                dbm.open,
                a_segment(file, "open"),
                a_text(flag, "open", "flag", "r"),
                an_int(mode, "open", "mode"),
            )
        )

    @staticmethod
    def whichdb(filename: object) -> Str | NoneClass:
        found = answer(dbm.whichdb, a_segment(filename, "whichdb"))
        return none if found is None else Str(found)
