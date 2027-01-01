"""`Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag` and `auto`: Python's `enum`.

The module is injected as the six names a Python program imports from it
(`doc/adr/0103-enum-is-injected-as-the-six-names-a-program-imports-from-it.md`),
because an enum is declared by subclassing, and a base class read off a module
object (`class Color(Enums.Enum)`) has no Python equivalent. `Enum` also
answers for the module, `@Enum.unique` as `@enum.unique`
(`doc/adr/0357-enum-answers-unique-verify-member-and-nonmember.md`), all but
`global_enum`, which binds names for the program (ADR 358).

Each base is a real `enum` class, built through a metaclass that is both
`PoopMeta` and `enum.EnumType`: members are the instances `enum` makes, so
lookup by value, aliases, `auto` and the `Flag` algebra are CPython's, and a
member answers POOP's messages because `Object` is in its MRO. `IntEnum`,
`StrEnum` and `IntFlag` mix in `Int` and `Str`, so a member is a POOP number or
text and answers that type's messages.
"""

import enum
import operator
from functools import wraps
from types import FunctionType
from typing import TYPE_CHECKING, Any, cast, final, override

from poop.types import mirrors
from poop.types._alias import _AliasMeta, unalias, value_builder
from poop.types._bridge import to_poop, to_python
from poop.types._iterable_mixin import _IterableMixin
from poop.types._message import article
from poop.types._mixin import _Mixin
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._taken import walked
from poop.types._unwrap import _is_absent
from poop.types._value_first import give_value, holds_value_first
from poop.types.block import Block
from poop.types.boolean import to_boolean
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import entries_of
from poop.types.meta import (
    _answering_a_coroutine,
    _answering_a_generator,
    class_side,
    class_side_attribute,
    written_qualname,
)
from poop.types.named_tuple import _NamedTuple
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Sequence

    from poop.types.boolean import Boolean
    from poop.types.list_iterator import ListIterator
    from poop.types.none import NoneClass


def _next_value(hook: Callable[..., object]) -> Callable[..., object]:
    """A program's `_generate_next_value_`, handed POOP values.

    `enum` calls it with the natives it works on: the member's name, `1`, how
    many members came before and the list of their values.
    """

    @wraps(hook)
    def send(*args: object) -> object:
        return hook(*(_answer(arg) for arg in args))

    return send


def _missing(hook: Callable[..., object]) -> Callable[..., object]:
    """A program's `_missing_`, handed the value as POOP's.

    `none` is how it says no member answers for the value, which `enum` reads
    as `None`.
    """

    @wraps(hook)
    def send(cls: type, value: object) -> object:
        answered = hook(cls, _answer(value))
        return None if answered is none else answered

    return send


_HOOKS = {"_generate_next_value_": _next_value, "_missing_": _missing}


class _Body(enum.EnumDict):
    """An enum's class body, which `enum` reads as it is written.

    An `auto()` is replaced as its line runs, by the `_generate_next_value_`
    written above it, so the hook is adapted where it is assigned.
    """

    def __init__(self, cls_name: str) -> None:
        super().__init__(cls_name)
        # The names given an `Enum.nonmember`, which `enum` unwraps as it
        # stores: `_write_body` could not tell them from members otherwise.
        self._left_out: set[str] = set()

    @override
    def __setitem__(self, key: str, value: Any) -> None:
        if isinstance(value, enum.nonmember):
            self._left_out.add(key)
        elif isinstance(value, enum.member):
            value = enum.member(_as_member(value.value))
        # A program's alone: the ones above are written for `enum`.
        if key in _HOOKS and self.get("__module__") == "__poop__":
            adapted = _HOOKS[key]
            if isinstance(value, (staticmethod, classmethod)):
                value = type(value)(adapted(value.__func__))
            elif callable(value):
                value = adapted(value)
        elif isinstance(value, Tuple):
            value = _native_autos(value)
        elif isinstance(value, type) and _written_inside(
            value, cast("Any", self)._cls_name
        ):
            # A class written in the body stays a class, as in Python, where
            # `enum` reads `Outer.Inner` from the name POOP shortens.
            value = enum.nonmember(value)
        elif key in {"_order_", "_ignore_"}:
            # `enum` splits a native `str`, and looks names up in a list of them.
            value = to_python(value)
        super().__setitem__(key, value)


def _native_autos(value: object) -> object:
    """`auto(), "label"` as a `tuple`, inside which `enum` replaces the `auto`."""
    if isinstance(value, Tuple) and any(isinstance(item, enum.auto) for item in value):
        if isinstance(value, _NamedTuple):
            # `enum` builds the replaced one with the class of this.
            return type("tuple", (_Kept,), {"kind": type(value)})(value._items)
        return value._items
    return value


