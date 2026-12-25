import builtins
from typing import TYPE_CHECKING

from poop.types._guarded import guarded
from poop.types._iterator_base import _IteratorBase

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from poop.types.object import Object


class Filter[T: Object](_IteratorBase[T], name="filter", iterating="the collection"):
    __slots__ = ()

    def __init__(self, source: Iterable[T], block: Callable[[T], object]) -> None:
        super().__init__(builtins.filter(guarded(block), source))
