"""`Unittest.mock.patch`: Python's patchers over a program's objects.

Python's own `_patch` chooses the mock, puts it in place and takes it out. It is
handed a stand-in for the target, which writes on the program's class or
object, and on a module of POOP's
(`doc/adr/0363-a-patch-replaces-a-message-of-a-mirrored-module.md`).
"""

import builtins
import inspect
from types import LazyImportType
from typing import TYPE_CHECKING, Any, Never, cast, final
from unittest import mock as py

from poop.types import mirrors
from poop.types._alias import unalias
from poop.types._argument import a_text
from poop.types._bridge import to_poop
from poop.types._descriptor import message
from poop.types._message import article
from poop.types._scope import program_namespace, resolved
from poop.types._selectors import is_message
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.block import Block
from poop.types.boolean import Boolean
from poop.types.dict import Dict
from poop.types.meta import PoopMeta, class_side_named
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.unittest_mock import (
    ANY,
    DEFAULT,
    SENTINEL,
    AsyncMock,
    InvalidSpecError,
    MagicMock,
    Mock,
    NonCallableMagicMock,
    NonCallableMock,
    PropertyMock,
    ThreadingMock,
    answer,
    call,
    configured,
    create_autospec,
    mock_open,
    native_of,
    seal,
    shown,
    spec_of,
)
lazy from poop.types.none import NoneClass

if TYPE_CHECKING:
    from collections.abc import Callable


# `object` is a message of `patch`'s, below.
type _Value = object

# --- the target ---------------------------------------------------------------


class _Held:
    """What a target holds itself, read one name at a time."""

    def __init__(self, target: _Target) -> None:
        self.target = target

    def __getitem__(self, name: str) -> object:
        real = self.target._real
        if _of_the_metaclass(real, name):
            return self.target._as_spec(name, getattr(real, name))
        return self.target._as_spec(name, self.target._held()[name])


class _Target:
    """An object of the program's, as Python's patcher reads and writes it."""

    _real: Any
    _read: dict[str, tuple[object, object]]

    def __init__(self, real: object, read: dict[str, tuple[object, object]]) -> None:
        object.__setattr__(self, "_real", real)
        # What each name was read as, and what it held. Python asks for the
        # target twice, to read it and to write it.
        object.__setattr__(self, "_read", read)

    def _held(self) -> Any:  # noqa: ANN401 — a mapping of any kind
        return getattr(self._real, "__dict__", {})

    @property
    def __dict__(self) -> _Held:
        return _Held(self)

    def _as_spec(self, name: str, held: object) -> object:
        spec = spec_of(held) if held is not none else held
        self._read[name] = spec, held
        return spec

    def __getattr__(self, name: str) -> object:
        real = self._real
        held = inspect.getattr_static(real, name, py.DEFAULT)
        if held is py.DEFAULT or not isinstance(real, type):
            # A property, or a message `does_not_understand` answers.
            held = getattr(real, name)
        return self._as_spec(name, held)

    def __setattr__(self, name: str, value: object) -> None:
        spec, held = self._read.get(name, (py.DEFAULT, None))
        if value is not spec:
            self._put(name, shown(value))
        elif isinstance(self._real, type) and not _of_the_metaclass(self._real, name):
            # What the class held, which it may no longer let a program write.
            type.__setattr__(self._real, name, held)
        else:
            self._put(name, held)

    def _put(self, name: str, value: object) -> None:
        real = self._real
        if _of_the_metaclass(real, name):
            getattr(type(real), "_patched", setattr)(real, name, value)
        elif not _is_module(real):
            setattr(real, name, value)
        elif class_side_named(type(real), name) is None:
            type.__setattr__(real, name, value)
        else:
            raise mirrors.AttributeError(
                f"{real.__name__} computes #{name} — it cannot be patched"
            )

    def __delattr__(self, name: str) -> None:
        real = self._real
        (type.__delattr__ if _is_module(real) else delattr)(real, name)

    def __str__(self) -> str:
        real = self._real
        return real.__name__ if isinstance(real, type) else str(real)

    __repr__ = __str__