def _as_member(value: object) -> object:
    """What `Enum.member` was handed, as the value of a member.

    A method is one as a block: the rest of the class body's methods are
    adapted once it is written, and `enum` refuses a second write to a member.
    """
    if isinstance(value, (FunctionType, staticmethod)):
        function = getattr(value, "__func__", value)
        adapted = _answering_a_generator(_answering_a_coroutine(function))
        return Block(cast("Callable[..., object]", adapted))
    return _native_autos(value)


def _written_inside(value: type, enum_name: str) -> bool:
    qualname = written_qualname(value)
    inside = f"{enum_name}.{value.__name__}"
    return qualname == inside or qualname.endswith(f".{inside}")


def _member_builder(
    bases: tuple[type, ...], *, flag: bool
) -> Callable[..., object] | None:
    """The `__new__` of an enum that mixes a builtin in, or `None` for another.

    What a member is assigned is the arguments of the builtin's constructor,
    as in Python: `A = "10", 2` is the `int` 2 in an `int` enum.
    """
    found = next(filter(None, map(value_builder, bases)), None)
    if found is None or any(map(_instance_kind, bases)):
        return _instance_builder(bases)
    wrapper, build = found
    # `class Level(Celsius, Enum)` over a program's `class Celsius(int)`: the
    # value is a `Celsius`, as in Python.
    kept = next(
        (k for base in bases for k in base.__mro__ if _holds_a_value(k)),
        wrapper,
    )

    def __new__(cls: type, *args: object) -> object:  # noqa: N807 — installed as the enum's
        made: Any = object.__new__(cls)
        if wrapper is Tuple:
            # A `tuple` enum's value is the one argument, not several.
            args = (args,)
        elif (
            issubclass(cls, StrEnum) and len(args) == 1 and not isinstance(args[0], Str)
        ):
            raise mirrors.TypeError(
                f"{args[0]!r} is not a str, as a StrEnum's value is"
            )
        value = build(made, *map(_answer, args))
        if kept.__module__ == "__main__":
            value = kept(*map(_answer, args))
        made._value_ = _member_value(value, flag=flag)
        return made

    return __new__


def _instance_builder(bases: tuple[type, ...]) -> Callable[..., object] | None:
    """The `__new__` of an enum over a class such as `Date` or a dataclass.

    The value is an instance of that class, built from what the member is
    assigned, as in Python: `NEW_YEAR = 2020, 1, 1` is a `Date`.
    """
    kind = next(filter(None, map(_instance_kind, bases)), None)
    if kind is None:
        return None

    def __new__(cls: type, *args: object) -> object:  # noqa: N807 — installed as the enum's
        given = tuple(map(_answer, args))
        own = kind.__new__ is not object.__new__
        build: Any = kind.__new__ if own else object.__new__
        made = build(cls, *given) if own else build(cls)
        made._value_ = kind(*given)
        if holds_value_first(kind):
            give_value(made, kind, *given)
        return made

    return __new__


def _instance_kind(base: type) -> type | None:
    """The class `enum` takes for the type of the members' values, or `None`.

    A class of the library that is built, or a program's dataclass; or else
    the program's class that extends one.
    """
    above = None
    holder = value_builder(base)
    for klass in base.__mro__:
        if klass in Object.__mro__ or isinstance(klass, enum.EnumType):
            break
        if holder is not None and klass is holder[0]:
            # A builtin, which `value_builder` builds.
            break
        above = above or klass
        library = klass.__module__ == "builtins" and "__init__" in vars(klass)
        if library or (holder is None and "__dataclass_fields__" in vars(klass)):
            return above
    return None


def _write_body(
    fresh: enum.EnumDict,
    body: Any,  # noqa: ANN401 — enum's private `_EnumDict`
    bases: tuple[type, ...],
) -> None:
    """Write `body` into `fresh`, its members' values as `enum` reads them."""
    flag = _is_flag(bases)
    program = body.get("__module__") == "__poop__"
    builder = _member_builder(bases, flag=flag) if program else None
    for key, entry in body.items():
        if key in body._member_names:
            # Marked, since a function or a class is one only by `Enum.member`.
            fresh[key] = enum.member(
                _member_value(entry, flag=flag and builder is None)
            )
        elif isinstance(entry, type) or key in body._left_out:
            # What was left out of the members once is left out again.
            fresh[key] = enum.nonmember(entry)
        else:
            fresh[key] = entry
    if builder is not None and "__new__" not in body:
        fresh["__new__"] = builder
        built = not any(map(_instance_kind, bases)) and any(map(value_builder, bases))
        if built and not _initialized_by_program(bases, body):
            fresh["__init__"] = _built_already


