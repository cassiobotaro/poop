"""`Multiprocessing.Value`, `Array`, `RawValue` and `RawArray`: C values in shared memory.

Python builds each in memory a fork shares with its children, so a child's
write is read by its parent. POOP builds the same native objects and reads
and writes their items as POOP values
(`doc/adr/0251-shared-ctypes-hold-c-values-the-processes-share.md`). A
typecode is a `str`, since POOP has no `ctypes` types to name one with.
"""

from typing import TYPE_CHECKING, Any, Never, cast

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types.boolean import Boolean, to_boolean
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.slice import _resolve_py_slice
from poop.types.string import Str
from poop.types.threading_ import a_flag, a_timeout

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types.none import NoneClass

_CODES = "c, b, B, u, h, H, i, I, l, L, q, Q, f or d"

_HOLDS = {
    "c_char": "a bytes of length 1",
    "c_wchar": "a str of length 1",
    "c_float": "a float",
    "c_double": "a float",
}


def _holds(native_type: type) -> str:
    element = getattr(native_type, "_type_", None)
    if isinstance(element, type):  # an array: its text is set whole
        return {"c_char": "a bytes", "c_wchar": "a str"}.get(element.__name__, "")
    return _HOLDS.get(native_type.__name__, "an int")


def _a_typecode(value: object, selector: str) -> str:
    if isinstance(value, Str):
        return value._value
    raise mirrors.TypeError(
        f"#{selector}'s typecode must be a str, got {article(type(value).__name__)}"
    )


def _built[R](fn: Any, selector: str) -> R:  # noqa: ANN401 — a native constructor
    try:
        return fn()
    except TypeError as exc:
        reraise_programs_own(exc)
        if str(exc).startswith("bad typecode"):
            raise mirrors.TypeError(f"bad typecode (must be one of {_CODES})") from None
        raise mirrors.TypeError(f"#{selector}: {exc}") from None


def _stored(native: Any, write: Any, value: object) -> None:  # noqa: ANN401 — a ctypes value and its setter
    try:
        write(to_python(value))
    except (TypeError, ValueError) as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(
            f"a {native.__name__} holds {_holds(native)}, got {article(type(value).__name__)}"
        ) from None


def _element_type(array: Any) -> type:  # noqa: ANN401 — a ctypes array
    return array._type_


def _initializer(size_or_initializer: object, selector: str) -> object:
    if isinstance(size_or_initializer, Int):
        return an_int(size_or_initializer, selector, "size_or_initializer")
    native = to_python(size_or_initializer)
    if isinstance(native, (bytes, str)):
        return native
    try:
        return [to_python(item) for item in size_or_initializer]  # ty: ignore[not-iterable]
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(
            f"#{selector}'s size_or_initializer must be an int or a sequence, "
            f"got {article(type(size_or_initializer).__name__)}"
        ) from None


def _lock_of(lock: object, selector: str) -> object:
    from poop.types.multiprocessing_ import RLock, _Shared  # noqa: PLC0415 — circular

    if isinstance(lock, bool):
        return lock
    if isinstance(lock, Boolean):
        return bool(to_python(lock))
    if isinstance(lock, (_Shared, RLock)):
        return lock._raw
    raise mirrors.TypeError(
        f"#{selector}'s lock must be a bool or a lock, got {article(type(lock).__name__)}"
    )


# --- the raw values ----------------------------------------------------------


class RawValue(Object, name="c_value"):
    """One C value in shared memory, named for its type, as `c_int(5)`."""

    __slots__ = ("_native",)

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — Multiprocessing.RawValue builds one"
        )

    @classmethod
    def _of(cls, native: Any) -> RawValue:  # noqa: ANN401 — a ctypes value
        made: Any = object.__new__(_named(cls, type(native).__name__))
        object.__setattr__(made, "_native", native)
        return made

    @property
    def value(self) -> object:
        return to_poop(self._native.value)

    @value.setter
    def value(self, value: object) -> None:
        _stored(type(self._native), lambda v: setattr(self._native, "value", v), value)

    def __str__(self) -> str:
        return repr(self._native)


