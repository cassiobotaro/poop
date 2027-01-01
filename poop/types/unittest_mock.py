"""`Unittest.mock`: Python's `unittest.mock`, as a class held by `Unittest`.

A mock wraps Python's, which records the calls and checks them
(`doc/adr/0362-unittest-holds-mock.md`). What a call is given and what it
answers stay the program's own objects, so Python compares and prints them in
POOP's words.
"""

import inspect
import operator
import pprint
import re
import types
from typing import TYPE_CHECKING, Any, ClassVar, Self, cast
from unittest import mock as py

from poop.types import mirrors
from poop.types._alias import unalias
from poop.types._attr_guard import _checked_name
from poop.types._bridge import to_poop, to_python
from poop.types._descriptor import message
from poop.types._live import Crossing, viewed
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._selectors import is_message
from poop.types._unequal import programs_own, settled
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.block import Block
from poop.types.boolean import false, to_boolean, true
from poop.types.coroutine import Coroutine
from poop.types.dict import Dict
from poop.types.error import Error
from poop.types.exceptions import module_mirror, poop_class_of
from poop.types.file import File
from poop.types.list import List
from poop.types.meta import PoopMeta
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple
lazy from poop.types.boolean import Boolean
lazy from poop.types.none import NoneClass

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Callable, Iterator

InvalidSpecError = module_mirror(cast("Any", py).InvalidSpecError, "Exception")

# What Python's text says of a mock beyond its name: where it is in memory.
_ID = re.compile(r" id='\d+'")


_AT_THE_END = object()


# --- the names `mock` compares by identity ------------------------------------


class SentinelObject(Object, name="SentinelObject"):
    """A name that is equal to itself alone: `Unittest.mock.sentinel.found`."""

    __slots__ = ("_name",)

    def __init__(self, name: str) -> None:
        self._name = name

    def __deepcopy__(self, memo: dict[int, Any]) -> Self:
        return self

    def __copy__(self) -> Self:
        return self

    def __str__(self) -> str:
        return f"sentinel.{self._name}"

    __repr__ = __str__


class SentinelMaker(Object, name="sentinel"):
    """Answers every name with an object of its own, the same each time."""

    __slots__ = ("_made",)

    def __init__(self) -> None:
        self._made: dict[str, SentinelObject] = {}

    def does_not_understand(self, name: Str) -> SentinelObject:
        text = str(name)
        return self._made.setdefault(text, SentinelObject(text))


SENTINEL = SentinelMaker()
DEFAULT = SENTINEL.does_not_understand(Str("DEFAULT"))


class Anything(Object, name="ANY"):
    """`Unittest.mock.ANY`: equal to every object."""

    __slots__ = ()

    # Asked by an operand that knows nothing of it.
    _compares: ClassVar[bool] = True
    _may_equal_any: ClassVar[bool] = True

    def __eq__(self, other: object) -> Boolean:
        return true

    def __ne__(self, other: object) -> Boolean:
        return false

    __hash__ = None  # type: ignore[assignment] — equal to what hashes otherwise

    def __str__(self) -> str:
        return "<ANY>"

    __repr__ = __str__


ANY = Anything()


# --- between the program's objects and Python's mocks -------------------------


def native_of(value: object) -> Any:  # noqa: ANN401 — a value of any kind
    """`value` as a mock of Python's holds it.

    A mock goes in as the one it wraps, which records its calls in the parent.
    Every other object of the program's goes in as it is.
    """
    if value is DEFAULT:
        return py.DEFAULT
    # By its class: a mock answers its spec's to `isinstance`.
    if issubclass(type(value), (NonCallableMock, SpecdFunction, Call)):
        return cast("Any", value)._native
    return value


def shown(value: object) -> Any:  # noqa: ANN401, PLR0911 — one answer for each kind
    """`native_of` the other way."""
    kind = type(value)
    if value is py.DEFAULT:
        return DEFAULT
    if issubclass(kind, py.NonCallableMock) or hasattr(kind, "_poop_shown"):
        return _wrapped(value)
    if kind is types.FunctionType and hasattr(value, "mock"):
        return _wrapped(value)
    if issubclass(kind, _KINDS_OF_CALL):
        return Call._of(value)
    if kind is _CALL_LIST:
        return viewed(value, _CALLS, CallList)
    if kind in (_Effect, _AsyncEffect, _Answers):
        return cast("Any", value).given
    if kind is types.MethodType:
        return Block(lambda *args, **kwargs: _sent(value, args, kwargs))
    return to_poop(value)


_KINDS_OF_CALL = (type(py.call),)
_CALL_LIST = type(py.Mock().mock_calls)