def _built_already(_self: object, *_args: object) -> None:
    """The `__init__` of a member whose `__new__` gave it its value."""


def _initialized_by_program(bases: tuple[type, ...], classdict: Any) -> bool:  # noqa: ANN401 — enum's private `_EnumDict`
    return "__init__" in classdict or any(
        "__init__" in vars(klass) and klass.__module__ == "__main__"
        for base in bases
        for klass in base.__mro__
    )


def _is_flag(bases: tuple[type, ...]) -> bool:
    return any(isinstance(base, type) and issubclass(base, enum.Flag) for base in bases)


def _members(cls: EnumType) -> List:
    """The canonical members, whatever a member is named: `list` may be one."""
    return List(*cast("Iterable[Object]", enum.EnumType.__iter__(cls)))


def _of_its_members(name: str) -> class_side[Any, ..., Any]:
    """A message of the collection protocol, sent to an enum's members.

    A member of the same name stands in front of it, as it does in Python.
    """

    def send(cls: Any, /, *args: object, **kwargs: object) -> object:  # noqa: ANN401 — `class_side` is generic over it
        return getattr(_members(cls), name)(*args, **kwargs)

    return class_side(send)


# `list` is a message of the class below.
type _Names = list[str]


def _inherited(cls: type, name: str) -> object:
    """What an enum other than `Enum` answers to a name of the `enum` module.

    `Enum` is what a program has in `enum`'s place, and an enum that extends it
    inherits none of the module's names, as in Python: it answers a member or
    a value of its own, or nothing.
    """
    if any(name in vars(klass) for klass in cls.__mro__):
        return type.__getattribute__(cls, name)
    raise mirrors.AttributeError(name)


class _module_message[C, **P, R](class_side[C, P, R]):  # noqa: N801 — as `class_side`
    """A function of the `enum` module, answered by `Enum` alone."""

    __slots__ = ()

    @override
    def __get__(self, cls: Any, metacls: type) -> Any:
        if cls is None or cls is Enum:
            return super().__get__(cls, metacls)
        return _inherited(cls, self._name)


class _module_attribute[C, R](class_side_attribute[C, R]):  # noqa: N801 — as `class_side`
    """A class or a constant of the `enum` module, answered by `Enum` alone."""

    __slots__ = ()

    @override
    def __get__(self, cls: Any, metacls: type) -> Any:
        if cls is None or cls is Enum:
            return super().__get__(cls, metacls)
        return _inherited(cls, self._name)


