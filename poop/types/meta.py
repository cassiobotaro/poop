"""The class side of POOP — classes are objects and answer messages.

Smalltalk's "everything is an object" includes classes: `Foo name`, `Foo
superclass` are ordinary messages to an ordinary object. Without this, POOP's
thesis would hold for instances only, and `Foo.print()` would answer a Python
binding failure — `Object.print() missing 1 required positional argument:
'self'`.
"""

import builtins
import operator
from functools import wraps
from inspect import isasyncgenfunction, iscoroutinefunction, isgeneratorfunction
from types import DynamicClassAttribute, FunctionType, MemberDescriptorType, MethodType
from typing import TYPE_CHECKING, Any, Never, Protocol, Self, cast, overload
from weakref import WeakKeyDictionary

from poop.types._attr_guard import _checked_name
from poop.types._cloak import cloak_callable
from poop.types._copying import COPY_SLOTS
from poop.types._descriptor import instance_only, message, messages_in
from poop.types._message import article
from poop.types._print import print_target
from poop.types._raised import reraise_programs_own
from poop.types._selectors import explain, is_dunder, is_message, not_understood
from poop.types._sentinel import MISSING
from poop.types._steps import Steps
from poop.types._unequal import unequal

# circular: every module below is built through `PoopMeta`, so none can be
# imported eagerly here; each resolves on first use, inside a method body.
lazy from poop.types import mirrors
lazy from poop.types._alias import unalias
lazy from poop.types._argument import a_block, a_text, fits, text_like
lazy from poop.types._bridge import to_python
lazy from poop.types._message import describe_operand
lazy from poop.types._settings import ClassValue, Setting
lazy from poop.types._unwrap import _is_absent, _unwrap_bool
lazy from poop.types.async_generator import async_generating
lazy from poop.types.block import _as_block, _MethodBlock
lazy from poop.types.boolean import false, to_boolean, true
lazy from poop.types.coroutine import Coroutine
lazy from poop.types.generator import Generator
lazy from poop.types.int import Int
lazy from poop.types.list import List
lazy from poop.types.none import none
lazy from poop.types.object import _PAIR, _PAIR_SWAPPED, MessageNotUnderstood, Object
lazy from poop.types.program_iterator import ProgramIterator
lazy from poop.types.slice import Slice
lazy from poop.types.string import Str, _template_refusal

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Sized

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple


class _Message[C, **P, R](Protocol):
    """A class-side message as written: a function over the class, with a name.

    `class_side` is generic over the three things the function says — the
    receiver it takes, the rest of its parameters and its answer — so a read
    of `Foo.name` is typed as the bound message, and `Foo.name()` as a `Str`.
    A `Callable` alone would lose the names `cloak_callable` rewrites, which
    is why this is a protocol rather than `Callable[Concatenate[C, P], R]`.
    """

    __name__: str
    __qualname__: str
    __module__: str

    def __call__(self, cls: C, /, *args: P.args, **kwargs: P.kwargs) -> R: ...


class class_side[C, **P, R]:  # noqa: N801 — read as a word at `@class_side`
    """Binds a metaclass method to the class, ahead of same-named instance ones.

    `Foo.print` would otherwise never reach the metaclass: looking an attribute
    up on a class searches the class's own MRO before the metaclass, so
    `Object.print` wins and answers an unbound function — the exact failure the
    class side exists to remove. `PoopMeta.__getattribute__` asks the class
    side first (`class_side_answer`), unless a class the program wrote holds a
    plain value under the name, which is then the class's own attribute, as in
    Python (ADR 277). Rebinding is refused by `PoopMeta.__setattr__` and
    `__delattr__`, with the same exception for a program's own value.

    Instances are unaffected: instance lookup never consults the metaclass, so
    `Foo().print()` still finds `Object.print`.

    `refuses` marks the descriptors that answer nothing but a refusal, so
    `__dir__` below can leave them out. A flag rather than a list of names in
    this module, for the reason `_EXEMPT` in `test_mirrored_raises.py` gives:
    a list has to be kept in step by hand, and a new refusal added without
    touching it would be advertised as a message.
    """

    __slots__ = ("_fn", "_name", "refuses")

    def __init__(self, fn: _Message[C, P, R], *, refuses: bool = False) -> None:
        self._fn = fn
        self.refuses = refuses
        # Filled by __set_name__, which Python calls for every descriptor in a
        # class body — the only place this decorator is ever used.
        self._name = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self._name = name
        # The one moment the function knows the message it answers. `cloak`
        # renames the functions in `vars(cls)` and unwraps `classmethod` /
        # `staticmethod` through `__func__`, but a `class_side` descriptor
        # keeps its function in `_fn` and `PoopMeta` is never cloaked at all —
        # so without this the class side, a documented user-facing surface,
        # would compose its wrong-arity errors from POOP's internal vocabulary:
        # `PoopMeta.name() takes 1 positional argument but 2 were given`, a
        # name a program cannot write and cannot reach. `Foo.print()` cannot be
        # named here, since one function is shared by every class and
        # `__qualname__` is fixed when the class body runs; `_MethodBlock`
        # names it at the call instead, where the class is in hand
        # (`_cpython_name`), so `int.hash(1)` blames `int.hash()`.
        cloak_callable(self._fn, name)

    @overload
    def __get__(self, cls: None, metacls: type) -> Self: ...
    @overload
    def __get__(self, cls: C, metacls: type) -> Callable[P, R]: ...
    def __get__(self, cls: C | None, metacls: type) -> Self | Callable[P, R]:
        if cls is None:
            return self
        method = MethodType(self._fn, cls)
        # CPython itself reads `mro` through here while it builds the class —
        # before `__mro__` exists, and before `block` can be imported at all.
        if getattr(cls, "__mro__", None) is None:
            return method
        # A `_MethodBlock`, the shape `Object.__getattribute__` answers for the
        # instance side: a `functools.partial` here would answer
        # `'functools.partial' object has no attribute 'print'` to
        # `int.name.print()`, and two reads of `Foo.name` would compare unequal.
        return _MethodBlock(method)

    if TYPE_CHECKING:
        # Seen by the type checker alone: a data descriptor, so `Foo.print` is
        # typed as the class side over `Object.print`, which is what
        # `PoopMeta.__getattribute__` answers at run time (ADR 277).
        def __set__(self, cls: type, value: object) -> None: ...
        def __delete__(self, cls: type) -> None: ...


class class_side_read_refusal[C, **P, R](class_side[C, P, R]):  # noqa: N801 — as `class_side`
    """A class-side refusal that fires on *read* rather than on call.

    `mro` and `raise_` are messages: a reader writes `Foo.mro()`,
    and a refusal in the body fires when the call reaches it. The names a
    mirror inherits from `BaseException` are *attributes* — `ValueError.args`
    is written with no parentheses anywhere — so a refusal waiting for a call
    never fires, and the read answers the descriptor object itself.

    Still a `class_side`, so `__dir__` drops it by the `refuses` flag it
    already reads and `__set__` keeps refusing the rebind.
    """

    __slots__ = ()

    @overload
    def __get__(self, cls: None, metacls: type) -> Self: ...
    @overload
    def __get__(self, cls: C, metacls: type) -> R: ...
    def __get__(self, cls: C | None, metacls: type) -> Self | R:
        if cls is None:
            return self
        return self._fn(cls)


def _rebound(name: str) -> Exception:
    """The refusal for assigning to or removing a message every class answers."""
    return mirrors.AttributeError(
        f"#{name} is answered by every class — it cannot be rebound"
    )


def _own_entry(cls: type, name: str) -> object | None:
    """The entry for `name` in the first MRO dict that holds it, or `None`.

    Read off the dicts rather than through `getattr`, which is what the
    `__getattribute__` below intercepts and what a refusing descriptor
    answers by raising. First in the MRO wins, as attribute lookup itself
    resolves.
    """
    for klass in type.__getattribute__(cls, "__mro__"):
        if name in vars(klass):
            return vars(klass)[name]
    return None


class class_side_attribute[C, R](class_side[C, [], R]):  # noqa: N801 — as `class_side`
    """A class-side name whose *read* answers, as a module's attribute does."""

    __slots__ = ()

    @overload
    def __get__(self, cls: None, metacls: type) -> Self: ...
    @overload
    def __get__(self, cls: C, metacls: type) -> R: ...
    def __get__(self, cls: C | None, metacls: type) -> Self | R:
        return self if cls is None else self._fn(cls)


