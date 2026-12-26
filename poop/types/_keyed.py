"""What a mirror that is a mapping in Python answers beyond its own messages.

A `Shelf` is a `MutableMapping` and a jar of cookies is a `dict`, so Python
walks one by its keys, counts it, and compares it with a `dict` by its entries.
Each of these mirrors holds a native object and none of a `Dict`, and reads
its entries through `keys` and `at`.
"""

from typing import TYPE_CHECKING, Any, ClassVar, Self

from poop.types._iterable_mixin import _IterableMixin
from poop.types._unequal import unequal
from poop.types.boolean import to_boolean
from poop.types.mapping_proxy import entries_of

# circular: dict imports the mixins this module does
lazy from poop.types._mapping import _MappingMixin
lazy from poop.types.dict import Dict

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types.boolean import Boolean


class _KeyedMixin(_IterableMixin[Any]):
    """A mapping read through its `keys`, `at` and `len`."""

    __slots__ = ()  # empty, as `_Mixin` says every mixin's must be

    # A `dict` compared with one asks it back, as Python's does.
    _compares: ClassVar[bool] = True

    # It changes after it is made.
    __hash__ = None

    def _mapped(self) -> Any:  # noqa: ANN401 — the concrete class, which has the messages
        return self

    def __iter__(self) -> Iterator[Any]:
        return iter(self._mapped().keys())

    def __len__(self) -> int:
        return int(self._mapped().len())

    def __eq__(self, other: object) -> Boolean:
        theirs = entries_of(other)
        if theirs is None:
            return unequal(other)
        return to_boolean(entries_of(self) == theirs)


class _DictMixin(_KeyedMixin):
    """One that is a `dict` in Python, whose `|` answers a plain one."""

    __slots__ = ()  # empty, as `_Mixin` says every mixin's must be

    def reversed(self) -> Iterator[Any]:
        return self._mapped().keys().reversed()

    def __or__(self, other: object) -> Dict:
        if not isinstance(other, (_MappingMixin, _DictMixin)):
            return NotImplemented
        return Dict._wrapping({**(entries_of(self) or {}), **(entries_of(other) or {})})

    def __ror__(self, other: object) -> Dict:
        if not isinstance(other, _MappingMixin):
            return NotImplemented
        return Dict._wrapping({**(entries_of(other) or {}), **(entries_of(self) or {})})

    def __ior__(self, other: object) -> Self:
        self._mapped().update(other)
        return self
