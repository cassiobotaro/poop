"""`Linecache`, the injected class that mirrors Python's `linecache` module.

Built as `Keyword` is
(`doc/adr/0283-linecache-is-an-injected-class-mirroring-the-linecache-module.md`):
`getline`, `clearcache` and `checkcache` are messages of the class. A file is
a `str` or a `Path`, and the disk is reached with no sandbox (ADR 111).
`lazycache` and `getline`'s `module_globals` are left out: both read a
module's loader, and POOP has no modules.
"""

import linecache
import os
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._unwrap import _is_absent
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import a_segment
from poop.types.string import Str

if TYPE_CHECKING:
    from poop.types.none import NoneClass


def _filename(value: object, selector: str) -> str:
    return os.fspath(a_segment(value, selector))


@final
class Linecache(Object, name="Linecache"):
    """Python's `linecache`, as a class: `Linecache.getline("notes.txt", 1)`.

    Every name in Python 3.15's `linecache.__all__` but `lazycache`.
    `tests/test_types/test_linecache.py` holds the class to it.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Linecache has no instances — send its functions to the class, "
            'as in Linecache.getline("notes.txt", 1)'
        )

    @staticmethod
    def getline(filename: object, lineno: object) -> Str:
        name = _filename(filename, "getline")
        return Str(linecache.getline(name, an_int(lineno, "getline", "lineno")))

    @staticmethod
    def clearcache() -> NoneClass:
        linecache.clearcache()
        return none

    @staticmethod
    def checkcache(filename: object = None) -> NoneClass:
        linecache.checkcache(
            None if _is_absent(filename) else _filename(filename, "checkcache")
        )
        return none
