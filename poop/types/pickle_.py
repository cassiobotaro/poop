"""`Pickle`, the injected class that mirrors Python's `pickle` module.

Built as `Json` is
(`doc/adr/0239-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md`),
and held to what a POOP program can make: `dumps` writes the POOP values and
the program's own classes and their instances, as the Python twin of the value
would be written, and `loads` rebuilds only those. Any other Python class in
the data is refused, so loading never runs code the program did not write. A
program class is written by its name and found again in the running program.
`PickleBuffer` and the hooks a subclass of `Pickler` or `Unpickler` overrides
are left out.
"""

import _compat_pickle
import copyreg
import datetime
import decimal
import fractions
import io
import pickle
import sys
import zoneinfo
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import an_int, bytes_like
from poop.types._bridge import to_poop, to_python
from poop.types._codec import encoding_name, handler_name
from poop.types._message import article
from poop.types.boolean import Boolean
from poop.types.bytes import Bytes
from poop.types.dict import Dict
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.frozen_dict import FrozenDict
from poop.types.frozen_set import FrozenSet
from poop.types.int import Int
from poop.types.list import List
from poop.types.meta import PoopMeta
from poop.types.none import none
from poop.types.object import Object
from poop.types.set import Set
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.byte_array import ByteArray
    from poop.types.memory_view import MemoryView
    from poop.types.none import NoneClass

    type Data = Bytes | ByteArray | MemoryView | bytes
    type Flag = Boolean | bool
    # Each value walked, kept alive beside its twin, by the value's `id`.
    type Memo = dict[int, tuple[object, object]]


PickleError = module_mirror(pickle.PickleError, "Exception")
PicklingError = module_mirror(pickle.PicklingError, PickleError)
UnpicklingError = module_mirror(pickle.UnpicklingError, PickleError)

# A program's frame runs under builtins named `__poop__`, and the classes it
# builds are renamed `__main__` once built (ADR 83).
_PROGRAM = "__poop__"
_MAIN = "__main__"

# A program class is written as this and its name: text, which protocol 0
# requires of a reference.
_CLASS = "class:"

# What protocol 2 writes as `NEWOBJ`, and older ones by its name.
_NEWOBJ = vars(copyreg)["__newobj__"]

_ONLY = "only POOP's values and the program's own classes are"

# The classes the data may name, by module: the natives POOP's values are
# written as, and the two functions older protocols write `bytes` and an
# instance with. Every other name is refused before it is imported.
_LOADABLE: dict[str, frozenset[str]] = {
    "builtins": frozenset(
        {"bytearray", "bytes", "complex", "frozendict", "frozenset", "getattr", "set"}
    ),
    "_codecs": frozenset({"encode"}),
    "copyreg": frozenset({"__newobj__"}),
    "datetime": frozenset({"date", "datetime", "time", "timedelta", "timezone"}),
    "decimal": frozenset({"Decimal"}),
    "fractions": frozenset({"Fraction"}),
    "zoneinfo": frozenset({"ZoneInfo"}),
}

_NATIVES: dict[str, object] = {
    "builtins": __builtins__,
    "_codecs": sys.modules["_codecs"],
    "copyreg": copyreg,
    "datetime": datetime,
    "decimal": decimal,
    "fractions": fractions,
    "zoneinfo": zoneinfo,
}


def _zone_getattr(owner: object, name: object) -> object:
    """`getattr` as a `ZoneInfo` is written with, and for nothing else."""
    if owner is zoneinfo.ZoneInfo and name == "_unpickle":
        return zoneinfo.ZoneInfo._unpickle  # ty: ignore[missing-attribute]
    raise UnpicklingError(f"refused to load builtins.getattr — {_ONLY} loaded")


def _program_class(cls: type) -> bool:
    return isinstance(cls, PoopMeta) and cls.__module__ == _MAIN


def _plain(cls: type) -> bool:
    """Whether `cls`'s instances are the program's alone: no wrapper beneath.

    A program class over `List` or an exception carries a native payload the
    instance's attributes do not hold, so it is written by nothing here.
    """
    return all(base in (object, Object) or _program_class(base) for base in cls.__mro__)


class _Saved:
    """A program instance on its way out: its class and its attributes.

    Written as Python writes an instance, `copyreg.__newobj__` and a state
    `dict`, so a Python program that defines the same class reads it back.
    """

    __slots__ = ("cls", "state")

    def __init__(self, cls: type) -> None:
        self.cls = cls
        self.state: dict[str, object] = {}

    # `pickle` writes `__newobj__` only for the object's own class, and reads
    # that class from `__class__`, as `unittest.mock` answers it.
    @property
    def __class__(self) -> type:
        return self.cls

    def __reduce_ex__(self, _protocol: object) -> tuple[object, ...]:
        return (_NEWOBJ, (self.cls,), self.state)