class EnumType(_AliasMeta, enum.EnumType, name="EnumType"):
    """The class side of an enum: its members, counted, walked and looked up.

    Python asks an enum class with builtins and operators, `len(Color)`,
    `for c in Color`, `Color["RED"]`, `Color.RED in Color`; POOP sends the
    messages those builtins are banned in favour of, so each is a class-side
    message here, as `class_side` makes `name` one on every class.
    """

    @override
    @classmethod
    def __prepare__(
        metacls,  # noqa: N804 — `enum`'s own names, which a caller may write
        cls: str,
        bases: tuple[type, ...],
        **kwds: Any,
    ) -> enum.EnumDict:
        body = _Body(cls)
        # What the enum below hands down is adapted already.
        for key, value in super().__prepare__(cls, bases, **kwds).items():
            enum.EnumDict.__setitem__(body, key, value)
        return body

    def __new__[M: EnumType](
        mcls: type[M],
        name: str,
        bases: tuple[type, ...],
        classdict: Any,  # noqa: ANN401 — enum's private `_EnumDict`
        /,
        **kwargs: object,
    ) -> M:
        # Two kinds of member value reach `enum` as a native, and the dict is
        # rebuilt rather than written into, because `enum`'s refuses a second
        # assignment to a member name. A `Tuple` is unpacked into the
        # arguments of the enum's `__init__` only when it is a `tuple`
        # (`EARTH = (5.97, 6.37)`), so it becomes one, of POOP elements. A
        # `Flag` computes with its values as integers (`|`, `&`, `~` and the
        # combinations they make) and tests them with `isinstance(value,
        # int)`, which an `Int` is not, so its members hold the native.
        members = getattr(classdict, "_member_names", None)
        if members:
            # `enum`'s own dict: this body's hooks are adapted already.
            fresh = enum.EnumType.__prepare__(name, bases, **kwargs)
            _write_body(fresh, classdict, bases)
            classdict = fresh
        enum_class = super().__new__(mcls, name, bases, classdict, **kwargs)
        if enum_class.__module__ == "__main__" and _mixes_a_value(bases):
            _print_as_member(enum_class)
        # `enum` gives every `Flag` its own `|`, `&` and `^` unless the class
        # body wrote them, and `Flag`'s take an `int` only when the members'
        # type is `int`, which for an `IntFlag` is `Int`, not `int`.
        # A program's own `class Perm(int, Flag)` computes as an `IntFlag` does.
        if "IntFlag" in globals() and issubclass(enum_class, Int) and _is_flag(bases):
            for operator_name in _INT_FLAG_OPERATORS:
                if operator_name not in classdict:
                    type.__setattr__(
                        enum_class, operator_name, vars(IntFlag)[operator_name]
                    )
            invert = next(
                vars(k)["bit_invert"]
                for k in enum_class.__mro__
                if "bit_invert" in vars(k)
            )
            if invert is vars(Int)["bit_invert"]:
                type.__setattr__(enum_class, "bit_invert", vars(Flag)["bit_invert"])
        return enum_class

    def __call__(
        cls,
        value: object,
        names: object = MISSING,
        /,
        *values: object,
        type: object = None,  # noqa: A002 — `enum`'s own parameter name
        start: object = 1,
        boundary: object = None,
    ) -> Any:  # noqa: ANN401 — a member, or a new enum class
        """`Color(2)` finds a member by value; `Enum("Color", "RED GREEN")` builds one.

        CPython's refusal of a value no member holds, `5 is not a valid
        Color`, is raised as the mirror `except_(ValueError, …)` catches.
        """
        if cls._member_map_:
            if names is not MISSING:
                # `Planet(3, 4)` looks the tuple up, as Python's does.
                value = Tuple(
                    cast("Object", value),
                    *cast("tuple[Object, ...]", (names, *values)),
                )
            try:
                found = enum.EnumType.__call__(cls, _native_key(cls, value))
                # A flag that ejects answers the number, which is no member.
                return found if isinstance(found, enum.Enum) else to_poop(found)
            except ValueError as exc:
                reraise_programs_own(exc)
                raise mirrored_value_error(exc) from None
        if not isinstance(value, Str) or names is MISSING:
            raise mirrors.TypeError(
                f"{cls.__name__} has no members to look up; to build an enum, "
                f'send it a name and its members, as in {cls.__name__}("Color", "RED GREEN")'
            )
        return enum.EnumType.__call__(
            cls,
            str(value),
            cast("Any", _names(names)),
            module="__main__",
            qualname=str(value),
            type=None if _is_absent(type) else _mixed_in(type),
            start=cast("Any", to_python(start)),
            boundary=_native_boundary(boundary),
        )

    def _add_member_(cls, name: str, member: enum.Enum) -> None:
        """Keep, under a member's name, what the member itself answers to it.

        `class Field(Enum): name = "n"` has a member called `name`, and
        `Field.name.name` is still its name. `enum` keeps the attribute for the
        members it finds one in; a mirror's answers POOP values.
        """
        super()._add_member_(name, member)  # ty: ignore[missing-attribute]
        redirect = vars(cls).get(name)
        if isinstance(redirect, enum.property):
            answer = next(vars(k)[name] for k in cls.__mro__[1:] if name in vars(k))
            if hasattr(answer, "__get__"):
                redirect.fget = lambda held: answer.__get__(held, type(held))

    def __dir__(cls) -> _Names:
        names = super().__dir__()
        if cls is Enum:
            return names
        absent = {
            name
            for name, entry in vars(EnumType).items()
            if isinstance(entry, (_module_message, _module_attribute))
        }
        return [name for name in names if name not in absent or name in vars(cls)]

    @_module_message
    def unique(cls, enumeration: object, /) -> object:
        """`@Enum.unique`: refuse an enum in which two names share a value."""
        if not isinstance(enumeration, enum.EnumType):
            raise mirrors.AttributeError(
                f"#unique expects an enum, got {_described(enumeration)}"
            )
        _refuse_aliases(enumeration, "duplicate values")
        return enumeration

    @_module_attribute
    def verify(cls) -> type:
        return verify

    @_module_attribute
    def member(cls) -> type:
        return member

    @_module_attribute
    def nonmember(cls) -> type:
        return nonmember

    @_module_attribute
    def EnumCheck(cls) -> type:
        return EnumCheck

    @_module_attribute
    def UNIQUE(cls) -> object:
        return EnumCheck.UNIQUE

    @_module_attribute
    def CONTINUOUS(cls) -> object:
        return EnumCheck.CONTINUOUS

    @_module_attribute
    def NAMED_FLAGS(cls) -> object:
        return EnumCheck.NAMED_FLAGS

    @_module_message
    def show_flag_values(cls, value: object, /) -> List:
        """`Enum.show_flag_values(flags)`: the powers of two `flags` is made of."""
        number = to_python(value._value_ if isinstance(value, enum.Enum) else value)
        if not isinstance(number, int):
            raise mirrors.TypeError(
                f"#show_flag_values expects a flag or an int, got {_described(value)}"
            )
        try:
            return List(*map(Int, enum.show_flag_values(number)))
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrored_value_error(exc) from None

    @_module_attribute
    def FlagBoundary(cls) -> type:
        return FlagBoundary

    @_module_attribute
    def STRICT(cls) -> object:
        return FlagBoundary.STRICT

    @_module_attribute
    def CONFORM(cls) -> object:
        return FlagBoundary.CONFORM

    @_module_attribute
    def EJECT(cls) -> object:
        return FlagBoundary.EJECT

    @_module_attribute
    def KEEP(cls) -> object:
        return FlagBoundary.KEEP

    find = _of_its_members("find")
    all = _of_its_members("all")
    any = _of_its_members("any")
    map = _of_its_members("map")
    filter = _of_its_members("filter")
    filter_false = _of_its_members("filter_false")
    reduce = _of_its_members("reduce")
    sum = _of_its_members("sum")
    min = _of_its_members("min")
    max = _of_its_members("max")
    sorted = _of_its_members("sorted")
    enumerate = _of_its_members("enumerate")
    zip = _of_its_members("zip")
    reversed = _of_its_members("reversed")

    @class_side
    def len(cls) -> Int:
        return Int(enum.EnumType.__len__(cls))

    @class_side
    def list(cls) -> List:
        return _members(cls)

    @class_side
    def iter(cls) -> ListIterator:
        return _members(cls).iter()

    @class_side
    def do(cls, block: Callable[[object], object] | MISSING = MISSING) -> NoneClass:
        _members(cls).do(block)
        return none

    @class_side
    def at(cls, name: object) -> Object:
        """`Color["RED"]`: the member under a name, aliases included."""
        if not isinstance(name, Str):
            raise mirrors.TypeError(
                f"#at expects a member's name as a str, got {_kind(name)}"
            )
        try:
            return cast("Object", cls.__members__[str(name)])
        except KeyError as exc:
            reraise_programs_own(exc)
            raise mirrors.KeyError(str(name)) from None

    @class_side
    def includes(cls, value: object) -> Boolean:
        """`x in Color`: a member, or a value one of the members holds.

        `includes`, as every collection answers and `no_in` names; `contains`
        answers the same (`doc/adr/0288-an-enum-and-a-flag-answer-includes.md`).
        """
        return to_boolean(enum.EnumType.__contains__(cls, _native_key(cls, value)))

    @class_side
    def contains(cls, value: object) -> Boolean:
        """`x in Color`, under the name it had before `includes`."""
        return cls.includes(value)

    @class_side
    def members(cls) -> List:
        """`Color.__members__`'s names, aliases included, in definition order."""
        return List(*(Str(name) for name in cls.__members__))


