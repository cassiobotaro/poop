"""`poop_bases`: the bases a program's class is built from (ADR 275).

A class with no base extends `Object`, which `ClassTransformer` writes in. A
class whose bases are only `typing`'s, `Typing.Generic[T]` or
`Typing.Protocol`, would not: each is a Python class, so the program's class
would answer none of POOP's messages. `ClassTransformer` hands an explicit
base list to `poop_bases`, which adds `Object` where no base already brings
it, as Python adds `object`.

`Typing.Protocol`'s metaclass is not `type`, so `Object` cannot simply join
it: the two metaclasses conflict. For it `poop_bases` puts first a protocol
of its own that extends `Object` and whose metaclass derives from both, so
the program's protocol is still a protocol, and still a POOP class.
"""

import abc
import enum
import types
import typing

from poop.types._abstract import mark_abstract
from poop.types._alias import unalias
from poop.types.meta import PoopMeta
from poop.types.object import Object

_ProtocolMeta = type(typing.Protocol)


class _PoopProtocolMeta(PoopMeta, _ProtocolMeta):
    """The metaclass of a program's protocol: both POOP's and `typing`'s."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        # `ABCMeta` asks the class for each method, which a POOP class refuses
        # to hand out, and so takes an abstract one for implemented.
        mark_abstract(self)
        if vars(self).get("_is_protocol"):
            # `typing` counts every message of `Object` among the members.
            written = [k for k in self.__mro__ if k.__module__ != "builtins"]
            members: set[str] = vars(self)["__protocol_attrs__"]
            self.__protocol_attrs__ = {
                name
                for name in members
                if name not in vars(Object) or any(name in vars(k) for k in written)
            }


# `typing` refuses a protocol whose bases are not all protocols when it
# builds one, and `Object` is not; `ABCMeta.__new__` builds the class past
# that check, then `Protocol.__init_subclass__` marks it a protocol, as it
# marks any class that names `Protocol` among its bases.
_OBJECT_PROTOCOL = abc.ABCMeta.__new__(
    _PoopProtocolMeta,
    "object",
    (Object, typing.Protocol),
    {"__slots__": (), "__module__": "builtins", "__qualname__": "object"},
)


def _is_poop(base: object) -> bool:
    return isinstance(base, type) and issubclass(base, Object)


def poop_bases(*bases: object) -> tuple[object, ...]:
    """`bases`, with `Object` added where none of them extends it."""
    resolved = types.resolve_bases(bases)
    if any(isinstance(base, enum.EnumType) for base in resolved):
        # `class Color(str, Enum)`: a bare builtin name is a class whose
        # metaclass answers a call with the converter, and an enum's answers
        # it with a member, so the wrapper behind the name is mixed in.
        return tuple(unalias(base) for base in resolved)
    if any(_is_poop(base) for base in resolved):
        return bases
    if typing.Protocol in resolved:
        return (_OBJECT_PROTOCOL, *bases)
    return (*bases, Object)