def class_side_named(metacls: type, name: str) -> class_side | None:
    """The `class_side` descriptor answering `name` down the metaclass MRO.

    A refusing descriptor raises when asked through `getattr`, and would look
    identical to a message otherwise; `_own_entry` reads the dicts.
    """
    entry = _own_entry(metacls, name)
    return entry if isinstance(entry, class_side) else None


def _read_refusal(metacls: type, name: str) -> class_side_read_refusal | None:
    """The read-refusing descriptor answering `name`, if the metaclass has one."""
    found = class_side_named(metacls, name)
    return found if isinstance(found, class_side_read_refusal) else None


_NOT_CLASS_SIDE = object()

# What a class body writes that is a message rather than a value: a class-side
# message gives way to none of these, as `Foo.print` answers the class side
# over `Object.print`.
_MESSAGE_KINDS = (
    FunctionType,
    classmethod,
    staticmethod,
    property,
    class_side,
    message,
)


def _is_message(entry: object) -> bool:
    """Whether `entry` is a message: a method, a descriptor or a block.

    A class is a value, though it can be called: a nested class is an
    attribute in Python too.
    """
    return isinstance(entry, _MESSAGE_KINDS) or (
        callable(entry) and not isinstance(entry, type)
    )


def _written_for_the_class(entry: object) -> bool:
    """Whether `entry` is a `@classmethod` or a `@staticmethod`."""
    held = entry._entry if isinstance(entry, message) else entry
    return isinstance(held, (classmethod, staticmethod))


def _programs_own_value(cls: type, name: str) -> bool:
    """Whether the first class in `cls`'s MRO to hold `name` is the program's,
    holding what the class itself answers: a plain value, `name = "anon"` or a
    dataclass field's default, or a `@classmethod` or `@staticmethod`.

    A class POOP defines is `builtins`'s (`_reject_builtin`), and what it holds
    under a class-side name is a message the class side stands in front of.
    """
    for klass in type.__getattribute__(cls, "__mro__"):
        if name in vars(klass):
            entry = vars(klass)[name]
            return klass.__module__ != "builtins" and (
                not _is_message(entry)
                or type(entry) is ClassValue
                or _written_for_the_class(entry)
            )
    return False


def _mirrored_attribute(cls: type, name: str) -> Any:  # noqa: ANN401 — a property or a slot
    """The attribute `cls` answers through a mirror under `name`, or `None`."""
    for klass in type.__getattribute__(cls, "__mro__"):
        if name in vars(klass):
            entry = vars(klass)[name]
            if klass.__module__ == "builtins":
                attribute = type(entry) in (property, MemberDescriptorType)
                return entry if attribute else None
            return entry.held if type(entry) is ClassValue else None
    return None


def _keep_objects_own(cls: PoopMeta, namespace: dict[str, object]) -> None:
    """Have a plain value in a class body stand behind what an object keeps."""
    for name, value in namespace.items():
        if (
            name.startswith("_")
            or _is_message(value)
            or vars(cls).get(name) is not value
        ):
            continue
        for base in cls.__bases__:
            if (held := _mirrored_attribute(base, name)) is not None:
                type.__setattr__(cls, name, kept := ClassValue(held, value))
                kept.__set_name__(cls, name)
                break


def class_side_answer(cls: type, name: str) -> object:
    """What `cls.name` answers when `name` is a class-side message.

    `_NOT_CLASS_SIDE` when it is not one, or when a class the program wrote
    holds a plain value under it, which Python answers as the class's own
    attribute: a dataclass's `name: str = "anon"` (ADR 277).
    """
    found = class_side_named(type(cls), name)
    if found is None or _programs_own_value(cls, name):
        return _NOT_CLASS_SIDE
    return found.__get__(cls, type(cls))


def class_side_answers(cls: type, name: str) -> bool:
    """Whether `cls.name` is a class-side message and no value of the program's."""
    return class_side_answer(cls, name) is not _NOT_CLASS_SIDE


def class_side_refusal[C, **P, R](fn: _Message[C, P, R]) -> class_side[C, P, R]:
    """A class-side descriptor that only ever refuses.

    The decorator form of `class_side(fn, refuses=True)` — `@class_side(...)`
    cannot spell it, since the decorator *is* the descriptor's constructor.
    Reads as its own word at the call site, which is the point: the reader of
    `@class_side_refusal` knows before the body what the method answers.
    """
    return class_side(fn, refuses=True)


def _reject_builtin(cls: type) -> None:
    """Refuse a write to a class POOP defines rather than the program.

    `__slots__` is what keeps state off the instance side, and every wrapper
    declares one — `Object.set_attr` even has a sentence for that refusal.
    `class_()` hands the class out, so without the same guard on the class
    side `"abc".class_().del_attr("upper")` would remove `upper` from every
    string in the program and `(5).class_().set_attr("bit_length", block)`
    would replace a message on `int`. The `class_side` descriptors refuse
    through their own `__set__`; this covers every other name.

    `__module__` is the discriminator already in place: `cloak` puts every
    wrapper and every mirror in `builtins`, while `PoopMeta.__new__` builds a
    class a POOP program defines under `__main__`. It cannot be forged either
    — `__module__` is a dunder, so `no_dunder_attribute` refuses the literal
    spelling and `_reject_dunder` the computed one.
    """
    if cls.__module__ == "builtins":
        raise mirrors.AttributeError(
            f"{cls.__name__} is a POOP builtin — its messages cannot be "
            "changed; only a class you defined can be"
        )


def _refuse(cls: type, name: str) -> Never:
    """Refuse an instance-only message, naming the class-side one instead.

    Not routed through `does_not_understand`: its difflib hint would answer
    `#class_` with "did you mean #class_name?", which is refused here too —
    sending the reader from one refusal to another.
    """
    raise MessageNotUnderstood(
        not_understood(
            cls.__name__,
            name,
            f"#{name} asks an instance about its class; a class answers #name",
        ),
        name=name,
        obj=cls,
    )


def _instance_only(cls: type, name: str) -> bool:
    """Whether `name` resolves to a plain method or a property — an entry
    only an instance answers.

    Read off the MRO's dicts rather than through `getattr`, which is what
    `__getattribute__` below has already intercepted. A `classmethod`,
    `staticmethod` or `class_side` descriptor is neither here, so each keeps
    answering class-side.
    """
    entry = _own_entry(cls, name)
    return entry is not None and instance_only(entry)


def _reflected(cls: type, name: str) -> object:
    """`name` on `cls`, past the instance-side refusal.

    `get_attr` / `has_attr` are the *reflective* substitutes `no_getattr`
    names, and asking a class for one of its methods by name is a different
    act from writing the message: the answer is the unbound function, which
    takes its receiver explicitly exactly as it does in Python. `getattr`
    itself goes through `__getattribute__` and would be refused, so these
    two read past it. Raises `AttributeError` when there is nothing there, as
    `getattr` does, but never consults `__getattr__` — the callers decide what
    a missing name means.

    Past the `message` descriptor too: a reflective read answers what the
    class body wrote, bound to the class (a classmethod's bound method, a
    staticmethod's function), and `get_attr` wraps that in a `Block` with
    POOP's arity wording, which `block-arity` specs. The descriptor's own
    `_MethodBlock` is for the *written* read, `int.from_bytes`, and keeps the
    method's cloaked sentence.
    """
    answer = class_side_answer(cls, name)
    if answer is not _NOT_CLASS_SIDE:
        return answer
    entry = _own_entry(cls, name)
    if isinstance(entry, message):
        return entry._entry.__get__(None, cls)
    if isinstance(entry, property):
        # The getter, as a method's function is answered: `get_attr` wraps it
        # in a block that takes the receiver. `type` would hand out the
        # `property` object, which answers no message.
        return entry.fget
    return type.__getattribute__(cls, name)


