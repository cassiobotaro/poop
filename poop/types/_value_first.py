"""The value of a program's `Decimal`, `Date`, named tuple and the like.

Python makes it in `__new__`, from the constructor's arguments, before the
program's `__init__` runs, so an `__init__` that never sends `super()` its own
still has one. A mirror makes it in `__init__`, which that `__init__` stands in
front of. `_alias._endow` does the same for a builtin name.
"""

import enum
from typing import TYPE_CHECKING, Any, ClassVar, cast

from poop.types import mirrors
from poop.types._mixin import _Mixin
from poop.types._unequal import programs_own

if TYPE_CHECKING:
    from collections.abc import Callable


class _ValueFirst(_Mixin):
    """The base of a wrapper whose Python class makes its value in `__new__`."""

    __slots__ = ()

    # Whether that `__new__` reads the constructor's arguments. A container's
    # ignores them, and leaves an empty one for `__init__` to fill.
    _made_from_arguments: ClassVar[bool] = True

    # Whether the wrapper has a `__new__` of its own, which finds the object
    # Python would answer again.
    _found_again: ClassVar[bool] = False

    def __init_subclass__(cls, *, name: str | None = None, **kwargs: object) -> None:
        super().__init_subclass__(name=name, **kwargs)
        value_first(cls)


def _librarys_init(cls: type) -> Callable[..., None]:
    """The `__init__` of the wrapper `cls` extends."""
    return next(
        vars(klass)["__init__"]
        for klass in cls.__mro__
        if klass.__module__ != "__main__" and "__init__" in vars(klass)
    )


def give_value(made: object, kind: type, *args: object, **kwargs: object) -> None:
    """Fill `made` as `kind`'s own `__init__` does with these arguments."""
    if getattr(kind, "_made_from_arguments", True):
        _librarys_init(kind)(made, *args, **kwargs)
    else:
        _librarys_init(kind)(made)


def passes_up(cls: type) -> bool:
    """Whether the program's `__init__` sends `super()` its own."""
    written: Any = next(
        vars(k)["__init__"] for k in cls.__mro__ if "__init__" in vars(k)
    )
    # Read off the method alone: `super()` in a lambda is refused.
    return "__init__" in written.__code__.co_names


def value_first(cls: type) -> None:
    """Have `cls`, where the program writes its `__init__`, make its value first."""
    # An enum makes its members itself, and keeps `__new__` for the look-up.
    if isinstance(cls, enum.EnumType) or not programs_own(cls, "__init__"):
        return
    if getattr(cls, "_found_again", False):
        return

    def __new__(klass: type, /, *args: object, **kwargs: object) -> object:  # noqa: N807 — installed as the class's
        made = object.__new__(klass)
        try:
            give_value(made, klass, *args, **kwargs)
        except TypeError, ValueError, ArithmeticError, mirrors.TypeError:
            if not passes_up(klass):
                raise
            # Arguments of the program's own, for its `__init__` to pass up.
            return object.__new__(klass)
        return made

    type.__setattr__(cls, "__new__", staticmethod(__new__))


def holds_value_first(kind: type) -> bool:
    return issubclass(cast("Any", kind), _ValueFirst)
