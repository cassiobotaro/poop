"""A mapping as Python's template engines read it: one lookup per field.

`%`, `format_map`, `String.Template`, `String.Formatter` and `translate` ask
the mapping they are handed for each key as they meet it, so a `defaultdict`
makes the value, a class with `__missing__` answers its own, and any object
with `__getitem__` serves
(`doc/adr/0301-a-missing-key-asks-missing-and-a-template-asks-its-mapping.md`).
"""

import operator
from typing import TYPE_CHECKING, cast

from poop.types import mirrors
from poop.types._message import article
from poop.types._raised import reraise_programs_own
lazy from poop.types._bridge import to_poop, to_python
lazy from poop.types._mapping import _MappingMixin
lazy from poop.types._template_field import as_field
lazy from poop.types.list import List
lazy from poop.types.mapping_proxy import MappingProxy
lazy from poop.types.object import Object
lazy from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable


class MissingKey(KeyError):
    """A key the mapping does not hold, for the message that asked to word."""


class Lookup:
    """`mapping` answering a native key with a native value.

    Printed as the mapping is: after a `%(name)s`, a bare `%s` prints what
    the template was handed.
    """

    __slots__ = ("_cross", "mapping")

    def __init__(self, mapping: object, cross: Callable[[object], object]) -> None:
        self.mapping = mapping
        # How a value found is handed over: as Python's own, or as a field.
        self._cross = cross

    def __getitem__(self, key: object) -> object:
        return self._cross(self.read(to_poop(key)))

    def read(self, key: object) -> object:
        """The POOP value under `key`, a POOP key; `MissingKey` for none.

        The key is the error's one argument, so each caller words the failure
        for its own message.
        """
        mapping = self.mapping
        try:
            if isinstance(mapping, _MappingMixin):
                return operator.getitem(mapping, cast("Object", key))
            return mapping.at(key)  # ty: ignore[missing-attribute] — `a_lookup` checked it answers `at`
        except KeyError as exc:
            reraise_programs_own(exc)
            raise MissingKey(to_python(key)) from None

    def names(self) -> list[object]:
        """The keys a refusal can offer, where the mapping lists them."""
        mapping = self.mapping
        if isinstance(mapping, MappingProxy):
            mapping = mapping._dict
        if isinstance(mapping, _MappingMixin):
            return [to_python(key) for key in mapping]
        return []

    def __str__(self) -> str:
        return str(as_field(self.mapping))

    def __repr__(self) -> str:
        return repr(as_field(self.mapping))


def is_lookup(value: object) -> bool:
    """Whether `value` is looked up by key: a mapping, or an object with `at`.

    A sequence answers `at` too, and crosses to Python as one, so what
    crosses as another object is no lookup.
    """
    if isinstance(value, (_MappingMixin, MappingProxy)):
        return True
    if isinstance(value, (List, Tuple)):
        # Converting one that holds itself, to ask below, would never end.
        return False
    return (
        isinstance(value, Object)
        and any("at" in vars(cls) for cls in type(value).__mro__)
        and to_python(value) is value
    )


def a_lookup(value: object, selector: str) -> Lookup:
    """`value` as the `Lookup` a template reads, or POOP's refusal."""
    if is_lookup(value):
        return Lookup(value, as_field)
    raise mirrors.TypeError(
        f"#{selector} expects a mapping, got {article(type(value).__name__)}"
    )