def _refuse_instance_side(cls: type, name: str) -> Never:
    """Refuse a method the *instance* answers, reached through the class.

    Left to CPython, `str.upper()` answers `str.upper() missing 1 required
    positional argument: 'self'` — naming `self`, a receiver POOP never
    spells, and "positional argument", which the wording sweep bans outright.
    It is the binding error `class_side` removes for `Object`'s protocol (ADR
    37,
    `doc/adr/0037-the-class-side-is-data-descriptors-on-a-type-metaclass-and-refuses-instance-messages.md`),
    here refused for the wrapper's own messages.

    The sentence is the shape `_refuse` and `_refuse_native` already use, so
    the whole family reads like `class_` instead of like a binding failure.
    """
    raise MessageNotUnderstood(
        not_understood(
            cls.__name__,
            name,
            f"#{name} asks an instance; send it to one",
        ),
        name=name,
        obj=cls,
    )


def _refuse_native(cls: type, name: str, instead: str) -> Never:
    """Refuse a name POOP never meant to offer, naming the message that does.

    `type.mro` arrives on every POOP class with the metaclass, carries no
    leading underscore, and answers raw Python — but it is not a message POOP
    designed, so `_refuse`'s wording ("asks an instance about its class") says
    nothing true about it.
    """
    raise MessageNotUnderstood(
        not_understood(
            cls.__name__,
            name,
            f"#{name} is Python's; a class answers #{instead}",
        ),
        name=name,
        obj=cls,
    )


# The protocol slots CPython reads directly, with the native each one must
# answer and the POOP type a program can actually build. A POOP method can
# only return a POOP value, so unadapted every one of these is unsatisfiable
# from inside the language: `def __str__(self): return "P!"` would answer
# `TypeError: __str__ returned non-string (type str)` — a sentence that names
# `str` as the thing that is not a `str`, because `_cloak` renames the wrapper
# to the builtin it stands for, and `__bool__` is worse (`should return bool,
# returned bool`)
# (`doc/adr/0052-native-demanding-protocol-slots-are-adapted-at-class-build.md`).
_PROTOCOL_SLOTS: dict[str, tuple[type, str]] = {
    "__str__": (str, "text"),
    "__repr__": (str, "repr"),
    "__bool__": (bool, "truth"),
    "__hash__": (int, "hash"),
    "__len__": (int, "length"),
    "__length_hint__": (int, "length hint"),
    "__format__": (str, "format"),
    "__index__": (int, "index"),
    # Asked by the converters, by `%` and by `Math` and `Cmath`
    # (`_conversion.py`, ADR 331).
    "__int__": (int, "int value"),
    "__float__": (float, "float value"),
    "__complex__": (complex, "complex value"),
    "__bytes__": (bytes, "bytes value"),
}


def _taking_a_poop_spec(method: Callable[..., object]) -> Callable[..., object]:
    """`method` handed its format spec as a `Str`.

    `__format__` is the one adapted slot CPython passes an argument to, and
    the argument is a native `str`: a method written in POOP would send it
    `print` and be told `'str' object has no attribute 'print'`.
    """

    def send(self: object, spec: str) -> object:
        return method(self, Str(spec))

    return send


def _exact_int(_receiver: object, index: int) -> int:
    """`index` as an `int` and nothing narrower.

    A `Boolean` is an index in POOP (`poop/types/_index.py`) and unwraps to a
    `bool`, which CPython deprecates as the answer of `__index__` and of
    `__int__`: `must return an int, not bool`.
    """
    return int(index)


def _not_negative(role: str) -> Callable[[object, int], int]:
    """A check that the answer of the slot playing `role` is not negative."""

    def check(receiver: object, length: int) -> int:
        # CPython's own refusal is `__len__() should return >= 0`, naming the
        # slot. A `ValueError`, as CPython's is.
        if length < 0:
            raise mirrors.ValueError(
                f"{type(receiver).__name__}'s {role} must not be negative, got {length}"
            )
        return length

    return check


# What an unwrapped answer still owes CPython, for the slots where being the
# right kind is not enough. All are `int` slots.
_VALUE_CHECKS: dict[str, Callable[[object, int], int]] = {
    "__index__": _exact_int,
    "__int__": _exact_int,
    "__len__": _not_negative("length"),
    # `operator.length_hint` reads the slot (ADR 281).
    "__length_hint__": _not_negative("length hint"),
}


def _answering_a_coroutine(entry: object) -> object:
    """`entry` with an async function in it made to answer a `Coroutine`.

    A synchronous function in place of the async one, so every way of
    reaching the method answers the POOP value: a send through its `message`,
    `super().m()` and `get_attr`, which read the class body's entry, an
    `async def __call__`, which Python calls without a descriptor, and an
    `@property` getter, read without a send
    (`doc/adr/0076-an-async-method-answers-a-coroutine-wrapped-where-the-class-is-built.md`).
    The raw coroutine is still made by the method's own function, so CPython's
    "never awaited" warning names the method.
    """
    if isinstance(entry, (staticmethod, classmethod)):
        inner = cast("Callable[..., Any]", _answering_a_coroutine(entry.__func__))
        return entry if inner is entry.__func__ else type(entry)(inner)
    # Only the getter: an assignment discards what a setter or a deleter
    # answers, as Python's does, so there is no coroutine to hand back.
    if isinstance(entry, property) and entry.fget is not None:
        getter = cast("Callable[..., Any]", _answering_a_coroutine(entry.fget))
        return entry if getter is entry.fget else entry.getter(getter)
    if not iscoroutinefunction(entry):
        return entry
    function = cast("Callable[..., Any]", entry)

    @wraps(function)
    def send(*args: object, **kwargs: object) -> Coroutine:
        return Coroutine._of(function(*args, **kwargs))

    return send


def _answering_a_generator(entry: object) -> object:
    """`entry` with a generator function in it made to answer a `Generator`,
    or an async one an `AsyncGenerator`.

    Wrapped where the class is built, as an async method is
    (`_answering_a_coroutine`), so every way of reaching the method answers
    the POOP value (ADR 264).
    """
    if isinstance(entry, (staticmethod, classmethod)):
        inner = cast("Callable[..., Any]", _answering_a_generator(entry.__func__))
        return entry if inner is entry.__func__ else type(entry)(inner)
    if isinstance(entry, property) and entry.fget is not None:
        getter = cast("Callable[..., Any]", _answering_a_generator(entry.fget))
        return entry if getter is entry.fget else entry.getter(getter)
    if isasyncgenfunction(entry):
        # An async method that yields answers an `AsyncGenerator` (ADR 267).
        return async_generating(cast("Callable[..., Any]", entry))
    if not isgeneratorfunction(entry):
        return entry
    return generating(cast("Callable[..., Any]", entry))


def generating(function: Callable[..., Any]) -> Callable[..., object]:
    """`function`, whose body yields, made to answer a `Generator`."""

    @wraps(function)
    def send(*args: object, **kwargs: object) -> Generator:
        return Generator._of(function(*args, **kwargs))

    return send


def _adapted(slot: str, method: Callable[..., object]) -> Callable[..., object]:
    """`method` with its POOP answer unwrapped for CPython's protocol.

    Applied to a program's classes only — `PoopMeta.__new__` says how it
    tells them apart — so the wrappers in `poop/types/`, which answer natives
    already, keep the slot they wrote.
    """
    native, role = _PROTOCOL_SLOTS[slot]
    send = _taking_a_poop_spec(method) if slot == "__format__" else method
    # Looked up once, here: `__hash__` runs on every `Dict` and `Set`
    # operation, and most slots have no check to run.
    check = _VALUE_CHECKS.get(slot)

    @wraps(method)
    def answer(self: object, /, *args: object, **kwargs: object) -> object:
        value = send(self, *args, **kwargs)
        # A native answer short-circuits, which is both the common case (every
        # wrapper in `poop/types/` is written in Python) and what keeps this
        # importable: `bool(x)` runs during the package's own import, before
        # `_bridge` can be loaded.
        if isinstance(value, native):
            return value

        raw = to_python(value)
        if isinstance(raw, native):
            return raw if check is None else check(self, cast("int", raw))
        if slot == "__length_hint__":
            # Raised here, CPython would take the `TypeError` for the method's
            # own and answer the default; `Operator.length_hint` words the
            # refusal CPython raises for the answer instead (ADR 281).
            return value

        # Named by the role, never by the slot: a message spelling `__str__`
        # names the construct `no_dunder_attribute` bans — and CPython's own
        # sentence for this is `__str__ returned non-string (type str)`,
        # which calls `str` the thing that is not a `str`.
        raise mirrors.TypeError(
            f"{type(self).__name__}'s {role} must be "
            f"{article(native.__name__)}, got {article(type(value).__name__)}"
        )

    return answer


