"""The value of a program's `Decimal`, `Fraction` or named tuple.

Python makes it in `__new__`, from the constructor's arguments, before the
program's `__init__` runs, so an `__init__` that never sends `super()` its own
still has one. A mirror makes it in `__init__`, which that `__init__` stands in
front of. `_alias._endow` does the same for a builtin name.
"""

from typing import TYPE_CHECKING

from poop.types import mirrors

if TYPE_CHECKING:
    from collections.abc import Callable


def value_first(cls: type, init: Callable[..., None]) -> None:
    """Have `cls`, where it writes an `__init__`, make its value with `init` first."""
    written = vars(cls)
    if cls.__module__ != "__main__" or "__init__" not in written:
        return

    def __new__(klass: type, /, *args: object, **kwargs: object) -> object:  # noqa: N807 — installed as the class's
        made = object.__new__(klass)
        try:
            init(made, *args, **kwargs)
        except TypeError, mirrors.TypeError:
            # Arguments of the program's own, for its `__init__` to pass up.
            return object.__new__(klass)
        return made

    type.__setattr__(cls, "__new__", staticmethod(__new__))