def _wrapped(native: Any) -> Any:  # noqa: ANN401 — a mock, or an autospecced function
    """The program's object for `native`, the same one each time."""
    held = vars(native)
    if (poop := held.get("_poop")) is None:
        kind = type(native)
        made = (
            SpecdFunction
            if kind is types.FunctionType
            else next(MIRRORED[base] for base in kind.__mro__ if base in MIRRORED)
        )
        poop = object.__new__(made)
        object.__setattr__(poop, "_native", native)
        # `setdefault`: two threads may both have found nothing.
        poop = held.setdefault("_poop", poop)
    return poop


def _call_of(value: object) -> Any:  # noqa: ANN401 — a call, or what is compared with one
    """`value` as Python compares it with a call: a tuple of the parts written."""
    if isinstance(value, Call):
        return value._native
    if not isinstance(value, Tuple):
        return value
    parts: list[object] = []
    for part in value:
        if isinstance(part, Dict):
            parts.append({_faithful(key): item for key, item in part._data.items()})
        elif isinstance(part, Tuple):
            parts.append(tuple(part))
        else:
            parts.append(_faithful(part))
    return tuple(parts)


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is Python's
    """`fn`'s answer, with a refusal of Python's raised as its mirror.

    An error a `side_effect` raises, or a program's own, passes as it is.
    """
    try:
        return fn(*args, **kwargs)
    except (
        AssertionError,
        AttributeError,
        RuntimeError,
        StopAsyncIteration,
        StopIteration,
        TypeError,
        ValueError,
        cast("Any", py).InvalidSpecError,
    ) as exc:
        mirror = poop_class_of(exc)
        if type(exc) is mirror:
            raise
        raise mirror(*(_worded(arg) for arg in exc.args)) from None


def _worded(text: object) -> object:
    return _ID.sub("", text) if isinstance(text, str) else text


def _sent(
    native: Any,  # noqa: ANN401 — a mock, or a message of one
    args: tuple[object, ...],
    kwargs: dict[str, Any],
) -> Any:  # noqa: ANN401 — a value of any kind
    """What a mock answers a call of the program's."""
    result = answer(native, *args, **kwargs)
    if inspect.iscoroutine(result):
        return Coroutine._of(_awaited(result))
    return shown(result)


async def _awaited(coroutine: Any) -> object:  # noqa: ANN401 — an `AsyncMock`'s
    try:
        return shown(await coroutine)
    except (StopAsyncIteration, TypeError) as exc:
        if type(exc) is poop_class_of(exc):
            raise
        raise poop_class_of(exc)(*exc.args) from None


# --- what a call does instead of answering ------------------------------------


class _Effect:
    """A block given as a `side_effect`, whose answer goes in as Python's."""

    def __init__(self, given: Callable[..., object]) -> None:
        self.given = given

    def __call__(self, *args: object, **kwargs: object) -> object:
        return native_of(self.given(*args, **kwargs))


class _AsyncEffect:
    """An async method given as a `side_effect`, awaited as Python awaits one."""

    def __init__(self, given: Callable[..., Any]) -> None:
        self.given = given
        inspect.markcoroutinefunction(cast("Any", self))

    async def __call__(self, *args: object, **kwargs: object) -> object:
        return native_of(await self.given(*args, **kwargs))


class _Answers:
    """A collection given as a `side_effect`: one answer, or error, a call."""

    def __init__(self, given: Any) -> None:  # noqa: ANN401 — a collection of any class
        self.given = given
        self.left = iter(given)

    def __iter__(self) -> Self:
        return self

    def __next__(self) -> object:
        return _raised_or(next(self.left))


def _raised_or(value: object) -> object:
    """`value`, or the exception it stands for."""
    return value._exception if isinstance(value, Error) else native_of(value)


def _effect_of(value: object) -> object:
    if _is_absent(value):
        return None
    if isinstance(value, (_Effect, _AsyncEffect, _Answers)):
        return value
    plain = _raised_or(value)
    if isinstance(plain, BaseException) or (
        isinstance(plain, type) and issubclass(plain, BaseException)
    ):
        return plain
    if plain is py.DEFAULT or issubclass(type(plain), py.NonCallableMock):
        return plain
    if callable(value):
        written = function_of(value)
        return (
            _AsyncEffect(value)
            if inspect.iscoroutinefunction(written)
            else _Effect(value)
        )
    try:
        return _Answers(value)
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(
            "#side_effect must be a block, an exception or a collection, "
            f"got {article(type(value).__name__)}"
        ) from None


# --- what a mock is made after ------------------------------------------------


def function_of(value: object) -> object:
    """The Python function behind a block or a method, as `inspect` reads it."""
    while True:
        if isinstance(value, message):
            value = value._entry
        elif isinstance(value, Block):
            value = value._fn
        else:
            break
    written = inspect.unwrap(value) if callable(value) else value
    # An async method answers its coroutine from a synchronous function.
    if not inspect.iscoroutinefunction(written):
        return value
    if isinstance(value, types.MethodType) and not isinstance(
        written, types.MethodType
    ):
        # Read off an object, it is sent everything but the receiver.
        return types.MethodType(written, value.__self__)
    return written


