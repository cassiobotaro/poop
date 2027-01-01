"""`defaultdict`, injected under its own name from Python's `collections`.

A `Dict` whose payload is a native `collections.defaultdict` built over the
factory the program hands in, a class or a block. A key `at` does not find
goes to `__missing__`, a subclass's own or this one, which calls the factory
and stores what it answers, as Python does; `get` and `includes` never call
it, as Python's do not.
"""

import collections
from reprlib import recursive_repr
from typing import TYPE_CHECKING, ClassVar, Self, cast, override

from poop.types import mirrors
from poop.types._at import at_key
from poop.types._message import article
from poop.types._unwrap import _is_absent
from poop.types._value_first import _ValueFirst
from poop.types.dict import Dict
from poop.types.mapping_proxy import _mapping_data, merge_operand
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


class DefaultDict(_ValueFirst, Dict, name="defaultdict"):
    __slots__ = ()
    _made_from_arguments: ClassVar[bool] = False

    def __init__(
        self,
        default_factory: object = None,
        other: Object | NoneClass | None = None,
        /,
        **pairs: Object,
    ) -> None:
        self._data = collections.defaultdict(_a_factory(default_factory))
        self._take_in(other, pairs)

    @property
    def default_factory(self) -> Object | NoneClass:
        """An attribute, as Python's is: `d.default_factory`."""
        factory = self._native().default_factory
        return none if factory is None else cast("Object", factory)

    @default_factory.setter
    def default_factory(self, value: object) -> None:
        self._native().default_factory = _a_factory(value)

    def _native(self) -> collections.defaultdict[Object, Object]:
        return cast("collections.defaultdict[Object, Object]", self._data)

    @override
    def _read(self, key: Object) -> Object:
        # Asked before the payload is read by subscript, which would call the
        # factory past a subclass's `__missing__`.
        if key in self._data:
            return self._data[key]
        return self.__missing__(key)

    @override
    def __missing__(self, key: Object) -> Object:
        """The factory's answer, stored under `key`."""
        return at_key(self._data, key, self)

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
        return self._made(self)

    def _made(self, entries: Object) -> Self:
        """Another of this class, called with what Python calls it with."""
        return type(self)(self.default_factory, entries)

    def _merged(self, left: Object, right: Object) -> Self:
        made = self._made(left)
        made._take_in(right, {})
        return made

    def __or__(self, other: object) -> Self:
        if merge_operand(other) is None:
            return NotImplemented
        return self._merged(self, cast("Object", other))

    def __ror__(self, other: object) -> Self:
        if _mapping_data(other) is None:
            return NotImplemented
        return self._merged(cast("Object", other), self)

    def __str__(self) -> str:
        factory = self._native().default_factory
        shown = "None" if factory is None else repr(factory)
        return f"{type(self).__name__}({shown}, {self._braced()})"

    # Python marks the pairs alone, so a dict inside itself still names its class.
    @recursive_repr(fillvalue="{...}")
    def _braced(self) -> str:
        return f"{{{self._pairs()}}}"