def _answering_an_iterator(method: Callable[..., object]) -> Callable[..., object]:
    """`method`, a program's `__iter__`, with its answer checked.

    Not unwrapped, as the slots of `_PROTOCOL_SLOTS` are: a POOP iterator is
    what CPython walks. Checked, because CPython's refusal names the slot —
    `A.__iter__() must return an iterator, not list` — and the usual mistake
    is answering the collection where its iterator was meant.
    """

    @wraps(method)
    def answer(self: object) -> object:
        value = method(self)
        # The one test CPython applies: the answer's class has `__next__`.
        if hasattr(type(value), "__next__"):
            return value
        # Read off the class's dicts, so an object whose
        # `does_not_understand` answers every message is not taken for a
        # collection.
        hint = "" if _own_entry(type(value), "iter") is None else " — send it #iter"
        raise mirrors.TypeError(
            f"{type(self).__name__}'s iteration must be an iterator, "
            f"got {article(type(value).__name__)}{hint}"
        )

    return answer


# The binary operators a class can be handed, forward and reflected. A class
# is a receiver like any other, so `int + 1` must refuse under its own name —
# left to CPython, `type` composes `unsupported operand type(s) for +:
# '_AliasMeta' and 'int'`, naming the metaclass, a word no program can write,
# and `poop_message` would rewrite that faithfully into `_AliasMeta does not
# understand #+ with an int`. `|` is the one `type` answers itself, with a
# `typing.Union` — a value for annotations, which POOP does not write, and a
# naked native were it to reach a program. It is refused with the rest; the
# package spells its own runtime unions as tuples.
_CLASS_SIDE_OPERATORS: dict[str, str] = {
    "__add__": "+",
    "__sub__": "-",
    "__mul__": "*",
    "__truediv__": "/",
    "__floordiv__": "//",
    "__mod__": "%",
    "__pow__": "**",
    "__lshift__": "<<",
    "__rshift__": ">>",
    "__and__": "&",
    "__or__": "|",
    "__xor__": "^",
    "__matmul__": "@",
}
# The ordering comparisons have no reflected dunder of their own: `5 < int`
# reaches `__gt__` on the class, the same slot `int > 5` does, so the
# sentence spells the slot it reached.
_CLASS_SIDE_COMPARISONS: dict[str, str] = {
    "__lt__": "<",
    "__le__": "<=",
    "__gt__": ">",
    "__ge__": ">=",
}


def _class_operator(selector: str, *, reflected: bool) -> Callable[..., Never]:
    """The slot refusing `selector` with the class as one of the operands."""

    def refuse(cls: type, other: object, *_: object) -> Never:
        if reflected:
            # `5 + int`: the value is the receiver, the class the operand.
            receiver = type(other).__name__
            operand = f"the class {cls.__name__}"
        else:
            receiver = cls.__name__
            operand = describe_operand(other)
        raise mirrors.TypeError(
            f"{receiver} does not understand #{selector} with {operand}"
        )

    return refuse


def _length_message(self: Sized) -> Int:
    """`len` for a class that declared `__len__` and no message to ask with."""
    return Int(builtins.len(self))


def _iterator_message(self: Iterable[object]) -> object:
    """`iter` for a class that declared `__iter__` and no message to ask with.

    An iterator the program wrote, its own object included, answers none of
    `do`, `map` or `filter`, which are how POOP walks in place of `for`, so it
    is handed back inside a `ProgramIterator` that does (ADR 287).
    """
    walk = builtins.iter(self)
    if _own_entry(type(walk), "do") is None:
        return ProgramIterator(walk)
    return walk


def _next_message(self: Any, default: object = MISSING) -> object:  # noqa: ANN401 — any program class
    """`next` for a class that declared `__next__` and no message for it."""
    if default is MISSING:
        return builtins.next(self)
    return builtins.next(self, default)


def _includes_message(self: Any, item: object) -> Boolean:  # noqa: ANN401 — any program class
    """`includes` for a class that declared `__contains__`, as `in` asks."""
    return to_boolean(operator.contains(self, item))


def _at_message(self: Any, key: object) -> object:  # noqa: ANN401 — any program class
    """`at` for a class that declared `__getitem__`, as `obj[key]` reads."""
    return operator.getitem(self, key)


def _at_put_message(self: Any, key: object, value: object) -> object:  # noqa: ANN401 — any program class
    """`at_put` for a class that declared `__setitem__`, as `obj[key] = v` writes.

    Answers the receiver, as `List.at_put` and `Dict.at_put` do.
    """
    operator.setitem(self, key, value)
    return self


def _walk_by_index(self: object) -> Iterator[object]:
    """`__iter__` for a class that declared `__getitem__` and no iterator.

    Python's own walk of such an object: indexes from zero until one raises
    `IndexError`, each a POOP `int`, since the program's method reads it. An
    index whose method failed otherwise is asked again by the next step.
    """
    index: int | None = 0

    def step() -> object:
        nonlocal index
        if index is None:
            raise mirrors.StopIteration
        try:
            item = operator.getitem(cast("Any", self), Int(index))
        except IndexError, StopIteration:
            index = None
            raise mirrors.StopIteration from None
        index += 1
        return item

    return Steps(step)


def _slice_message(
    self: Any,  # noqa: ANN401 — any program class
    start_or_slice: object,
    stop: object = None,
    step: object = None,
) -> object:
    """`slice` for a class that declared `__getitem__`, as `obj[a:b]` reads."""
    asked = (
        start_or_slice
        if isinstance(start_or_slice, Slice)
        else Slice(cast("Int", start_or_slice), cast("Int", stop), cast("Int", step))
    )
    return operator.getitem(self, asked)


def _backwards_message(self: Any) -> ProgramIterator:  # noqa: ANN401 — any program class
    """`reversed` for a class that declared `__len__` and `__getitem__`."""
    return ProgramIterator(
        operator.getitem(self, Int(index))
        for index in range(builtins.len(self) - 1, -1, -1)
    )


def _inherited_pop(cls: type) -> Callable[..., object] | None:
    """The `pop` below the class that was given `_pop_message`: its builtin's."""
    holders: list[Any] = [
        vars(klass)["pop"] for klass in cls.__mro__ if "pop" in vars(klass)
    ]
    last = max(
        i
        for i, entry in enumerate(holders)
        if getattr(entry, "__func__", entry) is _pop_message
    )
    if last + 1 == len(holders):
        return None
    return getattr(holders[last + 1], "__func__", holders[last + 1])


def _pop_message(self: Any, *args: object) -> object:  # noqa: ANN401 — any program class
    """`pop` for a class that declared `__delitem__`, as `del obj[key]` removes.

    Answers the entry removed, as `List.pop` and `Dict.pop` do, where the
    class can be read by key. With no key, or with a default, it is the `pop`
    of the builtin the class extends, which in Python calls no `__delitem__`.
    """
    if len(args) != 1:
        inherited = _inherited_pop(type(self))
        if inherited is None:
            raise mirrors.TypeError(
                f"#pop expects the key to remove, got {len(args)} arguments"
            )
        return inherited(self, *args)
    entry = none if _own_entry(type(self), "__getitem__") is None else self.at(args[0])
    operator.delitem(self, cast("Any", args[0]))
    return entry


def _abs_message(self: Any) -> object:  # noqa: ANN401 — any program class
    """`abs` for a class that declared `__abs__`."""
    return builtins.abs(self)


def _round_message(self: Any, ndigits: object = MISSING) -> object:  # noqa: ANN401 — any program class
    """`round` for a class that declared `__round__`.

    Absent or `None`, `ndigits` is not passed, as `round(x)` and
    `round(x, None)` both call `__round__()` with no argument.
    """
    if ndigits is MISSING or _is_absent(ndigits):
        return builtins.round(self)
    return builtins.round(self, cast("int", ndigits))


def _reversed_message(self: Any) -> object:  # noqa: ANN401 — any program class
    """`reversed` for a class that declared `__reversed__`."""
    return builtins.reversed(self)