def spec_of(value: object) -> Any:  # noqa: ANN401 — a value of any kind
    """`value` as Python reads a spec.

    A class of POOP's refuses to hand out what its instances answer, so Python
    is given a class of its own that holds the same functions, and `_real_of`
    answers the one it stands for.
    """
    return _specd(value, {})


def _specd(value: object, seen: dict[int, object]) -> Any:  # noqa: ANN401, PLR0911 — one answer for each kind
    if _is_absent(value):
        return None
    if id(value) in seen:
        return seen[id(value)]
    kind = type(value)
    if issubclass(kind, (NonCallableMock, SpecdFunction)):
        return cast("Any", value)._native
    if isinstance(value, type):
        real = unalias(value)
        return _specd_class(real, seen) if isinstance(real, PoopMeta) else real
    if kind in (List, Tuple):
        return [_faithful(name) for name in cast("Any", value)]
    if isinstance(value, (Block, message)):
        return function_of(value)
    if kind.__module__ == "__main__" and isinstance(kind, PoopMeta):
        # Not built: its attributes are the ones the program's object holds.
        twin: Any = object.__new__(_specd_class(kind, seen))
        seen[id(value)] = twin
        for name, held in getattr(value, "__dict__", {}).items():
            vars(twin)[name] = _specd_attribute(held, seen)
        return twin
    return value


def _specd_attribute(value: object, seen: dict[int, object]) -> object:
    # A list a program's object holds is a value, and no list of names.
    return value if type(value) in (List, Tuple) else _specd(value, seen)


def _specd_class(real: type, seen: dict[int, object]) -> type:
    if id(real) in seen:
        return cast("type", seen[id(real)])
    twin: Any = type(real.__name__, (), {"_poop_real": real})
    seen[id(real)] = twin
    for klass in reversed(real.__mro__[:-1]):
        if klass is Object:
            continue
        for name, entry in list(vars(klass).items()):
            if not is_message(name) and name not in _READ_OFF_A_CLASS:
                continue
            type.__setattr__(twin, name, _specd_entry(entry, seen))
    return twin


# The dunders that say how a class is called, what it holds, and what a
# `MagicMock` of it answers.
_READ_OFF_A_CLASS = (
    {"__init__", "__call__", "__dataclass_fields__", "__signature__"}
    | {
        f"__{name}__"
        for name in [
            "len",
            "getitem",
            "setitem",
            "delitem",
            "contains",
            "iter",
            "next",
            "enter",
            "exit",
            "aenter",
            "aexit",
            "aiter",
            "anext",
            "lt",
            "le",
            "gt",
            "ge",
            "neg",
            "pos",
            "abs",
            "invert",
            "int",
            "float",
            "complex",
            "index",
            "bool",
        ]
    }
    | {
        f"__{side}{name}__"
        for side in ("", "r", "i")
        for name in [
            "add",
            "sub",
            "mul",
            "matmul",
            "truediv",
            "floordiv",
            "mod",
            "lshift",
            "rshift",
            "and",
            "xor",
            "or",
            "pow",
        ]
    }
)


def _specd_entry(entry: object, seen: dict[int, object]) -> object:
    written = entry._entry if isinstance(entry, message) else entry
    if isinstance(written, (staticmethod, classmethod)):
        return type(written)(cast("Any", function_of(written.__func__)))
    if isinstance(written, (types.FunctionType, Block)):
        return function_of(written)
    if isinstance(written, property):
        return written
    return _specd_attribute(written, seen)


def _real_of(kind: type) -> type:
    """The class of the program's `kind` stands for, or `kind` itself."""
    return vars(kind).get("_poop_real", kind)


# --- calls --------------------------------------------------------------------