def _of_the_metaclass(real: object, name: str) -> bool:
    """Whether `real` is a class that reads `name` elsewhere, as `Sys.argv` is.

    Its metaclass writes it there too, or refuses to.
    """
    return isinstance(real, type) and isinstance(
        inspect.getattr_static(type(real), name, None), property
    )


def _is_module(real: Any) -> bool:  # noqa: ANN401 — a target of any kind
    """Whether `real` is a class of POOP's that Python lets a program write on.

    Python refuses to change `int` and the other builtins.
    """
    return (
        isinstance(real, PoopMeta)
        and real.__module__ == "builtins"
        and not hasattr(builtins, real.__name__)
    )


class _Program(_Target):
    """The program's own names, which Python calls the module `__main__`."""

    def _held(self) -> dict[str, Any]:
        names = cast("dict[str, Any]", self._real)
        for name, held in list(names.items()):
            if isinstance(held, LazyImportType):
                names[name] = held.resolve()
        return names

    def _put(self, name: str, value: object) -> None:
        cast("dict[str, Any]", self._real)[name] = value

    def __getattr__(self, name: str) -> object:
        if name not in (held := self._held()):
            raise AttributeError(name)
        return self._as_spec(name, held[name])

    def __delattr__(self, name: str) -> None:
        del cast("dict[str, Any]", self._real)[name]

    def __str__(self) -> str:
        return "the program"

    __repr__ = __str__


def _getter(target: object) -> Callable[[], object]:
    """What answers `target` when the patch starts, a name looked up by then."""
    read: dict[str, tuple[object, object]] = {}
    if not isinstance(target, Str):
        real = unalias(target)
        return lambda: _Target(real, read)
    text = str(target)
    if text == "__main__":
        return lambda: _Program(program_namespace() or {}, read)
    return lambda: _Target(unalias(resolved(text)), read)


# --- the patchers -------------------------------------------------------------


def _is_test(name: str, entry: object) -> bool:
    return name.startswith(cast("Any", py.patch).TEST_PREFIX) and callable(entry)


def _decorating(patcher: Any, target: object) -> object:  # noqa: ANN401 — either patcher
    """`target`, a method or a class of tests, run with the patch in place."""
    if isinstance(target, type):
        # Not `dir`, which leaves out what only an instance answers.
        for name in {name for kind in target.__mro__ for name in vars(kind)}:
            entry = inspect.getattr_static(target, name, None)
            entry = entry._entry if isinstance(entry, message) else entry
            if is_message(name) and _is_test(name, entry):
                setattr(target, name, Block(patcher.copy()(_function(entry))))
        return target
    return Block(patcher(_function(target)))


def _function(target: object) -> Any:  # noqa: ANN401 — a function
    """The function behind a block, so patches over it are entered together."""
    while isinstance(target, Block):
        target = target._fn
    if callable(target):
        return target
    raise mirrors.TypeError(
        f"a patch is sent a method or a class, got {article(type(target).__name__)}"
    )


class _Patch(py._patch):
    """Python's patcher, answering the program's mock and not Python's."""

    def copy(self) -> _Patch:
        twin = _Patch(
            self.getter,
            self.attribute,
            self.new,
            self.spec,
            self.create,
            self.spec_set,
            self.autospec,
            self.new_callable,
            self.kwargs,
        )
        twin.attribute_name = self.attribute_name
        twin.additional_patchers = [each.copy() for each in self.additional_patchers]
        return twin

    def __enter__(self) -> object:
        entered = super().__enter__()
        if self.attribute_name is None:
            return shown(entered)
        return {name: shown(value) for name, value in entered.items()}