def _mixes_a_value(bases: tuple[type, ...]) -> bool:
    """Whether a program's enum names a value's class itself: `(str, Enum)`.

    `IntEnum` and the rest, built here, print as their values and pass that
    on to what extends them, as Python's do.
    """
    return any(map(_holds_a_value, bases))


def _holds_a_value(cls: type) -> bool:
    return not isinstance(cls, enum.EnumType) and (
        value_builder(cls) is not None or _instance_kind(cls) is not None
    )


def _mixed_in(value: object) -> Any:  # noqa: ANN401 — `enum` takes a class and its stubs say more
    """`Enum("Level", "LOW HIGH", type=int)`'s `type`: a class the members extend."""
    if isinstance(value, type):
        return unalias(value)
    raise mirrors.TypeError(f"an enum's type must be a class, got {_kind(value)}")


def _format_as_text(self: object, spec: str) -> str:
    return format(str(self), spec)


def _print_as_member(cls: EnumType) -> None:
    """Print a member of `cls` as an enum's, not as the value mixed in.

    `enum` does this for the classes it knows hold a value, which it tells by
    a `__new__` POOP's do not write.
    """
    slots = {
        "__str__": Enum.__str__,
        "__repr__": Enum.__repr__,
        "__format__": _format_as_text,
    }
    for slot, method in slots.items():
        holder = next((k for k in cls.__mro__ if slot in vars(k)), None)
        if holder is not None and (
            holder.__module__ != "__main__" or _holds_a_value(holder)
        ):
            written = next(
                (
                    vars(k)[slot]
                    for k in cls.__mro__
                    if slot in vars(k) and isinstance(k, EnumType) and k is not cls
                ),
                method,
            )
            type.__setattr__(cls, slot, written)


