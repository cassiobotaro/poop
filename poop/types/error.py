import builtins
import copy
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast
from weakref import WeakKeyDictionary

from poop.types._argument import fits
from poop.types._message import poop_message
from poop.types._selectors import explain, is_message, not_understood
from poop.types._unequal import programs_own, unequal, written_by_program
from poop.types.block import _as_block
from poop.types.boolean import to_boolean
from poop.types.exceptions import (
    _PYTHON_ATTRIBUTES,
    PoopExcMeta,
    _refuse_python_attribute,
    add_note,
    arguments_of,
    mirror_of,
    poop_class_of,
    refused_on_instance,
    set_arguments,
)
from poop.types.list import List
from poop.types.meta import PoopMeta, class_side_named
from poop.types.none import none
from poop.types.object import MessageNotUnderstood, Object, remove_attribute
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple


def _answered_by_the_class_side(kind: type, name: str) -> bool:
    """Whether `name` is a class-side message `kind` really answers.

    Read off the metaclass MRO's dicts, not through `getattr`: a refusing
    descriptor raises when asked, and `class_side_read_refusal` — the shape the
    `BaseException` leftovers use — would look identical to a message otherwise.
    """
    found = class_side_named(type(kind), name)
    return found is not None and not found.refuses


def _mirror_of(exception: BaseException) -> type:
    """The class whose namespace says what `exception` answers.

    A mirror raised by POOP is its own; a native CPython raised, such as the
    `UnicodeEncodeError` of a failed `encode`, is read through its mirror.
    """
    kind = type(exception)
    if isinstance(kind, PoopExcMeta):
        return kind
    return mirror_of(type(exception)) or kind


def _answers(exception: BaseException) -> frozenset[str]:
    """The names a module's exception answers beyond every exception.

    Set by `module_mirror`'s `namespace`, on the mirror and on each mirror
    that descends from it (`HTTPError` answers `URLError`'s `reason` too).
    """
    names: set[str] = set()
    for klass in _mirror_of(exception).__mro__:
        names |= vars(klass).get("_answers", frozenset())
    return frozenset(names)


def _answer(exception: BaseException, name: str) -> object:
    """What `exception` answers to `name`, read as its mirror defines it.

    `name` is one of `_answers`, so a class of the mirror's MRO defines it.
    """
    klass = next(
        klass
        for klass in _mirror_of(exception).__mro__
        if name in vars(klass) or f"_caught_{name}" in vars(klass)
    )
    # What a caught one answers where it differs from a built one: a group's
    # members, each a caught `Error` (ADR 266).
    caught = vars(klass).get(f"_caught_{name}")
    if caught is not None:
        return caught(exception)
    # Bound to the exception, a native one included: a group CPython built
    # answers the mirror's `split`, which answers POOP values, not the
    # native's.
    found = vars(klass)[name]
    return found.__get__(exception, klass) if hasattr(type(found), "__get__") else found


def held_by(value: object) -> object:
    """The exception a caught `Error` stands for, or `value` itself."""
    return value._exception if isinstance(value, Error) else value


def _linked(exception: BaseException | None) -> Error | NoneClass:
    return none if exception is None else Error(exception)


# What Python asks an object's class for, which a caught error is asked on the
# exception's behalf: `list(e)`, `bool(e)`, `e(1)`, `e < other`. The operators
# with a reflected and an in-place form are spelled out below.
_ASKED = [
    *("bool", "len", "length_hint", "iter", "next", "contains", "reversed", "call"),
    *("getitem", "setitem", "delitem", "format", "lt", "le", "gt", "ge"),
    *("int", "float", "complex", "index", "bytes", "abs", "round", "neg", "pos"),
    *("invert", "enter", "exit", "aenter", "aexit", "aiter", "anext", "await"),
]
_ASKED += [
    f"{side}{operation}"
    for operation in (
        *("add", "sub", "mul", "matmul", "truediv", "floordiv", "mod", "divmod"),
        *("pow", "lshift", "rshift", "and", "xor", "or"),
    )
    for side in ("", "r", "i")
]
_SLOTS = tuple(f"__{name}__" for name in _ASKED)