class RawArray(Object, name="c_array"):
    """C values in shared memory, read with `at` and written with `at_put`."""

    __slots__ = ("_native",)

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — Multiprocessing.RawArray builds one"
        )

    @classmethod
    def _of(cls, native: Any) -> RawArray:  # noqa: ANN401 — a ctypes array
        made: Any = object.__new__(_named(cls, type(native).__name__))
        object.__setattr__(made, "_native", native)
        return made

    def _index(self, i: object, selector: str) -> int:
        index = an_int(i, selector, "index")
        size = len(self._native)
        if not -size <= index < size:
            raise mirrors.IndexError(
                f"{type(self).__name__} has no element at {index} — it has {size} elements"
            )
        return index % size

    def at(self, i: object) -> object:
        return to_poop(self._native[self._index(i, "at")])

    def slice(
        self,
        start_or_slice: object,
        stop: object = None,
        step: object = None,
    ) -> object:
        """A copy of some values: a `list`, or a text of a `c` or `u` array's."""
        wanted = _resolve_py_slice(
            cast("Any", start_or_slice), cast("Any", stop), cast("Any", step)
        )
        return to_poop(self._native[wanted])

    def at_put(self, i: object, value: object) -> NoneClass:
        index = self._index(i, "at_put")
        _stored(
            _element_type(self._native),
            lambda v: self._native.__setitem__(index, v),
            value,
        )
        return none

    def len(self) -> Int:
        return Int(len(self._native))

    def __len__(self) -> int:
        return len(self._native)

    def __iter__(self) -> Iterator[object]:
        return iter([to_poop(item) for item in self._native])

    def __str__(self) -> str:
        return f"<multiprocessing.sharedctypes.{type(self).__name__} object>"


class RawText(RawArray, name="c_text_array"):
    """A `u` array: its text, up to its first zero, is its `value`, as Python's."""

    __slots__ = ()

    @property
    def value(self) -> object:
        return to_poop(self._native.value)

    @value.setter
    def value(self, value: object) -> None:
        _stored(type(self._native), lambda v: setattr(self._native, "value", v), value)


class RawBytes(RawText, name="c_bytes_array"):
    """A `c` array: `value` up to its first zero, and `raw`, all of it, as Python's."""

    __slots__ = ()

    @property
    def raw(self) -> object:
        return to_poop(self._native.raw)


def _raw_array(native: Any) -> RawArray:  # noqa: ANN401 — a ctypes array
    element = _element_type(native).__name__
    base = {"c_char": RawBytes, "c_wchar": RawText}.get(element, RawArray)
    return base._of(native)


_NAMED: dict[tuple[type, str], type] = {}


def _named(base: type, name: str) -> type:
    """`base`'s class for one ctypes type, named as Python names it: `c_int`."""
    key = (base, name)
    if key not in _NAMED:
        _NAMED[key] = type(base)(name, (base,), {"__slots__": ()}, name=name)
    return _NAMED[key]


# --- the synchronized wrappers -----------------------------------------------


class _Guarded(Object, name="SynchronizedBase"):
    """A shared value or array with the lock that guards it, as Python's wrappers."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — Multiprocessing.Value builds one"
        )

    @classmethod
    def _of(cls, native: Any) -> _Guarded:  # noqa: ANN401 — Python's wrapper
        made = object.__new__(cls)
        object.__setattr__(made, "_native", native)
        return made

    def get_obj(self) -> object:
        return RawValue._of(self._native.get_obj())

    def get_lock(self) -> object:
        from poop.types.multiprocessing_ import RLock, _Shared  # noqa: PLC0415 — circular

        native = self._native.get_lock()
        lock = object.__new__(RLock if type(native).__name__ == "RLock" else _Shared)
        object.__setattr__(lock, "_raw", native)
        return lock

    def acquire(self, block: object = True, timeout: object = None) -> Boolean:
        flag = a_flag(block, "acquire", "block")
        seconds = a_timeout(timeout, "acquire", None)
        return to_boolean(self._native.acquire(flag, seconds))

    def release(self) -> NoneClass:
        from poop.types.multiprocessing_ import _answer  # noqa: PLC0415 — circular

        _answer(self._native.release)
        return none

    def __enter__(self) -> Boolean:
        return self.acquire()

    def __exit__(self, kind: object, error: object, traceback: object) -> None:
        self.release()

    def __str__(self) -> str:
        return f"<{type(self).__name__} wrapper for {self.get_obj()}>"


class Synchronized(_Guarded, name="Synchronized"):
    """A shared value with the lock that guards it: `value`, as Python's."""

    __slots__ = ()

    @property
    def value(self) -> object:
        return to_poop(self._native.value)

    @value.setter
    def value(self, value: object) -> None:
        _stored(
            type(self._native.get_obj()),
            lambda v: setattr(self._native, "value", v),
            value,
        )