class _DictPatch(py._patch_dict):
    """`patch.dict`, over a `dict` of the program's."""

    def copy(self) -> _DictPatch:
        return _DictPatch(self.in_dict, self.values, self.clear)

    def _patch_dict(self) -> None:
        if isinstance(self.in_dict, Str):
            self.in_dict = resolved(str(self.in_dict))
        held = _a_dict(self.in_dict, "in_dict")
        self._original = held.copy()
        if self.clear:
            _clear(held)
        held.update(self.values)

    def _unpatch_dict(self) -> None:
        _clear(self.in_dict)
        self.in_dict.update(self._original)


def _clear(held: Any) -> None:  # noqa: ANN401 — a mapping of any class
    # `Os.environ` answers no `clear`.
    for key in list(held.keys()):
        held.pop(key)


def _a_dict(value: object, role: str) -> Any:  # noqa: ANN401 — a mapping of any class
    if all(callable(getattr(value, name, None)) for name in ("copy", "update")):
        return value
    raise mirrors.TypeError(
        f"#dict's {role} must be a dict, got {article(type(value).__name__)}"
    )


class Patcher(Object, name="patcher"):
    """A patch, in place inside `With`, between `start` and `stop`, or in a test.

    Sent a method, it answers the method run with the patch in place. Sent a
    class of tests, it does so for each.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:  # noqa: ANN401 — either patcher
        self._native = native

    def __call__(self, target: object) -> object:
        return _decorating(self._native, target)

    def start(self) -> object:
        """Put the mock in place, and answer it."""
        return _entered(answer(self._native.start))

    def stop(self) -> NoneClass:
        """Put back what was there."""
        self._native.stop()
        return none

    def __enter__(self) -> object:
        return _entered(answer(self._native.__enter__))

    def __exit__(self, *_exc: object) -> None:
        self._native.__exit__(None, None, None)


def _entered(value: object) -> object:
    if type(value) is dict:
        made = cast("dict[str, Any]", value)
        return Dict._wrapping({Str(name): made[name] for name in made})
    return value


def _attribute(value: object, selector: str) -> str:
    name = a_text(value, selector, "attribute", "")
    if not name or not is_message(name):
        raise mirrors.AttributeError(
            f"#{selector}'s attribute must be a message, got {name!r}"
        )
    return name


def _asked(value: object) -> object:
    """`spec`, `spec_set` or `autospec`: a `bool`, or what to make the mock after."""
    if _is_absent(value):
        return None
    flag = value if isinstance(value, bool) else None
    if isinstance(value, Boolean):
        flag = bool(value)
    return spec_of(value) if flag is None else flag


def _maker(value: object, attribute: str) -> Callable[..., object] | None:
    """What builds the new object, sent the same named arguments as Python's."""
    if _is_absent(value):
        return None
    if not callable(value):
        raise mirrors.TypeError(
            "#patch's new_callable must be a class or a block, "
            f"got {article(type(value).__name__)}"
        )
    named = isinstance(value, type) and issubclass(value, NonCallableMock)

    def make(**kwargs: Any) -> object:  # noqa: ANN401 — a mock's own arguments
        if named:
            kwargs.setdefault("name", attribute)
        return native_of(value(**kwargs))

    return make


