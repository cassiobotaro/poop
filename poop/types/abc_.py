"""`Abc`: Python's `abc` module, as a class with no instances (ADR 269).

`Abc.ABC` is a base a program's class extends, and `Abc.abstractmethod`
marks a method it leaves to its subclasses. A class with a method still so
marked is abstract and cannot be created, as in Python. `ABCMeta` is left
out, since every POOP class has the one metaclass, and with it `register`
and `get_cache_token`, which need it. The three deprecated `abstract*`
decorators are left out too: `abstractmethod` under `classmethod`,
`staticmethod` or `property` says the same.
"""

import abc
from types import FunctionType
from typing import TYPE_CHECKING, Never, Self, cast

from poop.types import mirrors
from poop.types._abstract import left_abstract, mark_abstract
from poop.types._message import describe_operand
from poop.types._network import refuse_instances
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable


class ABC(Object, name="ABC"):
    """The base of an abstract class: one that cannot be created while a
    method marked with `Abc.abstractmethod` has no implementation."""

    __slots__ = ()

    def __init_subclass__(cls, *, name: str | None = None, **kwargs: object) -> None:
        super().__init_subclass__(name=name, **kwargs)
        mark_abstract(cls)

    def __new__(cls, *_args: object, **_kwargs: object) -> Self:
        left = sorted(left_abstract(cls))
        if left:
            listed = " and ".join(f"#{name}" for name in left)
            raise mirrors.TypeError(
                f"{cls.__name__} is abstract and cannot be created — "
                f"it has no implementation for {listed}"
            )
        return super().__new__(cls)


def _abstractmethod(function: object) -> object:
    if not isinstance(function, FunctionType | classmethod | staticmethod | property):
        raise mirrors.TypeError(
            f"#abstractmethod marks a method, got {describe_operand(function)}"
        )
    return abc.abstractmethod(cast("Callable[..., object]", function))


def _update_abstractmethods(cls: object) -> object:
    if not (isinstance(cls, type) and issubclass(cls, ABC)):
        raise mirrors.TypeError(
            "#update_abstractmethods takes a class that extends Abc.ABC, "
            f"got {describe_operand(cls)}"
        )
    return mark_abstract(cls)


class Abc(Object, name="Abc"):
    """Python's `abc` module, as a class with no instances."""

    __slots__ = ()

    ABC = ABC

    def __new__(cls) -> Never:
        refuse_instances("Abc", "class Shape(Abc.ABC)")

    @staticmethod
    def abstractmethod(funcobj: object) -> object:
        return _abstractmethod(funcobj)

    @staticmethod
    def update_abstractmethods(klass: object, /) -> object:
        return _update_abstractmethods(klass)
