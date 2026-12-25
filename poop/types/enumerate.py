import builtins
from itertools import starmap
from typing import TYPE_CHECKING

from poop.types._argument import a_collection, an_int
from poop.types._iterator_base import _IteratorBase
from poop.types.int import Int
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Iterable

    from poop.types.none import NoneClass
    from poop.types.object import Object


def _pair(index: int, item: Object) -> Tuple:
    return Tuple(Int(index), item)


class Enumerate(_IteratorBase[Tuple], name="enumerate", iterating="the collection"):
    __slots__ = ()

    def __init__(self, source: object, start: Int | NoneClass | None = None) -> None:
        items: Iterable[Object] = a_collection(source, "enumerate")
        first = an_int(start, "enumerate", "start", 0)
        super().__init__(starmap(_pair, builtins.enumerate(items, first)))
