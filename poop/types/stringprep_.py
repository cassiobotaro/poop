"""`Stringprep`, the injected class that mirrors Python's `stringprep` module.

Built as `Keyword` is
(`doc/adr/0198-stringprep-is-an-injected-class-mirroring-the-stringprep-module.md`):
the module's eighteen table lookups are messages of the class, under
`stringprep`'s names. Each takes a `str` of one character; an `in_table_*`
answers a `bool` and a `map_table_*` a `str`. The sets the lookups read are
not mirrored: they are how the module is built, not what it offers.
"""

import stringprep
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types.boolean import to_boolean
from poop.types.object import Object
from poop.types.string import Str
from poop.types.unicodedata_ import _char

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean


def _in_table(name: str) -> staticmethod[[object], Boolean]:
    native: Callable[[str], bool] = getattr(stringprep, name)

    def lookup(code: object) -> Boolean:
        return to_boolean(native(_char(code, name)))

    lookup.__name__ = lookup.__qualname__ = name
    return staticmethod(lookup)


def _map_table(name: str) -> staticmethod[[object], Str]:
    native: Callable[[str], str] = getattr(stringprep, name)

    def lookup(code: object) -> Str:
        return Str(native(_char(code, name)))

    if name == "map_table_b2":
        # Python names this one's parameter `a`, alone of them all.
        def lookup(a: object) -> Str:
            return Str(native(_char(a, name)))

    lookup.__name__ = lookup.__qualname__ = name
    return staticmethod(lookup)


@final
class Stringprep(Object, name="Stringprep"):
    """Python's `stringprep`, as a class: `Stringprep.in_table_c11(" ")`.

    Every table lookup of RFC 3454 that Python's module defines.
    `tests/test_types/test_stringprep.py` holds the class to the module's
    `in_table_*` and `map_table_*` functions, so one a later Python adds fails
    the suite instead of going unmirrored.
    """

    __slots__ = ()

    in_table_a1 = _in_table("in_table_a1")
    in_table_b1 = _in_table("in_table_b1")
    map_table_b2 = _map_table("map_table_b2")
    map_table_b3 = _map_table("map_table_b3")
    in_table_c11 = _in_table("in_table_c11")
    in_table_c12 = _in_table("in_table_c12")
    in_table_c11_c12 = _in_table("in_table_c11_c12")
    in_table_c21 = _in_table("in_table_c21")
    in_table_c22 = _in_table("in_table_c22")
    in_table_c21_c22 = _in_table("in_table_c21_c22")
    in_table_c3 = _in_table("in_table_c3")
    in_table_c4 = _in_table("in_table_c4")
    in_table_c5 = _in_table("in_table_c5")
    in_table_c6 = _in_table("in_table_c6")
    in_table_c7 = _in_table("in_table_c7")
    in_table_c8 = _in_table("in_table_c8")
    in_table_c9 = _in_table("in_table_c9")
    in_table_d1 = _in_table("in_table_d1")
    in_table_d2 = _in_table("in_table_d2")

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Stringprep has no instances — send its functions to the class, "
            'as in Stringprep.in_table_c11(" ")'
        )