def _refused(value: object) -> Never:
    what = (
        f"the class {value.__name__}"
        if isinstance(value, type)
        else article(type(value).__name__)
    )
    raise PicklingError(f"cannot pickle {what} — {_ONLY} pickled")


def _native(value: object, memo: Memo) -> object:
    """`value` as the native `pickle` writes, walked with a memo for cycles.

    The memo keeps each value alive beside its native, so an `id` is never
    reused for another value while the memo stands.
    """
    if id(value) in memo:
        return memo[id(value)][1]
    kind = type(value)
    if kind is List or kind is Dict or _program_class(kind):
        return _native_container(value, memo)
    if isinstance(value, type) and _program_class(value):
        native: object = value
    elif kind is Tuple:
        native = tuple(_native(item, memo) for item in value._items)  # ty: ignore[missing-attribute]
    else:
        native = to_python(value)
        # A `Counter`, a named tuple or any wrapper `to_python` leaves alone
        # would come back as something else, or not at all.
        if isinstance(native, Object) or isinstance(value, (List, Dict, Tuple, type)):
            _refused(value)
    memo[id(value)] = (value, native)
    return native


def _native_container(value: object, memo: Memo) -> object:
    """A list, a dict or a program instance, entered in the memo before its parts."""
    if type(value) not in (List, Dict) and not _plain(type(value)):
        _refused(value)
    if isinstance(value, List):
        items: list[object] = []
        memo[id(value)] = (value, items)
        items.extend(_native(item, memo) for item in value._items)
        return items
    if isinstance(value, Dict):
        mapping: dict[object, object] = {}
        memo[id(value)] = (value, mapping)
        for key, item in value._data.items():
            mapping[_native(key, memo)] = _native(item, memo)
        return mapping
    saved = _Saved(type(value))
    memo[id(value)] = (value, saved)
    for name, item in vars(value).items():
        saved.state[name] = _native(item, memo)
    return saved


def _poop(native: object, memo: Memo) -> object:
    """The POOP value for what `pickle` read, walked with a memo for cycles."""
    if id(native) in memo:
        return memo[id(native)][1]
    if type(native) in (list, dict) or _program_class(type(native)):
        return _poop_container(native, memo)
    if isinstance(native, type):
        return native
    if isinstance(native, tuple):
        value: object = Tuple(*(_poop(item, memo) for item in native))  # ty: ignore[invalid-argument-type]
    elif isinstance(native, set):
        value = Set(*(_poop(item, memo) for item in native))  # ty: ignore[invalid-argument-type]
    elif isinstance(native, frozenset):
        value = FrozenSet(*(_poop(item, memo) for item in native))  # ty: ignore[invalid-argument-type]
    elif isinstance(native, frozendict):
        value = FrozenDict._wrapping(
            {_poop(k, memo): _poop(v, memo) for k, v in native.items()}  # ty: ignore[invalid-argument-type]
        )
    else:
        value = to_poop(native)
    memo[id(native)] = (native, value)
    return value


def _poop_container(native: object, memo: Memo) -> object:
    """A list, a dict or a program instance, entered in the memo before its parts."""
    if isinstance(native, list):
        xs = List()
        memo[id(native)] = (native, xs)
        xs._items.extend(_poop(item, memo) for item in native)  # ty: ignore[invalid-argument-type]
        return xs
    if isinstance(native, dict):
        mapping = Dict()
        memo[id(native)] = (native, mapping)
        for key, item in native.items():
            mapping._data[_poop(key, memo)] = _poop(item, memo)  # ty: ignore[invalid-assignment]
        return mapping
    memo[id(native)] = (native, native)
    state = vars(native)
    for name, item in list(state.items()):
        state[name] = _poop(item, memo)
    return native


def _program_namespace() -> dict[str, Any] | None:
    """The globals of the program whose message is running, found on the stack."""
    frame = sys._getframe(1)
    while frame is not None:
        builtins = frame.f_globals.get("__builtins__")
        if isinstance(builtins, dict) and builtins.get("__name__") == _PROGRAM:
            return frame.f_globals
        frame = frame.f_back
    return None


def _program_class_named(name: object) -> type:
    namespace = _program_namespace()
    found = (
        namespace.get(name) if namespace is not None and isinstance(name, str) else None
    )
    if isinstance(found, type) and _program_class(found):
        return found
    raise UnpicklingError(f"this program defines no class named {name!s}")