class SynchronizedArray(_Guarded, name="SynchronizedArray"):
    """A shared array with the lock that guards it."""

    __slots__ = ()

    def _raw(self) -> RawArray:
        return _raw_array(self._native.get_obj())

    def get_obj(self) -> object:
        return self._raw()

    def at(self, i: object) -> object:
        with self._native:
            return self._raw().at(i)

    def slice(
        self, start_or_slice: object, stop: object = None, step: object = None
    ) -> object:
        with self._native:
            return self._raw().slice(start_or_slice, stop, step)

    def at_put(self, i: object, value: object) -> NoneClass:
        with self._native:
            return self._raw().at_put(i, value)

    def len(self) -> Int:
        return Int(len(self._native))

    def __len__(self) -> int:
        return len(self._native)

    def __iter__(self) -> Iterator[object]:
        with self._native:
            return iter(self._raw())


class SynchronizedString(SynchronizedArray, name="SynchronizedString"):
    """A shared `c` array with the lock that guards it: `value` and `raw` too."""

    __slots__ = ()

    @property
    def value(self) -> object:
        return cast("RawBytes", self._raw()).value

    @value.setter
    def value(self, value: object) -> None:
        with self._native:
            cast("RawBytes", self._raw()).value = value

    @property
    def raw(self) -> object:
        return cast("RawBytes", self._raw()).raw


def _context(ctx: object) -> Any:  # noqa: ANN401 — a native context
    from poop.types.multiprocessing_ import _context_of  # noqa: PLC0415 — circular

    return _context_of(ctx)


def value(
    typecode: object, args: tuple[object, ...], lock: object, ctx: object = None
) -> Object:
    """`multiprocessing.Value(typecode, *args, lock=True)`."""
    code = _a_typecode(typecode, "Value")
    natives = [to_python(a) for a in args]
    guard = _lock_of(lock, "Value")
    made: Any = _built(lambda: _context(ctx).Value(code, *natives, lock=guard), "Value")
    if guard is False:
        return RawValue._of(made)
    return Synchronized._of(made)


def array(
    typecode: object, size_or_initializer: object, lock: object, ctx: object = None
) -> Object:
    """`multiprocessing.Array(typecode, size_or_initializer, *, lock=True)`."""
    code = _a_typecode(typecode, "Array")
    initial = _initializer(size_or_initializer, "Array")
    guard = _lock_of(lock, "Array")
    made: Any = _built(lambda: _context(ctx).Array(code, initial, lock=guard), "Array")
    if guard is False:
        return _raw_array(made)
    if type(made).__name__ == "SynchronizedString":
        return SynchronizedString._of(made)
    return SynchronizedArray._of(made)


def raw_value(typecode: object, args: tuple[object, ...], ctx: object = None) -> Object:
    """`multiprocessing.RawValue(typecode, *args)`."""
    code = _a_typecode(typecode, "RawValue")
    natives = [to_python(a) for a in args]
    return RawValue._of(
        _built(lambda: _context(ctx).RawValue(code, *natives), "RawValue")
    )


def raw_array(
    typecode: object, size_or_initializer: object, ctx: object = None
) -> Object:
    """`multiprocessing.RawArray(typecode, size_or_initializer)`."""
    code = _a_typecode(typecode, "RawArray")
    initial = _initializer(size_or_initializer, "RawArray")
    return _raw_array(_built(lambda: _context(ctx).RawArray(code, initial), "RawArray"))