def _native_boundary(boundary: object) -> Any:  # noqa: ANN401 — `enum` tells a boundary by identity
    if _is_absent(boundary):
        return None
    if isinstance(boundary, FlagBoundary):
        return enum.FlagBoundary[boundary._name_]
    return boundary


def _names(names: object) -> object:
    """The functional API's members as `enum` reads them: text, or names, or pairs.

    A value stays POOP's own, as a class body has it.
    """
    native = to_python(names)
    if isinstance(native, str):
        return native
    if (members := entries_of(names)) is not None:
        return {to_python(name): value for name, value in members.items()}
    if (given := walked(names)) is not None:
        items = [_pair(item) for item in given]
        # Python numbers the names of a list or a tuple alone.
        if isinstance(native, (list, tuple)) or not any(
            isinstance(item, str) for item in items
        ):
            return items
    raise mirrors.TypeError(
        f"an enum's members are a str of names, a list of names, "
        f"(name, value) pairs, or a dict, got {_kind(names)}"
    )


def _pair(item: object) -> object:
    if isinstance(item, (List, Tuple)) and item._items:
        name, *values = item._items
        return (to_python(name), *values)
    return to_python(item)


class _Kept(tuple[Any, ...]):
    """A member's value of a kind of `tuple`, such as a named one's, unpacked.

    `enum` unpacks a `tuple` into the arguments of `__init__`, and a program
    reads the value back as the object its class body wrote.
    """

    kind: type[_NamedTuple]
    poop: Tuple | None = None

    def answer(self) -> Tuple:
        if self.poop is None:
            self.poop = self.kind.make(Tuple(*(_as_object(item) for item in self)))
        return self.poop


def _as_object(item: object) -> Object:
    return cast("Object", to_poop(item))


def _member_value(entry: object, *, flag: bool) -> object:
    if flag:
        return to_python(entry)
    if type(entry) is Tuple:
        return entry._items
    if isinstance(entry, Tuple):
        kept = _Kept(entry._items)
        kept.poop = entry
        return kept
    return entry


def _answer(value: object) -> object:
    """A member's value as POOP: a `Tuple` again, or the native wrapped."""
    if isinstance(value, _Kept):
        return value.answer()
    if type(value) is tuple:
        return Tuple(*(cast("Object", to_poop(element)) for element in value))
    return to_poop(value)


def value_of(member: enum.Enum) -> object:
    """What `member.value` answers, whatever a program's `value` does."""
    return _answer(member._value_)


def _described(value: object) -> str:
    """`value` as a refusal names it: a class by its own name."""
    if isinstance(value, type):
        return f"the class {value.__name__}"
    return article(type(value).__name__)


def _refuse_aliases(enumeration: enum.EnumType, found: str) -> None:
    """Refuse a second name for a member, in the words of `enum`.

    Its own check compares a name with `member.name`, a `str` of POOP's that no
    native one equals.
    """
    aliases = [
        f"{name} -> {canonical}"
        for name, held in enumeration.__members__.items()
        if name != (canonical := cast("enum.Enum", held)._name_)
    ]
    if aliases:
        raise mirrors.ValueError(
            f"{found} found in {enumeration!r}: {', '.join(aliases)}"
        )


def _of_natives(enumeration: enum.EnumType) -> Any:  # noqa: ANN401 — `verify` takes a class of its own type
    """An enum of Python's with the names and values of `enumeration`.

    `enum` counts through the values with `range` and tells the missing ones
    by their hash, so it checks the numbers rather than POOP's.
    """
    members = {
        name: enum.member(to_python(cast("enum.Enum", held)._value_))
        for name, held in enumeration.__members__.items()
    }
    if issubclass(enumeration, enum.Flag):
        return enum.Flag(enumeration.__name__, cast("Any", members), boundary=enum.KEEP)
    return enum.Enum(enumeration.__name__, cast("Any", members))


def _kind(value: object) -> str:
    return f"{type(value).__name__}"


def _native_key(cls: type, value: object) -> object:
    # A `Flag`'s members hold native integers and a tuple's a native tuple of
    # POOP elements (`_member_value`); every other member holds the POOP value
    # its class body wrote, which `Int` and `Str` hash and compare as their
    # natives do.
    if isinstance(value, Tuple) and not isinstance(value, enum.Enum):
        return value._items
    if not issubclass(cls, enum.Flag) or isinstance(value, cls):
        return value
    if isinstance(value, Int):
        # Another enum's member too, which an `int` enum's member is an `int` for.
        return operator.index(value)
    if not isinstance(value, enum.Enum):
        return to_python(value)
    return value


