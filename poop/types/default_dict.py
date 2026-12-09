"""`defaultdict`, injected under its own name from Python's `collections`.

A `Dict` whose payload is a native `collections.defaultdict` built over the
factory the program hands in, a class or a block. `at` reads the payload by
subscript, so a missing key reaches `defaultdict.__missing__`, which calls the
factory and stores what it answers, as Python does; `get` and `includes` never
call it, as Python's do not.
"""

import collections
from reprlib import recursive_repr
from typing import TYPE_CHECKING, Self, cast

from poop.types import mirrors
from poop.types._message import article
from poop.types._unwrap import _is_absent
from poop.types.dict import Dict
from poop.types.mapping_proxy import _mapping_data
from poop.types.none import none

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass
    from poop.types.object import Object


def _a_factory(value: object) -> Callable[[], Object] | None:
    if _is_absent(value):
        return None
    if callable(value):
        return cast("Callable[[], Object]", value)
    raise mirrors.TypeError(
        "defaultdict's default_factory must be a class, a block or none, "
        f"got {article(type(value).__name__)}"
    )


class DefaultDict(Dict, name="defaultdict"):
    __slots__ = ()

    def __init__(
        self,
        default_factory: object = None,
        other: Object | NoneClass | None = None,
        /,
        **pairs: Object,
    ) -> None:
        self._data = collections.defaultdict(_a_factory(default_factory))
        self.update(other, **pairs)

    @property
    def default_factory(self) -> Object | NoneClass:
        """An attribute, as Python's is: `d.default_factory`."""
        factory = self._native().default_factory
        return none if factory is None else cast("Object", factory)

    def _native(self) -> collections.defaultdict[Object, Object]:
        return cast("collections.defaultdict[Object, Object]", self._data)

    @classmethod
    def _wrapping(cls, data: dict[Object, Object]) -> Self:
        wrapped = cls()
        wrapped._data = (
            data
            if isinstance(data, collections.defaultdict)
            else collections.defaultdict(None, data)
        )
        return wrapped

    def copy(self) -> Self:
        return type(self)._wrapping(self._native().copy())

    def __or__(self, other: object) -> Self:
        other_data = _mapping_data(other)
        if other_data is None:
            return NotImplemented
        return type(self)._wrapping(self._native() | other_data)

    def __ror__(self, other: object) -> Self:
        other_data = _mapping_data(other)
        if other_data is None:
            return NotImplemented
        merged = collections.defaultdict(self._native().default_factory, other_data)
        merged.update(self._data)
        return type(self)._wrapping(merged)

    @recursive_repr(fillvalue="...")
    def __str__(self) -> str:
        factory = self._native().default_factory
        shown = "None" if factory is None else repr(factory)
        return f"defaultdict({shown}, {{{self._pairs()}}})"