class Call(Object, name="call"):
    """A call a mock received, or one it is expected to have.

    `Unittest.mock.call(1, b=2)` is a call of the mock itself, and
    `Unittest.mock.call.save(1)` one of its `save`.
    """

    __slots__ = ("_native",)

    _native: Any

    _compares: ClassVar[bool] = True

    @classmethod
    def _of(cls, native: object) -> Self:
        call = object.__new__(cls)
        call._native = native
        return call

    def __call__(self, /, *args: object, **kwargs: object) -> Call:
        return Call._of(self._native(*args, **kwargs))

    def does_not_understand(self, name: Str) -> Call:
        """The call of that name: every message is one a mock may be sent."""
        return Call._of(getattr(self._native, str(name)))

    @property
    def args(self) -> Tuple:
        return Tuple(*self._native.args)

    @property
    def kwargs(self) -> Dict:
        return _named(self._native.kwargs)

    def call_list(self) -> List:
        """Every call along the way to this one, and this one."""
        return List(*map(Call._of, self._native.call_list()))

    def __iter__(self) -> Iterator[object]:
        """Its parts: the name, unless it is a mock's last, the arguments, and the named ones."""
        for part in tuple.__iter__(self._native):
            if isinstance(part, tuple):
                yield Tuple(*part)
            elif isinstance(part, dict):
                yield _named(part)
            else:
                yield Str(part)

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, (Call, Tuple)):
            return settled(other)
        return to_boolean(self._native == _call_of(other))

    __hash__ = None  # type: ignore[assignment] — Python's holds a `dict`

    def __str__(self) -> str:
        return repr(self._native)

    __repr__ = __str__


def _named(kwargs: dict[str, object]) -> Dict:
    return Dict._wrapping({Str(name): cast("Object", kwargs[name]) for name in kwargs})


class CallList(List, name="CallList"):
    """The calls a mock received: a `list` that is searched for a run of them."""

    __slots__ = ()

    def __contains__(self, item: object) -> bool:
        if not isinstance(item, List):
            return super().__contains__(item)
        run = len(item._items)
        return any(
            self._items[start : start + run] == item._items
            for start in range(len(self._items) - run + 1)
        )

    def __str__(self) -> str:
        """One call to a line when they do not fit in one, as Python writes them."""
        return pprint.pformat([_call_of(item) for item in self._items])

    __repr__ = __str__


call = Call._of(py.call)

_CALLS = Crossing(Call._of, _call_of)


# --- mocks --------------------------------------------------------------------


def _optional_name(value: object) -> str | None:
    if _is_absent(value):
        return None
    if isinstance(value, (Str, str)):
        return str(value)
    raise mirrors.TypeError(f"#name must be a str, got {article(type(value).__name__)}")


def configured(kwargs: dict[str, Any]) -> dict[str, Any]:
    """The attributes a mock is made with, as Python's takes them.

    A name may reach into a child: `**{"save.return_value": 3}`.
    """
    return {name: _crossed(name, value) for name, value in kwargs.items()}


def _crossed(name: str, value: object) -> object:
    last = name.rpartition(".")[2]
    return _effect_of(value) if last == "side_effect" else native_of(value)


def _made(poop: Any, base: Any, **kwargs: object) -> None:  # noqa: ANN401 — a mock of any class
    """Build the mock of Python's that `poop` wraps, which `poop` already holds.

    Python's constructor sends messages too, so an override runs before it ends.
    """
    kind = type(poop)
    if kind.__module__ == "__main__":
        base = _program_kind(kind, base)
    native = answer(base.__new__, base, **kwargs)
    vars(native)["_poop"] = poop
    object.__setattr__(poop, "_native", native)
    answer(native.__init__, **kwargs)


# What Python's mocks send themselves, or a child, and a program may override.
_SENT = [
    "assert_any_await",
    "assert_any_call",
    "assert_awaited",
    "assert_awaited_once",
    "assert_awaited_once_with",
    "assert_awaited_with",
    "assert_called",
    "assert_called_once",
    "assert_called_once_with",
    "assert_called_with",
    "assert_has_awaits",
    "assert_has_calls",
    "assert_not_awaited",
    "assert_not_called",
    "attach_mock",
    "configure_mock",
    "mock_add_spec",
    "reset_mock",
]


def _program_kind(kind: type, base: Any) -> Any:  # noqa: ANN401 — one of Python's mocks
    """`base`, which sends the program what its class `kind` overrides.

    Its children are built as `kind` is.
    """

    def child(self: Any, /, **kwargs: Any) -> object:  # noqa: ANN401 — Python's own arguments
        made = super(built, self)._get_child_mock(**kwargs)
        return kind(**kwargs)._native if isinstance(made, built) else made

    def sent(name: str) -> Callable[..., object]:
        def send(self: Any, /, *args: object, **kwargs: object) -> object:  # noqa: ANN401 — as above
            # `reset_mock` is handed the mocks already visited, Python's own.
            seen = () if name == "reset_mock" else map(shown, args)
            named = {key: shown(value) for key, value in kwargs.items()}
            return native_of(getattr(vars(self)["_poop"], name)(*seen, **named))

        return send

    hooks = {name: sent(name) for name in _SENT if programs_own(kind, name)}
    built: Any = type(kind.__name__, (base,), {**hooks, "_get_child_mock": child})
    built._built = built
    return built


def _past(native: Any) -> Any:  # noqa: ANN401 — a mock of Python's
    """`native` seen past the program's overrides, for what `super()` is sent."""
    built = getattr(type(native), "_built", None)
    return native if built is None else cast("Any", super)(built, native)