class _MemberMixin(_Mixin):
    """The messages every member answers, shared by `Enum` and `Flag`."""

    __slots__ = ()

    @property
    def name(self) -> Str | NoneClass:
        name = cast("enum.Enum", self)._name_
        return none if name is None else Str(name)

    @property
    def value(self) -> object:
        return value_of(cast("enum.Enum", self))

    def _add_alias_(self, name: object) -> NoneClass:
        """Another name for the member, given inside the class body."""
        raw = to_python(name)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                f"#_add_alias_ takes a name as a str, got {_described(name)}"
            )
        try:
            cast("Any", type(self))._add_member_(raw, self)
        except NameError as exc:
            reraise_programs_own(exc)
            raise mirrors.NameError(str(exc)) from None
        return none

    def _add_value_alias_(self, value: object) -> NoneClass:
        """Another value that finds the member, given inside the class body."""
        kind = type(self)
        try:
            enum.Enum._add_value_alias_(
                cast("enum.Enum", self),
                _member_value(value, flag=issubclass(kind, enum.Flag)),
            )
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrors.ValueError(str(exc)) from None
        return none

    def __dir__(self) -> list[str]:
        # `enum.Enum.__dir__` reads `type(self).mro()`, which `PoopMeta`
        # refuses to a program and so to every message it sends.
        return [*object.__dir__(self)]


# `name` and `value` are read-only attributes, as `enum` declares them
# (ADR 114: a Python attribute is an attribute).
class Enum(_MemberMixin, Object, enum.Enum, metaclass=EnumType, name="Enum"):  # ty: ignore[incompatible-property-override]
    """Python's `Enum`: `class Color(Enum): RED = auto()`."""

    # `Color.RED` prints as Python's `str` spells it, and as the program
    # writes it, which is also what `repr` answers (ADR 10).
    __slots__ = ()

    def __str__(self) -> str:
        return enum.Enum.__str__(self)

    def __repr__(self) -> str:
        return enum.Enum.__str__(self)

    def __hash__(self) -> int:
        return enum.Enum.__hash__(self)

    @staticmethod
    def _generate_next_value_(
        name: str, start: int, count: int, last_values: Sequence[Any]
    ) -> object:
        natives = [to_python(value) for value in last_values]
        return to_poop(enum.Enum._generate_next_value_(name, start, count, natives))


class IntEnum(Int, Enum, name="IntEnum"):
    """Python's `IntEnum`: every member is an `int` and answers as one."""

    __slots__ = ()


class StrEnum(Str, Enum, name="StrEnum"):
    """Python's `StrEnum`: every member is a `str`; `auto()` is its name, lowered."""

    __slots__ = ()

    def __repr__(self) -> str:
        # `Str` writes its own, which `Int` leaves to what follows it.
        return Enum.__repr__(self)

    @staticmethod
    def _generate_next_value_(name: str, *_: object) -> object:
        return Str(name.lower())


class Flag(
    _MemberMixin,
    _IterableMixin[Object],
    Object,
    enum.Flag,
    metaclass=EnumType,
    name="Flag",
):  # ty: ignore[incompatible-property-override]
    """Python's `Flag`: members combine with `|`, `&`, `^` and `~`."""

    __slots__ = ()

    def __str__(self) -> str:
        return enum.Flag.__str__(self)

    def __repr__(self) -> str:
        return enum.Flag.__str__(self)

    def __hash__(self) -> int:
        return enum.Flag.__hash__(self)

    @staticmethod
    def _generate_next_value_(
        name: str, start: int, count: int, last_values: Sequence[Any]
    ) -> object:
        natives = [to_python(value) for value in last_values]
        return enum.Flag._generate_next_value_(name, start, count, natives)

    @classmethod
    def _missing_(cls, value: object) -> object:
        # The combinations `|` and `~` make are built by `enum` with
        # `_member_type_.__new__`, which for an `int` sets the number and for
        # `Int`, which keeps it in a slot its `__init__` fills, sets nothing.
        # The number is the member's `_value_`, not `value`: `Bits(-1)` is
        # every bit `Bits` defines, `3` for two members, as Python answers.
        member = super()._missing_(value)
        if isinstance(member, Int) and not hasattr(member, "_value"):
            Int.__init__(member, cast("enum.Flag", member)._value_)
        return member

    def includes(self, other: object) -> Boolean:
        """`other in self`: whether every bit of `other` is set here (ADR 288)."""
        return self._holds(other, "includes")

    def contains(self, other: object) -> Boolean:
        """`other in self`, under the name it had before `includes`."""
        return self._holds(other, "contains")

    def _holds(self, other: object, selector: str) -> Boolean:
        if not isinstance(other, type(self)):
            raise mirrors.TypeError(
                f"#{selector} expects a {type(self).__name__}, got {_kind(other)}"
            )
        return to_boolean(enum.Flag.__contains__(self, other))

    def bit_invert(self) -> Flag:
        """`~flag`, which `no_invert` bans: the members `self` does not set."""
        return cast("Flag", enum.Flag.__invert__(self))

    def len(self) -> Int:
        """How many canonical members `self` combines, as `len` answers."""
        return Int(enum.Flag.__len__(self))

    def list(self) -> List:
        return List(*self)

    def __iter__(self) -> Iterator[Any]:
        return enum.Flag.__iter__(self)

    def iter(self) -> ListIterator:
        return self.list().iter()


