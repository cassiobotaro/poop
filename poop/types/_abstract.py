"""Which methods a program's class leaves abstract (ADR 269).

Apart from `Abc`, since a program's protocol asks it too, whether or not the
program names `Abc`.
"""

from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from collections.abc import Iterator


def left_abstract(cls: type) -> frozenset[str]:
    """The names `cls`, or the class it inherits the set from, leaves abstract."""
    return cast("frozenset[str]", _found(cls, "__abstractmethods__") or frozenset())


def _found(cls: type, name: str) -> object:
    """What `name` reads off `cls`, from the class dicts, as `getattr` finds it."""
    for klass in cls.__mro__:
        if name in vars(klass):
            return vars(klass)[name]
    return None


def _inherited(cls: type) -> Iterator[str]:
    """The names each base of `cls` leaves abstract."""
    for base in cls.__bases__:
        yield from left_abstract(base)


def _is_abstract(entry: object) -> bool:
    return bool(getattr(entry, "__isabstractmethod__", False))


def mark_abstract(cls: type) -> type:
    """Record on `cls` the methods it leaves abstract, as `ABCMeta` does.

    `abc.update_abstractmethods` reads and writes `__abstractmethods__`
    through `getattr` and `setattr`, which a program's class refuses for a
    dunder; the class dicts are read here instead, and the set written with
    `type`'s own `__setattr__`, which also marks the class abstract for
    `object.__new__`.
    """
    names = {name for name in _inherited(cls) if _is_abstract(_found(cls, name))}
    names |= {name for name, entry in vars(cls).items() if _is_abstract(entry)}
    type.__setattr__(cls, "__abstractmethods__", frozenset(names))
    return cls
