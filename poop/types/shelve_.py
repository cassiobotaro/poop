"""`Shelve`, the injected class that mirrors Python's `shelve` module.

Built as `Dbm` is
(`doc/adr/0169-shelve-is-an-injected-class-mirroring-part-of-the-shelve-module.md`),
over `Pickle` (ADR 168, ADR 217): `open` answers a `Shelf`, read and written
with `Dict`'s spelling, whose keys are `str` and whose values are written by
`Pickle.dumps` and read by `Pickle.loads`, so a shelf answers POOP values and
refuses a value no POOP type twins. The disk is reached with no sandbox
(ADR 111).
"""

import shelve
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._at import no_key, nothing_to_remove
from poop.types._keyed import _KeyedMixin
from poop.types._mapping import given
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unwrap import as_flag
from poop.types.boolean import Boolean, to_boolean
from poop.types.dbm_ import answer
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import a_file_name
from poop.types.pickle_ import dumped, loaded
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.none import NoneClass

    type Flag = Boolean | bool


ShelveError = module_mirror(shelve.ShelveError, "Exception")


def _key(value: object, selector: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s key must be a str, got {article(type(value).__name__)}"
    )


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


@final
class Shelf(_KeyedMixin, Object, name="Shelf"):
    """An open shelf: `Shelve.open("cache")`.

    A context manager for `With`, which closes it.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: shelve.Shelf[Any]

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            'Shelf has no constructor — Shelve opens one, as in Shelve.open("cache")'
        )

    @classmethod
    def _of(cls, native: shelve.Shelf[Any]) -> Shelf:
        shelf = object.__new__(cls)
        shelf._native = native
        return shelf

    def at(self, key: object) -> Object:
        native = _key(key, "at")
        try:
            # A value `Pickle.loads` rebuilt: a POOP value or a program's instance.
            return cast("Object", answer(self._native.__getitem__, native))
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, native) from None

    def at_put(self, key: object, value: object) -> object:
        answer(self._native.__setitem__, _key(key, "at_put"), value)
        return value

    def includes(self, key: object) -> Boolean:
        return to_boolean(answer(self._native.__contains__, _key(key, "includes")))

    def get(self, key: object, default: object = None) -> object:
        native = _key(key, "get")
        if answer(self._native.__contains__, native):
            return answer(self._native.__getitem__, native)
        return none if default is None else default

    def setdefault(self, key: object, default: object = None) -> object:
        native = _key(key, "setdefault")
        if answer(self._native.__contains__, native):
            return answer(self._native.__getitem__, native)
        value = none if default is None else default
        answer(self._native.__setitem__, native, value)
        return value

    def pop(self, key: object, default: object = MISSING) -> object:
        native = _key(key, "pop")
        if not answer(self._native.__contains__, native):
            if default is MISSING:
                raise no_key(self, native)
            return none if default is None else default
        value = answer(self._native.__getitem__, native)
        answer(self._native.__delitem__, native)
        return value

    def popitem(self) -> Tuple:
        keys = answer(list, self._native)
        if not keys:
            raise nothing_to_remove(self)
        return Tuple(Str(keys[0]), cast("Object", self.pop(Str(keys[0]))))

    def update(self, other: object = None, /, **pairs: object) -> NoneClass:
        """Stores each entry of a mapping, of pairs or of the keywords."""
        for key, value in given(other, cast("Any", pairs), "update"):
            self.at_put(key, value)
        return none

    def keys(self) -> List:
        return List(*(Str(k) for k in answer(list, self._native)))

    def values(self) -> List:
        return List(*(self.at(key) for key in self.keys()))

    def items(self) -> List:
        return List(*(Tuple(key, self.at(key)) for key in self.keys()))

    def len(self) -> Int:
        return Int(answer(len, self._native))

    def clear(self) -> NoneClass:
        for key in answer(list, self._native):
            answer(self._native.__delitem__, key)
        return none

    def sync(self) -> NoneClass:
        answer(self._native.sync)
        return none

    def reorganize(self) -> NoneClass:
        """Gives back the disk that removed entries left behind."""
        answer(self._native.reorganize)
        return none

    def close(self) -> NoneClass:
        answer(self._native.close)
        return none

    def __enter__(self) -> Shelf:
        return self

    def __exit__(self, *_exc: object) -> None:
        answer(self._native.close)

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class Shelve(Object, name="Shelve"):
    """Python's `shelve`, as a class: `Shelve.open("cache")`.

    Every name in Python 3.15's `shelve.__all__` but the two `Shelf`
    subclasses. `tests/test_types/test_shelve.py` holds the class to it, so a
    name a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    ShelveError = ShelveError
    Shelf = Shelf

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Shelve has no instances — send its functions to the class, "
            'as in Shelve.open("cache")'
        )

    @staticmethod
    def open(
        filename: object,
        flag: Str | str = "c",
        protocol: Int | int | NoneClass | None = None,
        writeback: Flag = False,
    ) -> Shelf:
        return Shelf._of(
            answer(
                lambda *args: shelve.open(  # noqa: S301 — read as `Pickle.loads` reads
                    *args, serializer=dumped, deserializer=loaded
                ),
                a_file_name(filename, "open"),
                a_text(flag, "open", "flag", "c"),
                an_int(protocol, "open", "protocol", None),
                _flag(writeback, "open", "writeback"),
            )
        )
