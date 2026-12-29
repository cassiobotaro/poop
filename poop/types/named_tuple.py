"""`namedtuple`, injected under its own name from Python's `collections`.

`namedtuple("Point", "x y")` answers a new class, a `tuple` whose fields are
attributes, `p.x`, as Python's are: the project owner chose the attribute over
the message (`doc/adr/0113-collections-is-injected-as-the-names-a-program-imports-from-it.md`).
Python's own `namedtuple` checks the type name and the field names, so its
refusals and its `rename` are CPython's; the class itself is a POOP `Tuple`.

Python spells the class's helpers with a leading underscore so they cannot
collide with a field (`_make`, `_replace`, `_asdict`, `_fields`,
`_field_defaults`). A single-underscore name is unreachable in POOP (ADR 15),
so they drop it, and a field may not take one of their names, nor the name of
any message a tuple answers.
"""

import collections
from reprlib import recursive_repr
from typing import TYPE_CHECKING, ClassVar, Self, cast

from poop.types import mirrors
from poop.types._argument import a_collection, text_like
from poop.types._cloak import cloak_callable
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types._value_first import value_first
from poop.types.dict import Dict
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from types import FunctionType

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.object import Object


class _NamedTuple(Tuple, name="tuple"):
    """What every class `namedtuple` builds answers."""

    __slots__ = ()
    _field_names: ClassVar[tuple[str, ...]] = ()

    def __init_subclass__(cls, *, name: str | None = None, **kwargs: object) -> None:
        super().__init_subclass__(name=name, **kwargs)
        made = next(k for k in cls.__mro__ if "_field_names" in vars(k))
        if made is not cls:
            value_first(cls, vars(made)["__init__"])

    @classmethod
    def make(cls, iterable: Object) -> Self:
        return cls(*a_collection(iterable, "make"))

    def asdict(self) -> Dict:
        return Dict._wrapping(
            {Str(f): v for f, v in zip(self._field_names, self._items, strict=True)}
        )

    def replace(self, /, **changes: Object) -> Self:
        if unknown := [k for k in changes if k not in self._field_names]:
            raise mirrors.ValueError(f"Got unexpected field names: {unknown!r}")
        values = dict(zip(self._field_names, self._items, strict=True)) | changes
        return type(self)(*values.values())

    @recursive_repr(fillvalue="...")
    def __str__(self) -> str:
        pairs = ", ".join(
            f"{f}={v!r}" for f, v in zip(self._field_names, self._items, strict=True)
        )
        return f"{type(self).__name__}({pairs})"


# Every public name a named tuple already answers: a field by one of them
# would hide it.
_RESERVED: frozenset[str] = frozenset(
    name
    for klass in _NamedTuple.__mro__
    for name in vars(klass)
    if not name.startswith("_")
) | {"fields", "field_defaults"}


def _field_names(value: object) -> str | list[str]:
    if isinstance(value, Str):
        return value._value
    return [
        text_like(f, "namedtuple", "a str field name", (str,))
        for f in a_collection(value, "namedtuple")
    ]


def _field(index: int, name: str) -> property:
    def read(self: _NamedTuple) -> Object:
        return self._items[index]

    read.__name__ = name
    return property(read, doc=f"Alias for field number {index}")


def _initializer(typename: str, fields: tuple[str, ...]) -> FunctionType:
    # A real signature, so a wrong call is refused in CPython's words, naming
    # `Point.__init__()` as it does for any class a program defines. The names
    # are identifiers `collections.namedtuple` has already accepted, none of
    # them starting with an underscore, so `_self` cannot collide.
    params = ", ".join(fields)
    source = f"def __init__(_self, {params}):\n    _init(_self, {params})\n"
    if not fields:
        source = "def __init__(_self):\n    _init(_self)\n"
    scope: dict[str, object] = {"_init": Tuple.__init__}
    exec(source, scope)  # noqa: S102 — the names were checked as identifiers
    init = cast("FunctionType", scope["__init__"])
    init.__qualname__ = f"{typename}.__init__"
    return init


def namedtuple(
    typename: Str,
    field_names: Object,
    *,
    rename: Boolean | NoneClass | None = None,
    defaults: Object | NoneClass | None = None,
) -> type[_NamedTuple]:
    name = text_like(typename, "namedtuple", "a str type name", (str,))
    given = [] if _is_absent(defaults) else list(a_collection(defaults, "namedtuple"))
    return named_tuple_class(
        name, _field_names(field_names), given, rename=_unwrap_bool(rename, False)
    )


cloak_callable(namedtuple, "namedtuple")


def named_tuple_class(
    name: str,
    field_names: str | list[str],
    given: list[Object],
    *,
    rename: bool = False,
    namespace: dict[str, object] | None = None,
) -> type[_NamedTuple]:
    """The class `namedtuple` builds, with `namespace`'s methods beside its fields.

    `Typing.NamedTuple`'s class form hands its body as `namespace` (ADR 275).
    """
    try:
        native = collections.namedtuple(  # noqa: PYI024 — the check, not the class
            name,
            field_names,
            rename=rename,
            defaults=range(len(given)) if given else None,
        )
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    fields: tuple[str, ...] = native._fields
    if hidden := sorted(set(fields) & _RESERVED):
        raise mirrors.ValueError(
            f"Field names cannot hide a message of the named tuple: {hidden[0]!r}"
        )
    field_defaults = dict(zip(fields[len(fields) - len(given) :], given, strict=True))
    init = _initializer(name, fields)
    init.__defaults__ = tuple(given) or None
    built: dict[str, object] = {
        "__slots__": (),
        "__init__": init,
        "_field_names": fields,
        "fields": Tuple(*(Str(f) for f in fields)),
        "field_defaults": Dict._wrapping(
            {Str(k): v for k, v in field_defaults.items()}
        ),
        **{f: _field(i, f) for i, f in enumerate(fields)},
    }
    return cast(
        "type[_NamedTuple]",
        type(_NamedTuple)(name, (_NamedTuple,), (namespace or {}) | built, name=name),
    )