class NonCallableMock(Object, name="NonCallableMock"):
    """Answers every message with another mock, and records what it was sent."""

    __slots__ = ("__weakref__", "_native")

    _native: Any

    _BASE: ClassVar[type] = py.NonCallableMock

    def __init__(
        self,
        spec: object = None,
        wraps: object = None,
        name: Str | NoneClass | None = None,
        spec_set: object = None,
        unsafe: Boolean | None = None,
        **kwargs: object,
    ) -> None:
        _made(
            self,
            self._BASE,
            **_specs(spec, spec_set),
            wraps=None if _is_absent(wraps) else wraps,
            name=_optional_name(name),
            unsafe=_unwrap_bool(unsafe, False),
            **configured(kwargs),
        )

    # --- what it answers ---

    def __getattribute__(self, name: str) -> Any:  # noqa: ANN401 — a value of any kind
        if name.startswith("_"):
            return object.__getattribute__(self, name)
        native = object.__getattribute__(self, "_native")
        # What a program assigned stands in front, as in Python.
        if name in vars(native) or _stands_for_the_spec_s(native, name):
            return shown(answer(getattr, native, name))
        return object.__getattribute__(self, name)

    def __getattr__(self, name: str) -> Any:  # noqa: ANN401 — a value of any kind
        if name.startswith("_"):
            raise AttributeError(name)
        return shown(answer(getattr, self._native, name))

    def __setattr__(self, name: str, value: object) -> None:
        if name.startswith("_") or isinstance(
            inspect.getattr_static(type(self), name, None)
            if _own(self, name)
            else None,
            property,
        ):
            object.__setattr__(self, name, value)
            return
        answer(setattr, self._native, name, _crossed(name, value))

    def __delattr__(self, name: str) -> None:
        answer(delattr, self._native, name)

    def __dir__(self) -> list[str]:
        return dir(self._native)

    @property
    def __class__(self) -> type:
        """Its spec's class, so `is_instance` answers as the object would."""
        native = object.__getattribute__(self, "_native")
        spec = vars(native).get("_spec_class")
        return type(self) if spec is None else _real_of(spec)

    def set_attr(self, name: Str, value: object) -> NoneClass:
        setattr(self, _checked_name(name), value)
        return none

    # --- what it was sent ---

    called = property(lambda self: shown(self._native.called))
    call_count = property(lambda self: shown(self._native.call_count))
    call_args = property(lambda self: shown(self._native.call_args))
    call_args_list = property(lambda self: shown(self._native.call_args_list))
    mock_calls = property(lambda self: shown(self._native.mock_calls))
    method_calls = property(lambda self: shown(self._native.method_calls))
    return_value = property(lambda self: shown(self._native.return_value))
    side_effect = property(lambda self: shown(self._native.side_effect))

    def assert_called(self) -> NoneClass:
        return shown(answer(_past(self._native).assert_called))

    def assert_called_once(self) -> NoneClass:
        return shown(answer(_past(self._native).assert_called_once))

    def assert_not_called(self) -> NoneClass:
        return shown(answer(_past(self._native).assert_not_called))

    def assert_called_with(self, /, *args: object, **kwargs: object) -> NoneClass:
        return shown(answer(_past(self._native).assert_called_with, *args, **kwargs))

    def assert_called_once_with(self, /, *args: object, **kwargs: object) -> NoneClass:
        return shown(
            answer(_past(self._native).assert_called_once_with, *args, **kwargs)
        )

    def assert_any_call(self, /, *args: object, **kwargs: object) -> NoneClass:
        return shown(answer(_past(self._native).assert_any_call, *args, **kwargs))

    def assert_has_calls(
        self, calls: object, any_order: Boolean | None = None
    ) -> NoneClass:
        expected = _calls(calls, "assert_has_calls")
        ordered = _unwrap_bool(any_order, False)
        return shown(answer(_past(self._native).assert_has_calls, expected, ordered))

    # --- changing it ---

    def reset_mock(
        self,
        *,
        return_value: Boolean | None = None,
        side_effect: Boolean | None = None,
    ) -> NoneClass:
        _past(self._native).reset_mock(
            return_value=_unwrap_bool(return_value, False),
            side_effect=_unwrap_bool(side_effect, False),
        )
        return none

    def configure_mock(self, /, **kwargs: object) -> NoneClass:
        return shown(answer(_past(self._native).configure_mock, **configured(kwargs)))

    def attach_mock(self, mock: object, attribute: Str) -> NoneClass:
        child = _a_mock(mock, "attach_mock")
        name = str(_optional_name(attribute))
        return shown(answer(_past(self._native).attach_mock, child, name))

    def mock_add_spec(self, spec: object, spec_set: Boolean | None = None) -> NoneClass:
        limited = _unwrap_bool(spec_set, False)
        return shown(answer(_past(self._native).mock_add_spec, spec_of(spec), limited))

    def __str__(self) -> str:
        return _ID.sub("", str(to_python(self._native.__str__())))

    def __repr__(self) -> str:
        return _ID.sub("", repr(self._native))