@final
class PatchMaker(Object, name="patch"):
    """`Unittest.mock.patch`, sent a name to patch, or one of its messages."""

    __slots__ = ()

    TEST_PREFIX = property(
        lambda _self: to_poop(cast("Any", py.patch).TEST_PREFIX),
        lambda _self, value: setattr(
            py.patch, "TEST_PREFIX", a_text(value, "patch", "TEST_PREFIX", "test")
        ),
    )

    def __call__(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        target: Str,
        new: _Value = DEFAULT,
        spec: _Value = None,
        create: Boolean | None = None,
        spec_set: _Value = None,
        autospec: _Value = None,
        new_callable: _Value = None,
        *,
        unsafe: Boolean | None = None,
        **kwargs: _Value,
    ) -> Patcher:
        """Patch what a text names: `Unittest.mock.patch("__main__.fetch")`."""
        text = str(target) if isinstance(target, Str) else ""
        holder, dot, attribute = text.rpartition(".")
        if not dot:
            raise mirrors.TypeError(
                "#patch expects the name of what it replaces, as in "
                'Unittest.mock.patch("__main__.fetch")'
            )
        return self.object(
            Str(holder),
            Str(attribute),
            new,
            spec,
            create,
            spec_set,
            autospec,
            new_callable,
            unsafe=unsafe,
            _named=True,
            **kwargs,
        )

    def object(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        target: _Value,
        attribute: Str,
        new: _Value = DEFAULT,
        spec: _Value = None,
        create: Boolean | None = None,
        spec_set: _Value = None,
        autospec: _Value = None,
        new_callable: _Value = None,
        *,
        unsafe: Boolean | None = None,
        _named: bool = False,
        **kwargs: _Value,
    ) -> Patcher:
        """Patch one message or attribute of an object, a class or a module."""
        if isinstance(target, Str) and not _named:
            raise mirrors.TypeError(
                f"{str(target)!r} must be the actual object to be patched, not a str"
            )
        name = _attribute(attribute, "patch")
        return Patcher(
            answer(
                _Patch,
                _getter(target),
                name,
                native_of(new),
                _asked(spec),
                _unwrap_bool(create, False),
                _asked(spec_set),
                _asked(autospec),
                _maker(new_callable, name),
                configured(kwargs),
                unsafe=_unwrap_bool(unsafe, False),
            )
        )

    def multiple(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        target: _Value,
        spec: _Value = None,
        create: Boolean | None = None,
        spec_set: _Value = None,
        autospec: _Value = None,
        new_callable: _Value = None,
        **kwargs: _Value,
    ) -> Patcher:
        """Patch several attributes of one object, and answer the mocks made."""
        if not kwargs:
            raise mirrors.ValueError(
                "Must supply at least one keyword argument with patch.multiple"
            )
        patchers = [
            cast(
                "Any",
                self.object(
                    target,
                    Str(name),
                    new,
                    spec,
                    create,
                    spec_set,
                    autospec,
                    new_callable,
                    _named=True,
                ),
            )._native
            for name, new in kwargs.items()
        ]
        for name, patcher in zip(kwargs, patchers, strict=True):
            patcher.attribute_name = name
        first, *others = patchers
        first.additional_patchers.extend(others)
        return Patcher(first)

    def dict(
        self,
        in_dict: _Value,
        values: _Value = (),
        clear: Boolean | None = None,
        **kwargs: _Value,
    ) -> Patcher:
        """Patch what a `dict` holds, and put all of it back."""
        held = Dict()
        if values != ():
            held.update(cast("Object", values))
        held.update(
            Dict._wrapping({Str(name): cast("Object", kwargs[name]) for name in kwargs})
        )
        if not isinstance(in_dict, Str):
            _a_dict(in_dict, "in_dict")
        patcher = _DictPatch(in_dict, (), _unwrap_bool(clear, False))
        patcher.values = held
        return Patcher(patcher)

    def stopall(self) -> NoneClass:
        """Stop every patch that `start` put in place."""
        cast("Any", py.patch).stopall()
        return none


patch = PatchMaker()


@final
class MockModule(Object, name="Unittest.mock"):
    """Python's `unittest.mock`, as a class: `Unittest.mock.Mock()`."""

    __slots__ = ()

    Mock = Mock
    MagicMock = MagicMock
    NonCallableMock = NonCallableMock
    NonCallableMagicMock = NonCallableMagicMock
    AsyncMock = AsyncMock
    ThreadingMock = ThreadingMock
    PropertyMock = PropertyMock
    InvalidSpecError = InvalidSpecError

    patch = patch
    sentinel = SENTINEL
    DEFAULT = DEFAULT
    ANY = ANY
    call = call

    create_autospec = staticmethod(create_autospec)
    mock_open = staticmethod(mock_open)
    seal = staticmethod(seal)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Unittest.mock has no instances — build one of its mocks, "
            "as in Unittest.mock.Mock(return_value=3)"
        )
