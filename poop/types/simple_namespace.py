"""`SimpleNamespace`, Python's `types.SimpleNamespace`: attributes, and nothing else.

It holds its attributes as an object of a program's own class does, so any name
is the program's, `format` and `name` among them, and stands in front of the
message of that name
(`doc/adr/0369-simplenamespace-is-injected-under-its-own-name.md`).
"""

from reprlib import recursive_repr
from typing import TYPE_CHECKING, Any, Self, cast

from poop.types import mirrors
from poop.types._argument import a_collection, a_pair
from poop.types._message import article
from poop.types._sentinel import MISSING
from poop.types._unequal import unequal
from poop.types.boolean import to_boolean
from poop.types.mapping_proxy import entries_of
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Iterable

    from poop.types.boolean import Boolean


def _attributes(given: object) -> dict[str, object]:
    """The attributes a mapping or a collection of pairs names."""
    entries = entries_of(given)
    if entries is None:
        pairs = (
            a_pair(each, "SimpleNamespace")
            for each in a_collection(given, "SimpleNamespace")
        )
        entries = dict(cast("Iterable[tuple[Object, Object]]", pairs))
    for name in entries:
        if not isinstance(name, Str):
            raise mirrors.TypeError(
                "SimpleNamespace's names must be strs, "
                f"got {article(type(name).__name__)}"
            )
    return {name._value: value for name, value in entries.items()}  # ty: ignore[missing-attribute]


# A function, not a method: an attribute may take any name a method has.
@recursive_repr(fillvalue="(...)")
def _held(namespace: SimpleNamespace) -> str:
    held = (f"{name}={value!r}" for name, value in vars(namespace).items() if name)
    return f"({', '.join(held)})"


class SimpleNamespace(Object, name="SimpleNamespace"):
    """An object that holds what it is given: `SimpleNamespace(x=1, y=2).x`.

    Built from names, from a mapping or from pairs, and then read, assigned and
    deleted as an object's attributes are. Two are equal when they hold equal
    values under the same names.
    """

    # No `__weakref__`: Python's takes no weak reference either.
    __slots__ = ("__dict__",)

    def __init__(self, mapping_or_iterable: object = MISSING, /, **kwargs: Any) -> None:  # noqa: ANN401 — whatever it holds
        if mapping_or_iterable is not MISSING:
            vars(self).update(_attributes(mapping_or_iterable))
        vars(self).update(kwargs)

    def __replace__(self, /, **changes: object) -> Self:
        made = type(self)()
        vars(made).update(vars(self), **changes)
        return made

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, SimpleNamespace):
            return unequal(other)
        return to_boolean(vars(self) == vars(other))

    def __hash__(self) -> int:
        raise mirrors.TypeError(f"unhashable type: '{type(self).__name__}'")

    def __repr__(self) -> str:
        # Python prints the plain one as `namespace`, and a subclass by its name.
        kind = type(self)
        name = "namespace" if kind is SimpleNamespace else kind.__name__
        return name + _held(self)

    def __str__(self) -> str:
        return repr(self)