def _asking(slot: str) -> Callable[..., object]:
    """`slot` of a caught error, answered by the exception's own."""

    def ask(self: Error, *args: object) -> object:
        exception: Any = self._exception
        return getattr(type(exception), slot)(exception, *map(held_by, args))

    return ask


# The class each program's exception class is caught as, when it writes a slot.
_CAUGHT_AS: WeakKeyDictionary[type, type[Error]] = WeakKeyDictionary()


def _caught_as(kind: type) -> type[Error]:
    """`Error`, or the one of it that answers the slots `kind`'s program wrote.

    Python looks a slot up on the class, so what `does_not_understand` answers
    does not reach it.
    """
    found = _CAUGHT_AS.get(kind)
    if found is None:
        slots = {slot: _asking(slot) for slot in _SLOTS if programs_own(kind, slot)}
        found = Error
        if slots:
            namespace: dict[str, object] = {
                "__slots__": (),
                "__module__": __name__,
                **slots,
            }
            found = cast("type[Error]", PoopMeta("object", (Error,), namespace))
        _CAUGHT_AS[kind] = found
    return found


class Error(Object, name="object"):
    """Wraps a caught Python exception as a POOP object."""

    __slots__ = ("_exception",)

    _exception: BaseException

    # A built exception compared with the caught one asks this side, which knows
    # both are one object (`unequal`).
    _compares: ClassVar[bool] = True

    def __new__(cls, exception: BaseException) -> Self:
        kind = type(exception)
        # A program's class alone writes slots of its own (ADR 83).
        if kind.__module__ == "__main__":
            return cast("Self", object.__new__(_caught_as(kind)))
        return object.__new__(cls)

    def __init__(self, exception: BaseException) -> None:
        # Past `__setattr__`, which stores on the exception.
        object.__setattr__(self, "_exception", exception)

    def __setattr__(self, name: str, value: object) -> None:
        """`e.code = 5`: stored on the exception, as Python stores it.

        Where a caught one still holds it when it is signalled again, and where
        the object the program built and raised reads it too (ADR 348).
        """
        if name == "args":
            object.__setattr__(self, name, value)
            return
        setattr(self._exception, name, value)

    def __delattr__(self, name: str) -> None:
        remove_attribute(self._exception, name)

    def __copy__(self) -> Error:
        return Error(copy.copy(self._exception))

    def __deepcopy__(self, memo: dict[int, Any]) -> Error:
        return Error(copy.deepcopy(self._exception, memo))

    def set_attr(self, name: Str, value: object) -> NoneClass:
        # Sent to the exception when it is a POOP object, so a refusal names it.
        if isinstance(self._exception, Object):
            return self._exception.set_attr(name, value)
        return super().set_attr(name, value)

    def message(self) -> Str:
        # Through `poop_message`, like the uncaught path: a handler reading
        # `e.message()` must not be the one place Python's operator wording
        # still shows through.
        return Str(poop_message(self._exception))

    def kind(self) -> PoopExcMeta:
        """The exception's class — the class itself, not its name.

        Not a `Str`: `class_()` answers a class rather than a name standing in
        for one, and so does this, since POOP has class objects to answer
        with.
        """
        return poop_class_of(self._exception)

    def class_(self) -> PoopExcMeta:
        """Transparent identity: answer the wrapped exception's class.

        An `Error` stands in for the exception it caught, so `e.class_()` and
        the `class_name()` built on it answer that exception's class — mirroring
        Python's `except IndexError as e`, where `type(e)` is `IndexError`, not
        some wrapper. Without this, `class_name()` would answer the internal
        `Error`.
        `kind()` is the explicit spelling of the same answer.
        """
        return self.kind()

    def class_name(self) -> Str:
        return Str(self.kind().__name__)

    def is_instance(self, type_: type | Tuple) -> Boolean:
        """Transparent identity, like `class_` — ask the exception, not the wrapper.

        `Object.is_instance` asks about `self`, and `self` is the `Error`, so it
        would tell a handler that fired *because* the error is a `ValueError`
        that it is not one — an answer about the wrapper, which `class_`'s
        docstring says is the one object an `Error` must never be.

        The multi-way handler depends on it. `if` is banned and `except_`
        chaining needs the kinds up front, so catching `Exception` once and
        dispatching inside on `e.is_instance(...)` is how POOP spells several
        `except` clauses.

        Asked here rather than delegated to `Object.is_instance` because the
        check runs against `kind()`, not against `self`.
        """
        return to_boolean(
            fits(type_, "is_instance", lambda kind: issubclass(self.kind(), kind))
        )

    def cause(self) -> Error | NoneClass:
        """The error this one was raised from — `__cause__`, as a message.

        `none` when it was raised from nothing, or from `None`.
        """
        return _linked(self._exception.__cause__)

    def context(self) -> Error | NoneClass:
        """The error being handled when this one was raised — `__context__`.

        `none` when the context was suppressed, which the raw dunder does not
        say: POOP composes its own failures with `raise … from None` while
        CPython's native exception is still being handled, so `__context__`
        would hand a handler CPython's wording (`list index out of range`)
        for almost every error POOP composes. Suppressed is also what the
        uncaught report leaves out, so a handler and the terminal see one
        chain.
        """
        exception = self._exception
        if exception.__suppress_context__:
            return none
        return _linked(exception.__context__)

    def raise_(self) -> Never:
        """Signal this error again — POOP's substitute for a bare `raise`.

        `raise_` is also a *class-side* message, so without this `e.raise_()`
        would answer `ValueError does not understand #raise_` — false, since
        `ValueError` does understand `#raise_`.

        `e.kind().raise_(e.message())` builds a **new** exception. This
        re-raises the one that was caught, so its
        identity, its notes and its traceback survive — which is what a handler
        that logs and rethrows actually wants, and what Python's bare `raise`
        does.
        """
        raise self._exception

    @property
    def args(self) -> Tuple:
        """What the exception was built from — Python's `e.args`."""
        return arguments_of(self._exception)

    @args.setter
    def args(self, value: object) -> None:
        set_arguments(self._exception, value)

    def add_note(self, note: object) -> NoneClass:
        """Attach a line to the exception, which the reports print under it.

        Kept by the exception, not by this wrapper, so it is still there when
        `raise_` signals it again.
        """
        return add_note(self._exception, note)

    def _state(self) -> dict[str, object]:
        """The public state a program's own exception class stored on the instance.

        A mirror carries no state of its own (`__slots__ = ()`), so this is
        empty for every builtin kind; a `class Field(Exception)` whose
        `__init__` wrote `self.code` fills it, and a handler reads it as
        `e.code`. `is_message` keeps the rule
        `dir` applies everywhere: a private or dunder name is not forwarded.
        """
        # A module's exception, such as `urllib.error.HTTPError`, keeps natives
        # as its state; what it answers is `_answers`, below. What a program's
        # subclass of one stored is POOP's.
        module = bool(_answers(self._exception))
        return {
            name: value
            for name, value in vars(self._exception).items()
            if is_message(name)
            and not (module and not isinstance(value, (Object, PoopMeta)))
        }

    def _programs_own(self, name: str) -> bool:
        """Whether the exception's class answers `name` as a program wrote it."""
        return programs_own(type(self._exception), name)

    def dir(self) -> List:
        # The wrapper's messages and the exception's forwarded state, as one
        # listing: `Object.dir` reads `builtins.dir(self)`, which cannot see
        # what `does_not_understand` answers.
        names = sorted(
            {
                *(n for n in builtins.dir(self) if is_message(n)),
                *self._state(),
                *_answers(self._exception),
                *(
                    n
                    for n in builtins.dir(self._exception)
                    if is_message(n) and self._programs_own(n)
                ),
            }
        )
        return List(*(Str(name) for name in names))

    def __eq__(self, other: object) -> Boolean:
        # Two wrappers over one exception are one error: `Try` builds a fresh
        # `Error` per handler, and the error `raise_` re-signals must compare
        # equal to the one first caught, the identity its docstring promises.
        # The shape `_MethodBlock` uses for a bound
        # method: equal by what is wrapped, never by the wrapper. So is the
        # exception the program built and raised, and an `__eq__` its class
        # wrote is the one that answers.
        exception, held = self._exception, held_by(other)
        if self._programs_own("__eq__"):
            return to_boolean(exception == held)
        if exception is held:
            return to_boolean(True)
        return unequal(held)

    def is_identical(self, other: object) -> Boolean:
        return to_boolean(self._exception is held_by(other))

    def not_identical(self, other: object) -> Boolean:
        return to_boolean(self._exception is not held_by(other))

    def __hash__(self) -> int:
        return hash(self._exception)

    def does_not_understand(self, name: Str) -> object:
        """Refuse under the caught exception's name, not the wrapper's.

        The same transparency `class_()`, `class_name()` and `__str__` keep.
        `explain` labels a receiver with
        `type(obj).__name__`, and the cloak below answers `object` — right for
        the class, wrong for an instance that stands for exactly one exception
        and names it everywhere else. Python agrees: `except ZeroDivisionError
        as e` reports `'ZeroDivisionError' object has no attribute 'zzz'`.

        The label is composed from `self.kind().name()` — a `#name` sent to the
        class, and answered — so a plain refusal of `e.name()` would be built
        out of the very message it claims the receiver does not understand.
        `name` and `superclass` are class-side and an `Error` is an instance,
        so they are refused, by a sentence that says so: the counterpart of
        `#upper asks an instance; send it to one`.
        """
        raw = str(name)
        # What a module's exception answers (`e.code` on an `HTTPError`) is
        # read off the exception itself, attributes and messages alike.
        if raw in _answers(self._exception):
            return _as_block(_answer(self._exception, raw))
        # Forwarded before any refusal: the state a program's class attached
        # is the one thing about the exception the wrapper did not know.
        state = self._state()
        if raw in state:
            return _as_block(state[raw])
        # What the program's class defines: its methods, its properties and its
        # constants, read off the exception so that `self` is the exception.
        if self._programs_own(raw):
            return _as_block(getattr(self._exception, raw))
        kind = self.kind()
        label = kind.__name__
        # A `BaseException` native the class side already refuses by name —
        # worded the same here, not in the generic sentence.
        native = getattr(kind, "_native", None)
        if refused_on_instance(raw) and native is not None and hasattr(native, raw):
            _refuse_python_attribute(kind, raw, _PYTHON_ATTRIBUTES[raw])
        # `vars` down the metaclass MRO rather than `hasattr`: asking the class
        # is what raises here for a refusing descriptor, and a refusal is not an
        # answer. Only a real class-side message earns the redirect.
        if _answered_by_the_class_side(kind, raw):
            raise MessageNotUnderstood(
                not_understood(label, raw, f"#{raw} asks a class; send it to #kind()"),
                name=raw,
                obj=self,
            )
        if self._programs_own("does_not_understand"):
            return cast("Object", self._exception).does_not_understand(name)
        raise MessageNotUnderstood(explain(self, raw, label), name=raw, obj=self)

    def __str__(self) -> str:
        # Built on the identity `class_()` already answers, not on the wrapper:
        # `Error` is a `poop.types` detail user code can neither name nor
        # construct, so it does not print itself — the same argument `class_()`
        # makes above. An empty message degrades
        # to the bare class name rather than a dangling colon, as `describe`
        # does for the same reason.
        name = self.kind().__name__
        message = self.message()
        return f"{name}: {message}" if str(message) else name

    def __repr__(self) -> str:
        if written_by_program(self._exception, "__repr__"):
            return repr(self._exception)
        return str(self)