def _divmod_message(self: Any, other: object) -> object:  # noqa: ANN401 — any program class
    """`divmod` for a class that declared `__divmod__`."""
    return builtins.divmod(self, other)


def _pow_message(self: Any, other: object, modulo: object = MISSING) -> object:  # noqa: ANN401 — any program class
    """`pow` for a class that declared `__pow__`, with Python's optional modulo."""
    if modulo is MISSING or _is_absent(modulo):
        return builtins.pow(self, other)
    return builtins.pow(self, other, modulo)


def _bit_invert_message(self: Any) -> object:  # noqa: ANN401 — any program class
    """`bit_invert` for a class that declared `__invert__`, as `~x` asks."""
    return operator.invert(self)


def _negated_message(self: Any) -> object:  # noqa: ANN401 — any program class
    """`negated` for a class that declared `__neg__` and no message for it."""
    return operator.neg(self)


def _positive_message(self: Any) -> object:  # noqa: ANN401 — any program class
    """`positive` for a class that declared `__pos__` and no message for it."""
    return operator.pos(self)


# The message a program's class that declares the slot, and no message for
# it, is given. `iter` is how POOP asks for the builtin, as `len` is; `-x` and
# `+x` are rewritten into `negated` and `positive` (ADR 263), so a class that
# spells the slot the Python way still answers the operator.
_SLOT_MESSAGES: dict[str, tuple[str, Callable[..., object]]] = {
    "__iter__": ("iter", _iterator_message),
    "__neg__": ("negated", _negated_message),
    "__pos__": ("positive", _positive_message),
    # The rest stand for a builtin or an operator POOP refuses, each under
    # the message the refusal names and the library's own types answer, so
    # a slot written the Python way is not left with no way to reach it
    # (ADR 287).
    "__next__": ("next", _next_message),
    "__contains__": ("includes", _includes_message),
    "__getitem__": ("at", _at_message),
    "__setitem__": ("at_put", _at_put_message),
    "__delitem__": ("pop", _pop_message),
    "__abs__": ("abs", _abs_message),
    "__round__": ("round", _round_message),
    "__reversed__": ("reversed", _reversed_message),
    "__divmod__": ("divmod", _divmod_message),
    "__pow__": ("pow", _pow_message),
    "__invert__": ("bit_invert", _bit_invert_message),
}


def _adapt_sequence_protocol(
    namespace: dict[str, object], bases: tuple[type, ...]
) -> None:
    """Give a class read by index what Python's builtins do with one.

    `list(obj)`, `x in obj` and `reversed(obj)` fall back to `__getitem__`
    where the class writes no slot for them (ADR 304). A message or a slot a
    base already holds is left to answer.
    """

    def held(entry: str) -> bool:
        return entry in namespace or any(
            _own_entry(base, entry) is not None for base in bases
        )

    by_index = callable(namespace.get("__getitem__"))
    if by_index and not held("__iter__"):
        namespace["__iter__"] = _walk_by_index
        if not held("iter"):
            namespace["iter"] = _iterator_message
    if by_index and not held("slice"):
        namespace["slice"] = _slice_message
    walked = by_index or callable(namespace.get("__iter__"))
    if walked and not held("includes"):
        namespace["includes"] = _includes_message
    counted = callable(namespace.get("__len__"))
    if (
        (by_index or counted)
        and held("__len__")
        and held("__getitem__")
        and not held("reversed")
    ):
        namespace["reversed"] = _backwards_message


def _adapt_programs_namespace(
    namespace: dict[str, object], name: str, bases: tuple[type, ...]
) -> None:
    """Adapt, in place, the body of a class a program wrote (`PoopMeta.__new__`)."""
    # Only a replaced entry is written back: an enum's class body is
    # `enum`'s own namespace, which refuses a second assignment to a
    # member name (`poop/types/enum_.py`).
    for key, entry in list(namespace.items()):
        wrapped = _answering_a_generator(_answering_a_coroutine(entry))
        if wrapped is not entry:
            namespace[key] = wrapped
    for slot in _PROTOCOL_SLOTS:
        method = namespace.get(slot)
        if callable(method):
            namespace[slot] = _adapted(slot, method)
    for slot, adapt in COPY_SLOTS.items():
        method = namespace.get(slot)
        if callable(method):
            namespace[slot] = adapt(method)
    walk = namespace.get("__iter__")
    if callable(walk):
        namespace["__iter__"] = _answering_an_iterator(walk)
    for slot, (selector, answer) in _SLOT_MESSAGES.items():
        if callable(namespace.get(slot)) and selector not in namespace:
            namespace[selector] = answer
    _adapt_sequence_protocol(namespace, bases)
    # CPython names a class in its sentences by module and qualified
    # name, and leaves the module out for `builtins` and `__main__`:
    # under the marker an unhashable object reads `cannot use
    # '__poop__.A' as a set element`, and a class defined in a method
    # `'A.m.<locals>.B'`. Renamed here, where the marker has just been
    # read and nothing reads it again
    # (`doc/adr/0083-a-program-s-class-carries-main-once-built.md`).
    namespace["__module__"] = "__main__"
    namespace["__qualname__"] = name


# The qualified name a class nested in another was written under, which its
# `__qualname__` no longer says.
_NESTED: WeakKeyDictionary[type, str] = WeakKeyDictionary()


def written_qualname(cls: type) -> str:
    """`Outer.Inner` for a class a program nested in another, else its name."""
    return _NESTED.get(cls, cls.__name__)


def _repr_as_str(self: object) -> str:
    """`str` of an object whose class wrote `__repr__` and no `__str__`.

    Read at the call, as Python's `object.__str__` does, so a subclass that
    writes its own `__repr__` prints that one.
    """
    return repr(self)


def _prints_as_object(cls: type) -> bool:
    """Whether `str` of an instance would reach `Object`'s `<A>`.

    False when a class in the MRO, a program's or the library's, writes a
    `__str__` of its own, as `Exception` does: Python reads that one too.
    """
    for klass in cls.__mro__:
        entry = vars(klass).get("__str__")
        if entry is not None:
            # A builtin with one text for both, an `int` or a `list`, has only
            # a `__repr__` in Python, which its `str` reads.
            return (
                entry is _repr_as_str
                or entry is vars(Object)["__str__"]
                or (
                    klass.__module__ == "builtins"
                    and "__repr__" not in vars(klass)
                    and not issubclass(klass, BaseException)
                )
            )
    return False  # pragma: no cover — `Object`, in every POOP class's MRO, writes one


def _keep_builtins_repr(cls: type) -> None:
    """Leave the `repr` of a class that wrote only `__str__` over a builtin.

    `Object.__repr__` prints what `str` does, which a program's `__str__`
    changes; Python's `repr` of a `class N(int)` is still the number (ADR 311).
    Over `Object` itself the `repr` is what the object prints (ADR 10).
    """
    if _own_entry(cls, "__repr__") is not vars(Object)["__repr__"]:
        return
    for klass in cls.__mro__:  # pragma: no branch — `Object` ends every MRO
        entry = vars(klass).get("__str__")
        if entry is not None and klass.__module__ == "builtins":
            if klass is not Object:
                type.__setattr__(cls, "__repr__", entry)
            return