class _Pickler(pickle.Pickler):
    """`pickle`'s own writer, naming a program class instead of importing it."""

    def persistent_id(self, obj: object) -> object:
        if isinstance(obj, type) and _program_class(obj):
            namespace = _program_namespace()
            if namespace is not None and namespace.get(obj.__name__) is not obj:
                raise PicklingError(
                    f"cannot pickle the class {obj.__name__} — only a class "
                    "the program defines at its top level is found again by name"
                )
            return f"{_CLASS}{obj.__name__}"
        return None


class _Unpickler(pickle.Unpickler):
    """`pickle`'s own reader, refusing every class but the listed natives."""

    def __init__(
        self,
        file: io.IOBase,
        *,
        fix_imports: bool,
        encoding: str,
        errors: str,
    ) -> None:
        super().__init__(
            file, fix_imports=fix_imports, encoding=encoding, errors=errors
        )
        self._fix_imports = fix_imports

    def find_class(self, module: str, name: str) -> object:
        # Python 2's names, which protocols 0 to 2 write, mapped as `pickle`'s
        # own `find_class` maps them.
        if self._fix_imports:
            module, name = _compat_pickle.NAME_MAPPING.get(
                (module, name),
                (_compat_pickle.IMPORT_MAPPING.get(module, module), name),
            )
        if name in _LOADABLE.get(module, ()):
            if (module, name) == ("builtins", "getattr"):
                return _zone_getattr
            source = _NATIVES[module]
            if isinstance(source, dict):
                return source[name]
            return getattr(source, name)
        raise UnpicklingError(f"refused to load {module}.{name} — {_ONLY} loaded")

    def persistent_load(self, pid: object) -> object:
        if isinstance(pid, str) and pid.startswith(_CLASS):
            return _program_class_named(pid.removeprefix(_CLASS))
        raise UnpicklingError(f"refused to load the reference {pid!r}")


def _protocol(value: object, selector: str) -> int | None:
    return an_int(value, selector, "protocol", None)


def _flag(value: object, selector: str, role: str) -> bool:
    if isinstance(value, (bool, Boolean)):
        return bool(value)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _binary(value: object, selector: str) -> Any:  # noqa: ANN401 — a native file
    if isinstance(value, File) and value._binary:
        return value._file
    raise mirrors.TypeError(
        f"#{selector}'s file must be a file opened as bytes, "
        f"got {article(type(value).__name__)}"
    )


def _guarded[R](fn: Callable[[], R], *, reading: bool = False) -> R:
    """`fn`'s answer, with `pickle`'s failure raised as its mirror.

    A `TypeError` or `AttributeError` is a value `pickle` cannot write when
    writing, and data a listed class refuses when `reading`: `Decimal(1, 2)`
    rebuilt from crafted bytes is a failed load, not a failed dump.
    """
    try:
        return fn()
    except pickle.UnpicklingError as exc:
        raise UnpicklingError(str(exc)) from None
    except pickle.PicklingError as exc:
        raise PicklingError(str(exc)) from None
    except (TypeError, AttributeError) as exc:
        raise (UnpicklingError if reading else PicklingError)(str(exc)) from None
    except EOFError as exc:
        raise mirrors.EOFError(str(exc)) from None
    except ValueError as exc:
        raise mirrors.ValueError(str(exc)) from None
    # A listed class refusing what the data hands it: a zone no database
    # holds, a `Decimal` built from bad text.
    except (ArithmeticError, LookupError) as exc:
        raise UnpicklingError(str(exc)) from None


def dumped(obj: object, protocol: int | None = None) -> bytes:
    """`obj` written as `pickle.dumps` writes its native twin."""
    buffer = io.BytesIO()
    native = _native(obj, {})
    _guarded(lambda: _Pickler(buffer, protocol).dump(native))
    return buffer.getvalue()


def loaded(
    data: bytes,
    *,
    fix_imports: bool = True,
    encoding: str = "ascii",
    errors: str = "strict",
) -> object:
    """The POOP value `data` holds, read with the program's classes alone."""
    reader = _Unpickler(
        io.BytesIO(data), fix_imports=fix_imports, encoding=encoding, errors=errors
    )
    return _poop(_guarded(reader.load, reading=True), {})