def _int_flag_operator(
    combine: Callable[[int, int], int],
) -> Callable[[IntFlag, object], object]:
    """`|`, `&` or `^` between a member and a member or an `int`, as Python's."""

    def apply(self: IntFlag, other: object) -> object:
        if not isinstance(other, Int):
            return NotImplemented
        value = cast("enum.Flag", self)._value_
        return type(self)(combine(value, operator.index(other)))

    return apply


class IntFlag(Int, Flag, boundary=enum.KEEP, name="IntFlag"):
    """Python's `IntFlag`: a `Flag` whose members are `int`s.

    `Bits.A & 3` answers a `Bits` and `Bits.A.bit_invert()` the members `A`
    leaves out, as Python's `&` and `~` do, rather than `Int`'s plain numbers
    (`doc/adr/0279-an-int-flag-combines-with-an-int-as-python-s-does.md`).
    """

    __slots__ = ()

    __and__ = __rand__ = _int_flag_operator(operator.and_)
    __or__ = __ror__ = _int_flag_operator(operator.or_)
    __xor__ = __rxor__ = _int_flag_operator(operator.xor)

    def bit_invert(self) -> Flag:
        """`~flag`: the members `self` does not set, not `Int`'s `-n - 1`."""
        return cast("Flag", enum.Flag.__invert__(self))


_INT_FLAG_OPERATORS = (
    "__and__",
    "__rand__",
    "__or__",
    "__ror__",
    "__xor__",
    "__rxor__",
)


class auto(Object, enum.auto, name="auto"):  # noqa: N801 — Python's spelling
    """`auto()`: the member's value, chosen by the enum it is assigned in."""

    __slots__ = ()


class member(Object, enum.member, name="member"):  # noqa: N801 — Python's spelling
    """`Enum.member(value)`: a value of the class body that is a member.

    Written over a function or a class, which `enum` leaves out of the members.
    """

    __slots__ = ()


class nonmember(Object, enum.nonmember, name="nonmember"):  # noqa: N801 — Python's spelling
    """`Enum.nonmember(value)`: a value of the class body that is no member."""

    __slots__ = ()


class EnumCheck(StrEnum, name="EnumCheck"):
    """What `Enum.verify` checks an enum for."""

    __slots__ = ()

    CONTINUOUS = Str(enum.CONTINUOUS.value)
    NAMED_FLAGS = Str(enum.NAMED_FLAGS.value)
    UNIQUE = Str(enum.UNIQUE.value)


class FlagBoundary(StrEnum, name="FlagBoundary"):
    """What a flag does with the bits no member names."""

    __slots__ = ()

    STRICT = Str(enum.STRICT.value)
    CONFORM = Str(enum.CONFORM.value)
    EJECT = Str(enum.EJECT.value)
    KEEP = Str(enum.KEEP.value)


@final
class verify(Object, name="verify"):  # noqa: N801 — Python's spelling
    """`@Enum.verify(Enum.UNIQUE)`: refuse an enum that fails a check."""

    __slots__ = ("checks",)

    def __init__(self, *checks: object) -> None:
        self.checks = Tuple(*cast("tuple[Object, ...]", checks))

    def __call__(self, enumeration: object, /) -> object:
        if not isinstance(enumeration, enum.EnumType):
            refusal = (
                mirrors.TypeError
                if isinstance(enumeration, type)
                else mirrors.AttributeError
            )
            raise refusal(f"#verify expects an enum, got {_described(enumeration)}")
        for check in self.checks:
            if check is EnumCheck.UNIQUE:
                _refuse_aliases(enumeration, "aliases")
            elif isinstance(check, EnumCheck):
                native = enum.EnumCheck[check._name_]
                try:
                    enum.verify(native)(_of_natives(enumeration))
                except ValueError as exc:
                    reraise_programs_own(exc)
                    raise mirrored_value_error(exc) from None
        return enumeration