def _own(poop: object, name: str) -> bool:
    return programs_own(type(poop), name)


def _stands_for_the_spec_s(native: Any, name: str) -> bool:  # noqa: ANN401 — a mock of Python's
    """Whether `name` is `Object`'s, and the spec's class wrote its own."""
    spec = vars(native).get("_spec_class")
    return (
        spec is not None and name in vars(Object) and programs_own(_real_of(spec), name)
    )


def _specs(spec: object, spec_set: object) -> dict[str, object]:
    return {"spec": spec_of(spec), "spec_set": spec_of(spec_set)}


def _calls(value: object, selector: str) -> list[object]:
    if isinstance(value, (List, Tuple)):
        return [_call_of(item) for item in value]
    raise mirrors.TypeError(
        f"#{selector}'s calls must be a list of calls, "
        f"got {article(type(value).__name__)}"
    )


def _a_mock(value: object, selector: str) -> Any:  # noqa: ANN401 — a mock of Python's
    if issubclass(type(value), (NonCallableMock, SpecdFunction)):
        return cast("Any", value)._native
    raise mirrors.TypeError(
        f"#{selector} expects a mock, got {article(type(value).__name__)}"
    )


class Mock(NonCallableMock, name="Mock"):
    """A mock that can be called, and answers its `return_value`."""

    __slots__ = ()

    _BASE = py.Mock

    def __init__(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        spec: object = None,
        side_effect: object = None,
        return_value: object = DEFAULT,
        wraps: object = None,
        name: Str | NoneClass | None = None,
        spec_set: object = None,
        unsafe: Boolean | None = None,
        **kwargs: object,
    ) -> None:
        _made(
            self,
            self._BASE,
            **_specs(spec, spec_set),
            side_effect=_effect_of(side_effect),
            return_value=native_of(return_value),
            wraps=None if _is_absent(wraps) else wraps,
            name=_optional_name(name),
            unsafe=_unwrap_bool(unsafe, False),
            **configured(kwargs),
        )

    def __call__(self, /, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — a value of any kind
        return _sent(self._native, args, kwargs)


class SpecdFunction(Mock, name="function"):
    """What `create_autospec` answers for a method: it checks the arguments.

    On a class it is a method, sent the receiver first.
    """

    __slots__ = ()

    def __getattribute__(self, name: str) -> Any:  # noqa: ANN401 — a value of any kind
        # Python writes the assertions on the function itself, where they would
        # stand in front as what a program assigned does.
        if name in _SENT:
            if name in vars(object.__getattribute__(self, "_native")):
                awaited = vars(AsyncMock).get(name)
                if awaited is not None:
                    return awaited.__get__(self, AsyncMock)
            return object.__getattribute__(self, name)
        return super().__getattribute__(name)

    def __get__(self, instance: object, owner: type | None = None) -> object:
        return self if instance is None else _Bound(self, instance)

    def reset_mock(self, **kwargs: object) -> NoneClass:
        answer(self._native.reset_mock, **kwargs)
        return none

    def __str__(self) -> str:
        return f"<function {self._native.__name__}>"

    __repr__ = __str__


class _Bound(SpecdFunction, name="function"):
    """An autospecced method read off an object: the same mock, with a receiver."""

    __slots__ = ("_receiver",)

    def __init__(self, function: SpecdFunction, receiver: object) -> None:
        object.__setattr__(self, "_native", function._native)
        self._receiver = receiver

    def __call__(self, /, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — a value of any kind
        return _sent(self._native, (self._receiver, *args), kwargs)

    def __get__(self, instance: object, owner: type | None = None) -> object:
        return self


# --- mocks that answer operators ----------------------------------------------


def _slot(mock: Any, slot: str) -> Any:  # noqa: ANN401 — a mock, and one of its own
    """The mock behind an operator, unless the spec's class answers no such one."""
    if (method := getattr(mock._native, slot, None)) is None:
        raise mirrors.TypeError(
            f"{type(mock).__name__} was made after a class that writes no {slot}"
        )
    return method


def _operator(slot: str, *, binary: bool) -> Callable[..., Any]:
    def send(self: Any, *args: object) -> Any:  # noqa: ANN401 — a value of any kind
        if binary and getattr(self._native, slot, None) is None:
            return NotImplemented
        return shown(answer(_slot(self, slot), *map(native_of, args)))

    return send


def _converted(mock: Any, slot: str) -> Any:  # noqa: ANN401 — a native of the slot's kind
    return to_python(answer(_slot(mock, slot)))


class _Magic:
    """The operators and protocols a `MagicMock` answers, as Python's does.

    Each is a mock too: `Unittest.mock.MagicMock(**{"__len__.return_value": 3})`.
    """

    __slots__ = ()

    _native: Any
    _compares: ClassVar[bool] = True
    # What a program set its `__eq__` to answer.
    _may_equal_any: ClassVar[bool] = True
    # `slot_value` asks a mock for its `__int__` and the like.
    _converts: ClassVar[bool] = True

    # `n` for each operator Python hands two operands.
    locals().update(
        {
            f"__{side}{name}__": _operator(f"__{side}{name}__", binary=True)
            for side in ("", "r", "i")
            for name in [
                "add",
                "sub",
                "mul",
                "matmul",
                "truediv",
                "floordiv",
                "mod",
                "lshift",
                "rshift",
                "and",
                "xor",
                "or",
                "pow",
            ]
        }
        | {
            f"__{name}__": _operator(f"__{name}__", binary=True)
            for name in ("lt", "le", "gt", "ge", "divmod", "rdivmod")
        }
        | {
            f"__{name}__": _operator(f"__{name}__", binary=False)
            for name in [
                "neg",
                "pos",
                "abs",
                "invert",
                "floor",
                "ceil",
                "trunc",
                "getitem",
                "setitem",
                "delitem",
                "enter",
                "exit",
                "aenter",
                "aexit",
            ]
        }
    )

    def __eq__(self, other: object) -> Boolean:
        theirs = native_of(other)
        if isinstance(theirs, py.MagicMixin):
            # Python asks each of the two, and compares them by identity last.
            return to_boolean(bool(answer(operator.eq, self._native, theirs)))
        found = answer(self._native.__eq__, theirs)
        return settled(other) if found is NotImplemented else to_boolean(bool(found))

    def __hash__(self) -> int:
        return int(cast("Any", to_python(answer(self._native.__hash__))))

    def __bool__(self) -> bool:
        # A mock made after a class with no `__bool__` is true, as any object is.
        told = getattr(self._native, "__bool__", None)
        return told is None or bool(answer(told))

    def __len__(self) -> int:
        return int(cast("Any", to_python(answer(_slot(self, "__len__")))))

    def __int__(self) -> int:
        return _converted(self, "__int__")

    def __float__(self) -> float:
        return _converted(self, "__float__")

    def __complex__(self) -> complex:
        return _converted(self, "__complex__")

    def __index__(self) -> int:
        return _converted(self, "__index__")

    def __fspath__(self) -> str | bytes:
        return _converted(self, "__fspath__")

    def __contains__(self, item: object) -> bool:
        return bool(answer(_slot(self, "__contains__"), native_of(item)))

    def __iter__(self) -> Iterator[object]:
        return map(shown, answer(_slot(self, "__iter__")))

    async def __aiter__(self) -> AsyncIterator[object]:
        # Python's answer has no `__aiter__` of its own for an `async for` here.
        stream = answer(_slot(self, "__aiter__"))
        while (value := await anext(stream, _AT_THE_END)) is not _AT_THE_END:
            yield shown(value)


class NonCallableMagicMock(_Magic, NonCallableMock, name="NonCallableMagicMock"):
    """A `NonCallableMock` that answers operators too."""

    __slots__ = ()

    _BASE = py.NonCallableMagicMock

    __hash__ = _Magic.__hash__


class MagicMock(_Magic, Mock, name="MagicMock"):
    """A `Mock` that answers operators, `With` and a walk of what it holds."""

    __slots__ = ()

    _BASE = py.MagicMock

    __hash__ = _Magic.__hash__


class AsyncMock(_Magic, Mock, name="AsyncMock"):
    """A `Mock` whose answer is awaited, as an async method's is."""

    __slots__ = ()

    _BASE = py.AsyncMock

    __hash__ = _Magic.__hash__

    await_count = property(lambda self: shown(self._native.await_count))
    await_args = property(lambda self: shown(self._native.await_args))
    await_args_list = property(lambda self: shown(self._native.await_args_list))

    def assert_awaited(self) -> NoneClass:
        return shown(answer(_past(self._native).assert_awaited))

    def assert_awaited_once(self) -> NoneClass:
        return shown(answer(_past(self._native).assert_awaited_once))

    def assert_not_awaited(self) -> NoneClass:
        return shown(answer(_past(self._native).assert_not_awaited))

    def assert_awaited_with(self, /, *args: object, **kwargs: object) -> NoneClass:
        return shown(answer(_past(self._native).assert_awaited_with, *args, **kwargs))

    def assert_awaited_once_with(self, /, *args: object, **kwargs: object) -> NoneClass:
        return shown(
            answer(_past(self._native).assert_awaited_once_with, *args, **kwargs)
        )

    def assert_any_await(self, /, *args: object, **kwargs: object) -> NoneClass:
        return shown(answer(_past(self._native).assert_any_await, *args, **kwargs))

    def assert_has_awaits(
        self, calls: object, any_order: Boolean | None = None
    ) -> NoneClass:
        expected = _calls(calls, "assert_has_awaits")
        ordered = _unwrap_bool(any_order, False)
        return shown(answer(_past(self._native).assert_has_awaits, expected, ordered))


class ThreadingMock(_Magic, Mock, name="ThreadingMock"):
    """A `MagicMock` a test waits on until another thread calls it."""

    __slots__ = ()

    _BASE = py.ThreadingMock

    # How long a mock made with no `timeout` waits: written on the class.
    DEFAULT_TIMEOUT: ClassVar[object] = none

    __hash__ = _Magic.__hash__

    def __init__(
        self, /, *args: object, timeout: object = DEFAULT, **kwargs: object
    ) -> None:
        waits = type(self).DEFAULT_TIMEOUT if timeout is DEFAULT else timeout
        kwargs["timeout"] = to_python(waits)
        super().__init__(*cast("Any", args), **cast("Any", kwargs))

    def wait_until_called(self, *, timeout: object = DEFAULT) -> NoneClass:
        limit = {} if timeout is DEFAULT else {"timeout": to_python(timeout)}
        return shown(answer(self._native.wait_until_called, **limit))

    def wait_until_any_call_with(self, *args: object, **kwargs: object) -> NoneClass:
        return shown(answer(self._native.wait_until_any_call_with, *args, **kwargs))


class PropertyMock(Mock, name="PropertyMock"):
    """A mock that stands for a property: read, it is called with nothing.

    Assigned, it is called with the value.
    """

    __slots__ = ()

    _BASE = py.PropertyMock

    def __get__(self, instance: object, owner: type | None = None) -> Any:  # noqa: ANN401 — a value of any kind
        return self()

    def __set__(self, instance: object, value: object) -> None:
        self(value)


# The class of each mock Python builds, asked in the order of its bases.
MIRRORED: dict[type, type] = {
    py.PropertyMock: PropertyMock,
    py.ThreadingMock: ThreadingMock,
    py.AsyncMock: AsyncMock,
    py.MagicMock: MagicMock,
    py.Mock: Mock,
    py.NonCallableMagicMock: NonCallableMagicMock,
    py.NonCallableMock: NonCallableMock,
}


# --- the functions ------------------------------------------------------------


def create_autospec(
    spec: object,
    spec_set: Boolean | None = None,
    instance: Boolean | None = None,
    *,
    unsafe: Boolean | None = None,
    **kwargs: object,
) -> Any:  # noqa: ANN401 — a mock, or a function
    """A mock whose every attribute is made after `spec`'s, and checks its calls."""
    # A list here is a value, and no list of names.
    after = type(spec) if type(spec) in (List, Tuple) else spec
    made = answer(
        py.create_autospec,
        spec_of(after),
        _unwrap_bool(spec_set, False),
        _unwrap_bool(instance, False),
        unsafe=_unwrap_bool(unsafe, False),
        **configured(kwargs),
    )
    return shown(made)


def seal(mock: object) -> NoneClass:
    """Refuse, from now on, every message `mock` has no answer set for."""
    py.seal(_a_mock(mock, "seal"))
    return none


def mock_open(mock: object = None, read_data: object = None) -> Any:  # noqa: ANN401 — a mock
    """A mock that stands for `path.open`, whose file holds `read_data`."""
    given = None if _is_absent(mock) else _a_mock(mock, "mock_open")
    text = "" if _is_absent(read_data) else _faithful(read_data)
    if not isinstance(text, (str, bytes)):
        raise mirrors.TypeError(
            "#mock_open's read_data must be a str or a bytes, "
            f"got {article(type(read_data).__name__)}"
        )
    made: Any = py.mock_open(given, text)
    file = made.return_value
    # What POOP's `File` answers and Python's has no name for.
    file._mock_extend_spec_methods(
        [name for kind in File.__mro__ for name in vars(kind) if is_message(name)]
    )
    for name in ("read", "readlines"):
        reads = getattr(file, name)
        reads.side_effect = _reading(reads.side_effect)
    file.do.side_effect = lambda block: _each(file, block)
    return shown(made)


def _reading(effect: Callable[..., object]) -> Callable[..., object]:
    return lambda *args: effect(*map(to_python, args))


def _each(file: Any, block: Callable[[object], object]) -> object:  # noqa: ANN401 — a mock of a file
    for line in file:
        block(to_poop(line))
    return file
