import builtins
from typing import TYPE_CHECKING

from poop.types._guarded import guarded
from poop.types._iterator_base import _IteratorBase

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from poop.types.object import Object


class Map[S: Object, T: Object](
    _IteratorBase[T], name="map", iterating="the collection"
):
    __slots__ = ()

    def __init__(self, source: Iterable[S], block: Callable[[S], T]) -> None:
        super().__init__(builtins.map(guarded(block), source))