@final
class Pickler(Object, name="Pickler"):
    """A writer onto a file opened as bytes: `Pickle.Pickler(f)`.

    Each `dump` writes one value; a value written twice is written once and
    named the second time, as Python's pickler does, until `clear_memo`.
    """

    __slots__ = ("_memo", "_native")

    _native: _Pickler
    _memo: Memo

    def __new__(
        cls,
        file: File,
        protocol: Int | int | NoneClass | None = None,
        fix_imports: Flag = True,
    ) -> Pickler:
        pickler = object.__new__(cls)
        native = _binary(file, "Pickler")
        number = _protocol(protocol, "Pickler")
        flag = _flag(fix_imports, "Pickler", "fix_imports")
        pickler._native = _guarded(lambda: _Pickler(native, number, fix_imports=flag))
        pickler._memo = {}
        return pickler

    def __init__(self, *_args: object, **_kwargs: object) -> None:
        pass

    def dump(self, obj: object) -> NoneClass:
        native = _native(obj, self._memo)
        _guarded(lambda: self._native.dump(native))
        return none

    def clear_memo(self) -> NoneClass:
        self._native.clear_memo()
        self._memo.clear()
        return none

    def __str__(self) -> str:
        return "<Pickler>"


@final
class Unpickler(Object, name="Unpickler"):
    """A reader from a file opened as bytes: `Pickle.Unpickler(f)`.

    Each `load` reads one value, rebuilding only POOP's values and the
    program's own classes.
    """

    __slots__ = ("_memo", "_native")

    _native: _Unpickler
    _memo: Memo

    def __new__(
        cls,
        file: File,
        *,
        fix_imports: Flag = True,
        encoding: object = "ASCII",
        errors: object = "strict",
    ) -> Unpickler:
        unpickler = object.__new__(cls)
        native = _binary(file, "Unpickler")
        unpickler._native = _Unpickler(
            native,
            fix_imports=_flag(fix_imports, "Unpickler", "fix_imports"),
            encoding=encoding_name(encoding, "Unpickler"),
            errors=handler_name(errors, "Unpickler"),
        )
        unpickler._memo = {}
        return unpickler

    def __init__(self, *_args: object, **_kwargs: object) -> None:
        pass

    def load(self) -> object:
        return _poop(_guarded(self._native.load, reading=True), self._memo)

    def __str__(self) -> str:
        return "<Unpickler>"


def _opcodes() -> dict[str, Bytes]:
    return {
        name: Bytes(getattr(pickle, name))
        for name in pickle.__all__
        if isinstance(getattr(pickle, name), bytes)
    }


@final
class Pickle(Object, name="Pickle"):
    """Python's `pickle`, as a class: `Pickle.dumps(xs)`.

    Every name in Python 3.15's `pickle.__all__` but `PickleBuffer`.
    `tests/test_types/test_pickle.py` holds the class to it, so a name a later
    Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    PickleError = PickleError
    PicklingError = PicklingError
    UnpicklingError = UnpicklingError
    Pickler = Pickler
    Unpickler = Unpickler
    HIGHEST_PROTOCOL = Int(pickle.HIGHEST_PROTOCOL)
    DEFAULT_PROTOCOL = Int(pickle.DEFAULT_PROTOCOL)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Pickle has no instances — send its functions to the class, "
            "as in Pickle.dumps(xs)"
        )

    @staticmethod
    def dumps(
        obj: object,
        protocol: Int | int | NoneClass | None = None,
        *,
        fix_imports: Flag = True,
    ) -> Bytes:
        number = _protocol(protocol, "dumps")
        _flag(fix_imports, "dumps", "fix_imports")
        return Bytes(dumped(obj, number))

    @staticmethod
    def loads(
        data: Data,
        /,
        *,
        fix_imports: Flag = True,
        encoding: object = "ASCII",
        errors: object = "strict",
    ) -> object:
        return loaded(
            bytes(bytes_like(data, "loads")),
            fix_imports=_flag(fix_imports, "loads", "fix_imports"),
            encoding=encoding_name(encoding, "loads"),
            errors=handler_name(errors, "loads"),
        )

    @staticmethod
    def dump(
        obj: object,
        file: File,
        protocol: Int | int | NoneClass | None = None,
        *,
        fix_imports: Flag = True,
    ) -> NoneClass:
        return Pickler(file, protocol, fix_imports).dump(obj)

    @staticmethod
    def load(
        file: File,
        *,
        fix_imports: Flag = True,
        encoding: object = "ASCII",
        errors: object = "strict",
    ) -> object:
        return Unpickler(
            file, fix_imports=fix_imports, encoding=encoding, errors=errors
        ).load()


for _name, _code in _opcodes().items():
    type.__setattr__(Pickle, _name, _code)
del _name, _code
