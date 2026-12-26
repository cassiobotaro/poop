"""A message as a descriptor: a method read off an object answers a block.

A descriptor, not an `Object.__getattribute__`, which would put a Python frame
on *every* attribute read in the language, including the library's own
`self._value`, to wrap the few reads that are a public bound method
(`doc/adr/0041-a-method-is-a-block-read-through-a-message-descriptor.md`).
Each public method is a `message`, a non-data descriptor installed where the
class is built (`PoopMeta.__new__`, and `_Mixin.__init_subclass__` for the
shared mixins, which are not `PoopMeta` classes). A `_`-name or a dunder is
never a message and resolves at C speed; a public read binds through the
original entry and wraps the result in a `_MethodBlock` whenever it is a
method: a bound method (an instance method off an instance, a `classmethod`
off either side) or a `staticmethod`'s function off either side, so
`str.maketrans.print()` answers `<block>` as `str.get_attr("maketrans")` does.
The one read left raw is a plain instance method off the class, which
`PoopMeta.__getattribute__` refuses by testing for a `FunctionType`.

Non-data on purpose, like `Block.__get__`: consulted for a class attribute,
skipped for a name found in an instance's `__dict__`, so a block a user class
holds as state still reads back as itself.

`__func__` holds the innermost function, the convention `classmethod` and
`staticmethod` set, so `cloak._rename_own_functions` unwraps a `message` with
the `getattr(attr, "__func__", attr)` it already has. `_entry` holds what the
class body wrote — the function, or the `classmethod`/`staticmethod` around
it — and is what binding goes through.
"""

from types import FunctionType, MethodType
from typing import TYPE_CHECKING, Any, cast

from poop.types._selectors import is_message

# circular: block imports Object, which imports meta, which imports this.
# Resolved on the first message a program sends, a plain global after that.
lazy from poop.types.block import _MethodBlock

if TYPE_CHECKING:
    from collections.abc import Mapping

# What a class body may write for a public method: the function, or the
# `classmethod`/`staticmethod` around one. All three bind through `__get__`.
type _Entry = FunctionType | classmethod[Any, Any, Any] | staticmethod[Any, Any]

# A bound method, or a `staticmethod`'s plain function: both are methods a
# program reads off an object, and both wrap.
type _Method = MethodType | FunctionType


class message:  # noqa: N801 — read as a word, like `class_side`
    """One public method of a POOP class, binding as the entry did."""

    __slots__ = ("__func__", "_entry")

    def __init__(self, entry: _Entry) -> None:
        self._entry = entry
        self.__func__ = getattr(entry, "__func__", entry)

    @property
    def __isabstractmethod__(self) -> bool:
        """Whether `Abc.abstractmethod` marked the entry (ADR 269)."""
        return bool(getattr(self._entry, "__isabstractmethod__", False))

    def __get__(self, instance: object, owner: type | None = None) -> Any:  # noqa: ANN401 — a bound method of any shape
        bound = self._entry.__get__(instance, owner)
        if type(bound) is MethodType:
            return _MethodBlock(bound)
        if isinstance(self._entry, staticmethod):
            # No receiver to name in an arity sentence: hand over the class
            # it was read through instead.
            read_off = owner if owner is not None else type(instance)
            return _MethodBlock(cast("_Method", bound), read_off)
        return bound


def _is_plain_function_entry(entry: object) -> bool:
    return type(getattr(entry, "__func__", entry)) is FunctionType


def messages_in(namespace: Mapping[str, object]) -> dict[str, message]:
    """The entries of a class body that become `message`s, wrapped.

    A public name (`is_message`) whose entry is a function, or a
    `classmethod`/`staticmethod` around one. A `property`, a `class_side`, a
    `Block` installed by `set_attr` and a plain value are left as they are.
    """
    return {
        name: message(cast("_Entry", entry))
        for name, entry in namespace.items()
        if is_message(name)
        and not isinstance(entry, message)
        and _is_plain_function_entry(entry)
    }


def instance_only(entry: object) -> bool:
    """Whether a class-dict entry is one only an instance answers.

    A plain method or a `property`: `PoopMeta.__getattribute__` refuses
    either read off the class, where `type` would hand out the unbound
    function or the `property` object itself. A `classmethod`, `staticmethod`
    or `class_side` keeps answering class-side. A `message` is asked about
    what it wraps.
    """
    if isinstance(entry, message):
        entry = entry._entry
    if isinstance(entry, property):
        # A `Setting` whose default Python keeps on the class answers there too.
        return not getattr(entry, "on_the_class", False)
    return type(entry) is FunctionType