class PoopMeta(type):
    """Metaclass giving every POOP class the class-side protocol.

    Derives from `type`, not `ABCMeta`. `ABCMeta` would only spare
    `Boolean(Object, ABC)` a metaclass conflict — one abstract class, with two
    `@final` subclasses in the same module — and every `isinstance` against a
    POOP class would pay for it in `ABCMeta.__instancecheck__`: about a
    quarter of a loop-heavy program's run.
    It propagates for free — `ClassTransformer` already routes every user class
    through `Object`, and a metaclass is inherited.

    Every message here is a `class_side` descriptor, including the ones
    `Object` does not define today: a user class is free to declare its own
    `name` or `superclass` method, and the class side must still answer.
    """

    def __init_subclass__(cls, *, name: str = "type", **kwargs: object) -> None:
        """Name every metaclass as Python names a class's class.

        A guard says what it was handed by `type(value).__name__`, so a class
        in place of a value reads `got a type`, never `got a _AliasMeta`, a
        word no program can write. `EnumType` is a name Python has, and passes
        its own.
        """
        super().__init_subclass__(**kwargs)
        cls.__name__ = cls.__qualname__ = name

    # A type variable rather than `Self`, which ty refuses in a metaclass.
    def __new__[M: PoopMeta](
        mcls: type[M],
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, object],
        /,
        **kwargs: object,
    ) -> M:
        """Build the class, adapting the protocol slots it declares.

        A POOP program may define `__str__`, `__repr__`, `__bool__`,
        `__hash__` and `__len__` — that is how an object says how it prints,
        compares or measures — but it can only *return* POOP values, and
        CPython reads these slots itself and demands a native. Unadapted,
        every one of them is impossible to satisfy from inside the language.
        The answer is unwrapped here, once, where the class is built.

        A class that declares `__len__` and no `len` also gets the message
        for it: `len` is how POOP asks, `no_len` names it as the substitute
        for the builtin, and a slot that raises nothing and answers nothing
        is the quiet member of the same family. `__iter__` gets `iter`, and
        `__neg__` and `__pos__` get `negated` and `positive`, the same way, since `-x` and `+x` are sent as
        those messages. Every other slot behind a builtin or an operator POOP
        refuses gets the message the refusal names, `__next__` `next` and
        `__contains__` `includes` among them (`_SLOT_MESSAGES`, ADR 287), and
        `__getitem__` alone makes an object walked by index
        (`_adapt_sequence_protocol`, ADR 304).

        Only a *program's* class is adapted. The library's own wrappers are
        written in Python and already answer natives; adapting them would
        make every `hash(x)`, `str(x)`, `len(x)` or `bool(x)` on a POOP value
        pay a Python frame, an `isinstance` and a `functools.wraps`
        indirection to learn the answer is native — and `hash` is on the path
        of every `Dict` and `Set` operation. The two populations are told apart
        where the class is built: the executor binds `__name__` to
        `"__poop__"`, so a class a program defines arrives with that as its
        `__module__`, and a library class with `poop.types.…`.

        The four parameters are positional-only: a class keyword is passed
        through here on its way to `__init_subclass__`, and
        `class ListIterator(..., name="list_iterator")` would otherwise
        collide with this signature's own `name`.
        """
        program = namespace.get("__module__") == "__poop__"
        written = str(namespace.get("__qualname__", name))
        if program:
            _adapt_programs_namespace(namespace, name, bases)
        if callable(namespace.get("__len__")) and "len" not in namespace:
            namespace["len"] = _length_message
        # Every public method becomes a `message` descriptor, so a method read
        # off an instance answers a `_MethodBlock` without an
        # `Object.__getattribute__` running on every attribute read.
        namespace.update(messages_in(namespace))
        cls = super().__new__(mcls, name, bases, namespace, **kwargs)
        if program:
            if "." in written:
                _NESTED[cls] = written
            _keep_objects_own(cls, namespace)
        if program and "__repr__" in namespace and _prints_as_object(cls):
            # Python's `object.__str__` answers the `repr`; `Object.__str__`
            # answers `<A>`, so a class that wrote only `__repr__` printed the
            # name where Python prints what it wrote (ADR 290).
            type.__setattr__(cls, "__str__", _repr_as_str)
        if program and "__str__" in namespace and "__repr__" not in namespace:
            _keep_builtins_repr(cls)
        return cls

    @class_side
    def name(cls) -> Str:
        return Str(cls.__name__)

    @class_side
    def superclass(cls) -> PoopMeta | NoneClass:
        # Smalltalk answers nil for Object superclass, which is also how the
        # raw Python `object` at the root stays out of reach.
        first = next((b for b in cls.__bases__ if isinstance(b, PoopMeta)), None)
        if first is None:
            return none
        # An alias's one base is the wrapper it stands for, and both are
        # cloaked under the builtin's name — so climbing from a bare builtin name would
        # meet a rung that is not there: `int.superclass()` would answer a class calling
        # itself `int`, which `is_identical(int)` denies, and `object` would be two
        # steps up instead of one. The pair is one class as far as a program can tell,
        # which is the decision `__eq__` below already makes; the ladder says the same
        # thing by stepping over it.
        if first is unalias(cls):
            return first.superclass()
        return first

    def __eq__(cls, other: object) -> Boolean:
        """Compare two classes, answering a `Boolean` like every other `==`.

        `Object.__eq__` answers a POOP object, but a *class* is compared by
        its metaclass — so without this `int == int` would fall through to
        `type.__eq__` and hand a raw Python `bool` back to user code, which
        then answers `'bool' object has no attribute 'print'`: CPython's
        vocabulary for the thing POOP calls a message, reached by the
        shortest program that compares two classes.

        `unalias` on both sides, so the two spellings of one class are one class.
        `class_()` answers the wrapper while a bare builtin name answers the `_alias.py`
        subclass of it, so `(5).class_() == int` would otherwise be `False` for a
        program that is right — silently, and about two objects that both call
        themselves `int`. `is_identical` deliberately does not follow: it asks identity,
        and those really are two objects.
        """
        return true if unalias(cls) is unalias(other) else unequal(other)

    def __ne__(cls, other: object) -> Boolean:
        # The rule lives in `__eq__` alone, as `Object.__ne__` keeps it: a
        # second copy with the answer flipped is one to keep in step by hand.
        return to_boolean(not bool(cls == other))

    def __hash__(cls) -> int:
        # The two spellings of one class are equal above, so they hash as one:
        # `{list: 1}` holds the alias, and `[].class_()` asks it with the
        # wrapper. `functools` finds a block registered for `list` this way too.
        return type.__hash__(unalias(cls))

    @class_side_refusal
    def mro(cls) -> list[type]:
        """Refuse `type.mro` — `superclass` is the question POOP answers.

        Inherited from the metaclass, it answers a raw Python list of raw
        classes: `__mro__` under a spelling `no_dunder_attribute` cannot see,
        holding the Python `object` that `superclass` stops short of on
        purpose. `dir()` does not list it either, so unrefused it would be
        unreachable by reading and reachable by typing.

        CPython calls this method to *compute* a new class's MRO — `mro_invoke`
        consults the metaclass whenever it is not plain `type` — so refusing
        unconditionally breaks every `class` statement in the language. During
        that call the class has no `__mro__` yet; once it does, the caller is a
        program rather than the interpreter, and that is the line drawn here.
        """
        if getattr(cls, "__mro__", None) is None:
            return type.mro(cls)
        _refuse_native(cls, "mro", "superclass")

    @class_side_refusal
    def raise_(cls, /, *args: object, **kwargs: object) -> Never:  # noqa: ARG002 — refuses whatever it is handed
        """Refuse `raise_` on a class that is not an error.

        The message itself lives on `PoopExcMeta`, so every mirror and every
        user class descending from one answers it — and nothing else does. Without this
        twin the non-exception case would report the *constructor* of a class the
        program never asked to build: `A.raise_("x")` would answer `A() takes no
        arguments`. Positional-only like its twin, so a keyword named `cls` is refused
        with this sentence too.
        """
        raise MessageNotUnderstood(
            f"{cls.__name__} cannot be raised — "
            "only a class descending from Exception can",
            name="raise_",
            obj=cls,
        )

    @class_side
    def has_attr(cls, name: Str) -> Boolean:
        raw = _checked_name(name)
        try:
            _reflected(cls, raw)
        except AttributeError:
            return false
        return true

    # `Object`'s protocol, answered class-side. Each needs its own descriptor:
    # a metaclass cannot inherit these into class-side lookup, which is the
    # whole reason `class_side` exists. Without them the bans contradict
    # themselves — `hash(Foo)` answers "use obj.hash() instead" while
    # `Foo.hash()` would answer a binding error.

    @class_side
    def hash(cls) -> Int:
        return Int(builtins.hash(cls))

    @class_side
    def is_none(cls) -> Boolean:
        return false

    @class_side
    def not_none(cls) -> Boolean:
        return true

    @class_side
    def not_(cls) -> Boolean:
        # A class is always truthy, so this is constant — but it has to exist:
        # `not x` is banned and `x.not_()` is the substitute.
        return false

    @class_side
    def callable(cls) -> Boolean:
        # Always true: calling a class is how you build an instance.
        return true

    @class_side
    def repr(cls) -> Str:
        # The class's name, matching `print` and Smalltalk's `Foo printString`.
        # `builtins.repr(cls)` would answer `<class 'builtins.Foo'>`, putting
        # Python's vocabulary inside a POOP message's answer.
        return Str(cls.__name__)

    @class_side
    def ascii(cls) -> Str:
        # Same text as `repr`, with any non-ASCII escaped — a class name is an
        # identifier, and Python 3 lets those hold non-ASCII.
        escaped = cls.__name__.encode("ascii", "backslashreplace")
        return Str(escaped.decode("ascii"))

    if not TYPE_CHECKING:
        # Hidden from the type checker for the reason `__getattr__` below and
        # `Object.__getattr__` both give: a visible hook answers `Any` for
        # every name, so `Foo.frobnicate()` would type-check on every POOP
        # class and `ty` would stop catching typos across the codebase.
        def __getattribute__(cls, name: str) -> Any:  # noqa: ANN401 — hidden from ty, see above
            """A method the instance answers is refused, not bound and handed out.

            `type.__getattribute__` hands a plain function back unbound, so
            every wrapper message reached through the class would answer
            CPython's binding error — `str.upper() missing 1 required
            positional argument: 'self'`. See `_refuse_instance_side`. A
            `property` is refused with it: `type` answers the `property`
            object, a native that understands no message. Narrow on purpose:
            only a plain `FunctionType` or a `property` found on the class's
            own MRO, so `super().m()`, `classmethod`, `staticmethod`,
            `class_side` and the metaclass's own messages all resolve as
            `type` resolves them. `_`-prefixed names are left alone, as `is_message`
            already draws that boundary and the interpreter reads `__mro__`,
            `__slots__` and the rest through it.
            """
            if not name.startswith("_"):
                answer = class_side_answer(cls, name)
                if answer is not _NOT_CLASS_SIDE:
                    return answer
            value = type.__getattribute__(cls, name)
            # Two tests, cheapest first. `FunctionType` alone is not enough:
            # `staticmethod.__get__` answers the *wrapped function*, so a
            # `@staticmethod` — the one shape `no_class_machinery` leaves open
            # and `examples/patterns/execute_around.py` is built on — looks
            # exactly like an instance method here. `_instance_only` reads the
            # MRO's dicts, where the wrapper is still visible.
            kind = type(value)
            if (
                (kind is FunctionType or kind is property)
                and not name.startswith("_")
                and _instance_only(cls, name)
            ):
                _refuse_instance_side(cls, name)
            return value

    def __delattr__(cls, name: str) -> None:
        """`del C.name`, the undotted twin of `del_attr`, refused on its terms.

        A class-side message by its own sentence first, then a class POOP
        defines, as `__setattr__` orders them (ADR 261). An absent name is
        worded as `Object.__delattr__` words it, since CPython's `type object
        'A' has no attribute 'nope'` names the class by a phrase no program
        writes. `_`-prefixed names are the runtime's, as in `__setattr__`.
        """
        if name.startswith("_"):
            super().__delattr__(name)
            return
        if class_side_named(type(cls), name) is not None and not (
            name in vars(cls) and _programs_own_value(cls, name)
        ):
            raise _rebound(name)
        _reject_builtin(cls)
        try:
            super().__delattr__(name)
        except AttributeError as exc:
            reraise_programs_own(exc)
            raise mirrors.AttributeError(
                f"{cls.__name__} has no attribute {name!r} to remove"
            ) from None

    def __setattr__(cls, name: str, value: object) -> None:
        """The undotted twin of `set_attr`, refused on the same terms.

        `class_()` hands the class out, which is why `_reject_builtin` guards
        `set_attr` and `del_attr`; without this override the plain assignment
        would walk straight past it. One intent, two spellings, one answer:

            "abc".class_().set_attr("shout", block)   # refused
            Object.shout = lambda self: self.repr()   # refused

        The root is reachable by name on purpose, so `Object.foo = 5` would
        write on the real root and every object in the language would answer
        `#foo` from then on — exactly the encapsulation the `__slots__`
        decision exists to hold.

        The other receivers would be polluted rather than hijacked, which is
        worse rather than better: a bare builtin name binds the *alias*, so
        `str.upper = …` would stick to `_poop_str_cls` and do nothing at all,
        the reader neither obeyed nor told why.

        A class a program wrote is untouched — `C.foo = 5` is how a class holds
        shared state, and `__module__` is not `builtins` there. `del` has its
        twin in `__delattr__`.

        A class-side name keeps its own wording, since "answered by every
        class" says something truer about `#print` than "is a POOP builtin"
        does. A class the program wrote may still hold a plain value under it,
        as a dataclass field's default (ADR 277).

        `_`-prefixed names are left alone, which `is_message` already calls the
        boundary of the message surface, and which is also what makes this
        usable at all: `cloak` writes `__module__`, `__name__` and
        `__qualname__` while the type tree is being built — before `exceptions`
        has finished importing the table this refusal would come from. A
        program cannot reach those spellings anyway; `no_dunder_attribute`
        refuses them at parse time.
        """
        # A class-side message first, with its truer sentence. A class the
        # program wrote may hold a plain value under the name, as a dataclass
        # does with a field's default (ADR 277).
        if not name.startswith("_"):
            if vars(cls).get(name, _NOT_CLASS_SIDE) is value:
                # `Os.environ |= {...}` changes the object and assigns it back.
                return
            if class_side_named(type(cls), name) is not None and (
                cls.__module__ == "builtins" or _is_message(value)
            ):
                raise _rebound(name)
            _reject_builtin(cls)
            # A setting a native session keeps stays one, with a new default.
            held = _own_entry(cls, name)
            # By its class: a value of the program's asked for a name it lacks
            # composes the whole "did you mean", on every write.
            if isinstance(held, Setting):
                value = held.assigned(value)
            elif (
                not _is_message(value)
                # What `enum` puts under a member named as an attribute is.
                and not isinstance(value, DynamicClassAttribute)
                and (own := _mirrored_attribute(cls, name))
            ):
                value = ClassValue(own, value)
                value.__set_name__(cls, name)
        super().__setattr__(name, value)

    def __dir__(cls) -> list[str]:
        """Merge the class side into `dir(cls)`, minus the refusals.

        CPython's `type.__dir__` walks the class's *own* MRO only, so none of
        the messages that live on the metaclass would appear in any discovery
        surface: `Foo.dir()` would answer no `name` and no `superclass`, and
        `ValueError.dir()` no `raise_` — a documented protocol reachable only
        by typing it. The other class-side messages would be listed anyway,
        but for the instance-side reason: `Object` happens to spell them the
        same.

        Answered here rather than in `dir` below, because `dir` is not the only
        reader: `:methods`, the REPL completer and the near-miss hint all call
        Python's `dir`, and each would need its own copy of the merge.

        A refusing descriptor is left out — offering a name that answers "that
        is Python's, use #superclass" teaches worse than not offering it at
        all. The same rule covers the instance-only half: a list that merged
        two receivers' messages under a header claiming one would have
        `:methods str` advertise names that answer a binding error. `class_`
        and `class_name` go with them —
        `Object` answers both, but the class refuses them, and this is a list
        of what *this* receiver understands.
        """
        answers: dict[str, bool] = {}
        for metaclass in type(cls).__mro__:
            for name, attr in vars(metaclass).items():
                if isinstance(attr, class_side):
                    # First in the metaclass MRO wins, as attribute lookup
                    # itself resolves: `PoopExcMeta.raise_` is a message, and
                    # `PoopMeta.raise_` below it is the refusing twin.
                    answers.setdefault(name, not attr.refuses)
        merged = {name for name, answered in answers.items() if answered}
        own = {name for name in super().__dir__() if not _instance_only(cls, name)}
        # Subtracted, not merely left unmerged. `merged` only *adds*, so a
        # refusal could drop a name only when the metaclass is its sole
        # source: `mro` qualifies, and the names an exception mirror inherits
        # from `BaseException` do not — `type.__dir__` walks `cls.__mro__` and
        # finds `args` on the native base, so unsubtracted, `:methods
        # ValueError` would advertise names the class refuses and the
        # near-miss hint would answer "did you mean #args?" to someone who has
        # just written `args`.
        refused = {name for name, answered in answers.items() if not answered}
        # A set: the builtin `dir` sorts what it is handed but does not dedupe —
        # `type.__dir__` does that internally, and this merge reaches past it, so as a
        # list every name `Object` also spells (`print`, `hash`, …) would come back
        # twice and `:methods` would overcount. The union is what puts those back:
        # `print` is a plain method on `Object` *and* a `class_side` message, so it is
        # dropped by the filter and restored by the merge, which is exactly the
        # two-receiver distinction the filter exists to draw.
        return sorted((own | merged) - refused)

    @class_side
    def dir(cls) -> List:
        # Mirror `Object.dir`: hide every `_`-prefixed name so the class side
        # never leaks dunders or the mangled `_poop_*` internals. `is_message`
        # is the one copy of that rule, shared with `Object.dir` and the REPL.
        return List(*(Str(name) for name in builtins.dir(cls) if is_message(name)))

    @class_side
    def format(cls, spec: Str | NoneClass | None = None) -> Str:
        # As `Object.format` guards both: left to the builtin, a non-`Str` spec
        # answers `format() argument 2 must be str, not int` — the builtin
        # `no_format` bans, spelt as a call — and an unknown code `Unknown
        # format code 'd' for object of type 'str'`, naming a type the program
        # never wrote.
        spec_value = (
            "" if _is_absent(spec) else text_like(spec, "format", "a str", (str,))
        )
        try:
            return Str(builtins.format(cls.__name__, spec_value))
        except ValueError as exc:
            reraise_programs_own(exc)
            raise _template_refusal(exc) from None

    @class_side_refusal
    def class_(cls) -> Never:
        # Smalltalk answers the metaclass here — `Foo class` is `Foo class`.
        # POOP has none to answer with: `PoopMeta` is not itself a POOP class
        # (`type(PoopMeta)` is `type`), so handing it back would leak exactly
        # the raw class object the class side exists to remove. Refusing and
        # naming `name` teaches; answering `Foo` would quietly make
        # `class_name` mean one thing on an instance and another on a class.
        _refuse(cls, "class_")

    @class_side_refusal
    def class_name(cls) -> Never:
        _refuse(cls, "class_name")

    # The rest of `Object`'s protocol, each the substitute for a construct
    # banned on a class too: `Foo is Bar` (no_is), `isinstance(Foo, T)`
    # (no_isinstance), `getattr`/`setattr`/`delattr` (no_getattr/…),
    # `assert Foo` (no_assert). Without them the ban would name a substitute
    # that does not exist on the receiver — the contradiction the class side
    # exists to remove.

    @class_side
    def is_identical(cls, other: object) -> Boolean:
        return to_boolean(cls is other)

    @class_side
    def not_identical(cls, other: object) -> Boolean:
        return to_boolean(cls is not other)

    @class_side
    def is_instance(cls, type_: type | Tuple) -> Boolean:
        # A class is an instance of its metaclass, not of its own bases, so
        # `Foo.is_instance(Object)` is `false` — `Foo.is_subclass(Object)` is
        # the "descends from" question.
        return to_boolean(
            fits(type_, "is_instance", lambda kind: isinstance(cls, kind))
        )

    @class_side
    def if_none(cls, block: Callable[[], object]) -> PoopMeta:
        # A class is never none, so this answers the class unchanged — and the
        # block it never runs is still checked, for the reason `Object.if_none`
        # gives: otherwise the report depends on the value in hand.
        a_block(block, "if_none", param="")
        return cls

    @class_side
    def if_not_none[T](cls, block: Callable[[PoopMeta], T]) -> T:
        return a_block(block, "if_not_none")(cls)

    # A class is an object, and never none: the paired tests run the present
    # block with the class, checking both as `Object`'s do.
    @class_side
    def if_none_if_not_none[T](
        cls, none_block: Callable[[], object], present_block: Callable[[PoopMeta], T]
    ) -> T:
        a_block(none_block, "if_none_if_not_none", spelt=_PAIR)
        return a_block(present_block, "if_none_if_not_none", spelt=_PAIR)(cls)

    @class_side
    def if_not_none_if_none[T](
        cls, present_block: Callable[[PoopMeta], T], none_block: Callable[[], object]
    ) -> T:
        a_block(none_block, "if_not_none_if_none", spelt=_PAIR_SWAPPED)
        return a_block(present_block, "if_not_none_if_none", spelt=_PAIR_SWAPPED)(cls)

    @class_side
    def assert_(cls, message: Str | NoneClass | None = None) -> PoopMeta:  # noqa: ARG002 — a class always holds
        # A class is always truthy, so the assertion always holds and answers
        # the class; the failing branch `Object.assert_` has is unreachable.
        return cls

    @class_side
    def get_attr(cls, name: Str, default: object = MISSING) -> object:
        # Same wrap as the instance side: unwrapped, a class-side method is a
        # raw Python function, which understands no message. One optional
        # default, as on the instance side: `*default` would silently ignore a
        # third argument here.
        raw = _checked_name(name)
        try:
            return _as_block(_reflected(cls, raw))
        except AttributeError:
            if default is not MISSING:
                return default
            return cls.does_not_understand(Str(raw))

    @class_side
    def set_attr(cls, name: Str, value: object) -> NoneClass:
        # Name first, receiver second: a forbidden *name* is refused by name
        # on every receiver, so `str.set_attr("__dict__", …)` still answers
        # the dunder ban rather than the builtin one.
        raw = _checked_name(name)
        _reject_builtin(cls)
        builtins.setattr(cls, raw, value)
        return none

    @class_side
    def del_attr(cls, name: Str) -> NoneClass:
        # Name first, as in `set_attr`; `__delattr__` owns the rest.
        builtins.delattr(cls, _checked_name(name))
        return none

    @class_side
    def print(
        cls,
        *,
        end: Str | NoneClass | None = None,
        file: object = None,
        flush: Boolean | NoneClass | None = None,
    ) -> NoneClass:
        builtins.print(
            cls.__name__,
            end=a_text(end, "print", "end", "\n"),
            file=print_target(file),
            flush=_unwrap_bool(flush, False),
        )
        return none

    @class_side
    def does_not_understand(cls, name: Str) -> object:
        raw = str(name)
        raise MessageNotUnderstood(explain(cls, raw), name=raw, obj=cls)

    if not TYPE_CHECKING:
        # Same reasoning as Object.__getattr__: a visible one answers Any for
        # every name and blinds `ty` to typos on every POOP class.
        def __getattr__(cls, name: str) -> Any:  # noqa: ANN401 — hidden from ty, see above
            # Native on purpose, like `Object.__getattr__`: Python's own
            # attribute probe, answered before `exceptions` has finished
            # building the table a mirror would come from.
            if is_dunder(name):
                raise AttributeError(name)
            # The instance-side refusal lands here, not where it was raised:
            # `MessageNotUnderstood` is an `AttributeError` on purpose, so
            # `__getattribute__` failing sends Python straight to this hook,
            # which would replace the sentence with the generic near-miss one.
            # Asking the same question again is what keeps the teaching half.
            # A read-refusing descriptor lands here for exactly the same
            # reason, one step earlier: it refuses inside `__get__`, and a
            # `MessageNotUnderstood` raised from there reads to Python as "no
            # such attribute", so the sentence it composed would be replaced by
            # the generic one. Re-asking restores it.
            refusal = _read_refusal(type(cls), name)
            if refusal is not None:
                refusal.__get__(cls, type(cls))
            if _instance_only(cls, name):
                _refuse_instance_side(cls, name)
            return cls.does_not_understand(Str(name))


def _install_class_side_operators() -> None:
    for dunder, selector in _CLASS_SIDE_OPERATORS.items():
        setattr(PoopMeta, dunder, _class_operator(selector, reflected=False))
        setattr(PoopMeta, f"__r{dunder[2:]}", _class_operator(selector, reflected=True))
    for dunder, selector in _CLASS_SIDE_COMPARISONS.items():
        setattr(PoopMeta, dunder, _class_operator(selector, reflected=False))


_install_class_side_operators()


# The root of the metaclasses takes the name its subclasses do.
PoopMeta.__name__ = PoopMeta.__qualname__ = "type"
