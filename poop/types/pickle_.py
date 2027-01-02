"""`Pickle`, the injected class that mirrors Python's `pickle` module.

Built as `Json` is
(`doc/adr/0168-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md`):
`dumps` writes the POOP values and the program's own classes and their
instances, as the Python twin of the value would be written. `loads` finds
every global the data names as Python's `pickle` finds it, so data that calls
`os.system` runs it, as it does in Python
(`doc/adr/0217-pickle-loads-any-global-python-s-pickle-loads.md`). Data that
names only the natives POOP's values are written as is read here; data that
names any other global is read in a Python process of its own, so what it
calls runs outside the interpreter that runs the program
(`doc/adr/0232-pickle-runs-a-foreign-global-in-a-process-of-its-own.md`).
What was read comes back as POOP values; a value with no POOP twin is refused
at that boundary, as `dumps` refuses one on the way out. A program class is
written by its name and found again in the running program, and its instances
are built there from POOP values. A program's subclass of `Unpickler` that
overrides `find_class` is asked about every global the data names before any
of them is read, and `persistent_id` and `persistent_load` reach a program's
overrides (`doc/adr/0241-pickle-asks-a-program-s-find-class.md`).
`PickleBuffer`, `reducer_override` and `dispatch_table` are left out.
"""

import _compat_pickle
import array
import builtins
import contextlib
import copyreg
import datetime
import decimal
import fractions
import io
import json
import os
import pickle
import random
import subprocess
import sys
import types
import zoneinfo
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import an_int, bytes_like
from poop.types._bridge import to_poop, to_python
from poop.types._codec import encoding_name, handler_name
from poop.types._filelike import filelike
from poop.types._hooked import stands_for
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._scope import program_namespace
from poop.types._unequal import programs_own
from poop.types._unwrap import as_flag
from poop.types.bytes import Bytes
from poop.types.dict import Dict
from poop.types.enum_ import EnumType, value_of
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.frozen_dict import FrozenDict
from poop.types.frozen_set import FrozenSet
from poop.types.int import Int
from poop.types.list import List
from poop.types.meta import PoopMeta
from poop.types.named_tuple import _NamedTuple
from poop.types.none import none
from poop.types.object import Object
from poop.types.random_ import RandomGenerator
from poop.types.sentinel import Sentinel
from poop.types.set import Set
from poop.types.simple_namespace import SimpleNamespace
from poop.types.string import Str
from poop.types.tuple import Tuple
lazy from poop.types.boolean import Boolean

# startup: a program that pickles need not log
lazy from poop.types.logging_base import LogRecord

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.byte_array import ByteArray
    from poop.types.memory_view import MemoryView
    from poop.types.none import NoneClass

    type Data = Bytes | ByteArray | MemoryView | bytes
    type Flag = Boolean | bool


PickleError = module_mirror(pickle.PickleError, "Exception")
PicklingError = module_mirror(pickle.PicklingError, PickleError)
UnpicklingError = module_mirror(pickle.UnpicklingError, PickleError)

# The classes a program builds are renamed `__main__` once built (ADR 83).
_MAIN = "__main__"

# A program class was written as this and its name, a reference, before it
# was written as Python writes it (ADR 244); data written so is still read.
_CLASS = "class:"

# What protocol 2 writes as `NEWOBJ`, and older ones by its name.
_NEWOBJ = vars(copyreg)["__newobj__"]

_ONLY = "only POOP's values and the program's own classes are"

# The module a Python program's own classes are written under, which `loads`
# finds among the running program's names.
_PROGRAM_MODULE = "__main__"


class Memo(dict[int, tuple[object, object]]):
    """Each value walked, kept alive beside its twin, by the value's `id`."""

    def __init__(self, protocol: int | None = None) -> None:
        super().__init__()
        # What a program's `__reduce_ex__` is handed.
        self.protocol = (
            pickle.DEFAULT_PROTOCOL
            if protocol is None
            else pickle.HIGHEST_PROTOCOL
            if protocol < 0
            else protocol
        )


def _program_class(cls: type) -> bool:
    return isinstance(cls, PoopMeta) and cls.__module__ == _MAIN


def _by_name(cls: object) -> bool:
    """Whether `cls` is written by its name and found again among the
    program's: a class the program defines, its enums included, or a class
    `namedtuple` built for it (ADR 242)."""
    return isinstance(cls, type) and (
        _program_class(cls) or issubclass(cls, _NamedTuple)
    )


def _enum_class(cls: type) -> bool:
    return isinstance(cls, EnumType) and _program_class(cls)


def _plain(cls: type) -> bool:
    """Whether `cls`'s instances are the program's alone: no wrapper beneath.

    A program class over `List` or an exception carries a native payload the
    instance's attributes do not hold, so it is written by nothing here. One
    over `SimpleNamespace` has its attributes and nothing else.
    """
    return all(
        base in (object, Object, SimpleNamespace) or _program_class(base)
        for base in cls.__mro__
    )


class _Reduced:
    """A value written as Python writes an enum's member or a named tuple:
    its class, called with what makes it again, and what `__reduce__` adds:
    the items it is given, its entries and its state."""

    __slots__ = ("args", "cls", "items", "pairs", "state")

    def __init__(self, cls: type, args: tuple[object, ...]) -> None:
        self.cls = cls
        self.args = args
        self.state: object = None
        self.items: list[object] = []
        self.pairs: list[tuple[object, object]] = []

    def __reduce_ex__(self, _protocol: object) -> tuple[object, ...]:
        if self.state is None and not self.items and not self.pairs:
            return (self.cls, self.args)
        return (
            self.cls,
            self.args,
            self.state,
            iter(self.items) if self.items else None,
            iter(self.pairs) if self.pairs else None,
        )


class _Saved:
    """A program instance on its way out: its class and its attributes.

    Written as Python writes an instance, `copyreg.__newobj__` and a state
    `dict`, so a Python program that defines the same class reads it back.
    """

    __slots__ = ("cls", "state")

    def __init__(self, cls: type) -> None:
        self.cls = cls
        self.state: object = None

    # `pickle` writes `__newobj__` only for the object's own class, and reads
    # that class from `__class__`, as `unittest.mock` answers it.
    @property
    def __class__(self) -> type:
        return self.cls

    def __reduce_ex__(self, _protocol: object) -> tuple[object, ...]:
        return (_NEWOBJ, (self.cls,), self.state)


def _described(value: object) -> str:
    return (
        f"the class {value.__name__}"
        if isinstance(value, type)
        else article(type(value).__name__)
    )


def _refused(value: object) -> Never:
    raise PicklingError(f"cannot pickle {_described(value)} — {_ONLY} pickled")


def _unloadable(value: object) -> Never:
    """Refuse a value the data rebuilt that no POOP type twins.

    The boundary every value crosses into a program: a native Python object
    is never handed to one, so `loads` refuses it as `dumps` refuses one.
    """
    raise UnpicklingError(f"cannot load {_described(value)} — {_ONLY} loaded")


def _unloadable_named(is_class: bool, name: str) -> Never:
    described = f"the class {name}" if is_class else article(name)
    raise UnpicklingError(f"cannot load {described} — {_ONLY} loaded")


def _native(value: object, memo: Memo) -> object:
    """`value` as the native `pickle` writes, walked with a memo for cycles.

    The memo keeps each value alive beside its native, so an `id` is never
    reused for another value while the memo stands.
    """
    if id(value) in memo:
        return memo[id(value)][1]
    kind = type(value)
    if not _enum_class(kind) and (reduction := _reduction(value, memo)) is not None:
        return _native_reduced(value, reduction, memo)
    if kind in (List, Dict, SimpleNamespace) or (
        _program_class(kind) and not _enum_class(kind)
    ):
        return _native_container(value, memo)
    if _by_name(value):
        native: object = value
    elif (python := vars(kind).get("_pickled_as")) is not None:
        native = _Saved(python)
        native.state = _native_state(cast("Any", value).__getstate__(), memo)
    elif _enum_class(kind):
        held = value_of(cast("Any", value))
        native = _Reduced(kind, (_native(held, memo),))
    elif isinstance(value, _NamedTuple):
        items = Tuple._items.__get__(value)
        native = _Reduced(kind, tuple(_native(item, memo) for item in items))
    elif kind is Tuple:
        native = tuple(_native(item, memo) for item in value._items)  # ty: ignore[missing-attribute]
    else:
        native = _native_whole(value)
    # A list inside a tuple may hold the tuple, whose twin was then made on the
    # way: a second one would be another tuple.
    return memo.setdefault(id(value), (value, native))[1]


def _native_whole(value: object) -> object:
    """The native of a value that holds no other: a scalar, an array, a generator."""
    kind = type(value)
    if isinstance(value, RandomGenerator):
        return value._native
    if kind is _array_class():
        raw: Any = value._value  # ty: ignore[missing-attribute]
        return raw[:]
    native = to_python(value)
    # A `Counter`, a named tuple or any wrapper `to_python` leaves alone
    # would come back as something else, or not at all.
    if isinstance(native, Object) or isinstance(
        value, (List, Dict, Tuple, Sentinel, type)
    ):
        _refused(value)
    # A moment holds the native zone alone, built for the program's object.
    if (zone := stands_for(getattr(native, "tzinfo", None))) is not None:
        _refused(zone)
    # `email` answers a header as a `str` class of its own, no name of POOP's.
    return str(native) if isinstance(native, str) else native


def _reduction(value: object, memo: Memo) -> tuple[Any, ...] | None:
    """What the value's own class says makes it again, if it says.

    A program's `__reduce_ex__` or `__reduce__`, or that of a generator a
    program's class extends, whose state its attributes do not hold.
    """
    kind = type(value)
    reduced: Any = value
    if programs_own(kind, "__reduce_ex__"):
        answered = reduced.__reduce_ex__(memo.protocol)
    elif programs_own(kind, "__reduce__") or (
        isinstance(value, RandomGenerator) and _program_class(kind)
    ):
        answered = reduced.__reduce__()
    else:
        return None
    if (
        isinstance(answered, tuple)
        and 2 <= len(answered) <= 5
        and _by_name(answered[0])
        and isinstance(answered[1], tuple)
    ):
        return answered
    raise PicklingError(
        f"cannot pickle {article(kind.__name__)} — it must reduce to a tuple of "
        "one of the program's classes and the arguments it is called with"
    )


def _native_reduced(value: object, reduction: tuple[Any, ...], memo: Memo) -> _Reduced:
    """The twin of a value its class reduced, entered in the memo before its state."""
    cls, args, *rest = reduction
    state, items, pairs = (*rest, None, None, None)[:3]
    reduced = _Reduced(cls, tuple(_native(arg, memo) for arg in args))
    memo[id(value)] = (value, reduced)
    reduced.items.extend(_native(item, memo) for item in items or ())
    reduced.pairs.extend(
        (_native(key, memo), _native(item, memo)) for key, item in pairs or ()
    )
    reduced.state = _native_state(state, memo)
    return reduced


def _native_state(state: object, memo: Memo) -> object:
    """A state as it is written: native where `copy` reads it, walked within."""
    if type(state) is dict:
        attributes = cast("dict[object, object]", state)
        return {name: _native(item, memo) for name, item in attributes.items()}
    if type(state) in (tuple, list):
        parts = cast("tuple[object, ...]", state)
        return type(state)(_native_state(part, memo) for part in parts)
    return None if state is None else _native(state, memo)


def _native_container(value: object, memo: Memo) -> object:
    """A list, a dict, a namespace or a program instance, entered in the memo
    before its parts."""
    if type(value) is SimpleNamespace:
        namespace = _Reduced(types.SimpleNamespace, ())
        memo[id(value)] = (value, namespace)
        namespace.state = _native_state(vars(value), memo)
        return namespace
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
    written: Any = value
    saved.state = _native_state(
        written.__getstate__()
        if programs_own(type(value), "__getstate__")
        else vars(value),
        memo,
    )
    return saved


def _poop(native: object, memo: Memo) -> object:
    """The POOP value for what `pickle` read, walked with a memo for cycles.

    The reader only ever rebuilds the natives `_LOADABLE` names and the
    stand-ins it makes for the program's classes, so a POOP value or a native
    of the interpreter's never arrives here; one that did would be refused.
    """
    if id(native) in memo:
        return memo[id(native)][1]
    if type(native) is _Kept:
        return native.value
    if type(native) in (list, dict):
        return _poop_container(native, memo)
    if isinstance(native, _Ghost):
        return _rebuilt(native, memo)
    if isinstance(native, type):
        if issubclass(native, _Ghost):
            return native._cls
        _unloadable(native)
    value = _poop_value(native, memo)
    # Already there for a tuple that a list inside it holds: see `_native`.
    return memo.setdefault(id(native), (native, value))[1]


def _array_class() -> type:
    from poop.types.array_ import Array  # noqa: PLC0415 — circular

    return Array


def _poop_value(native: object, memo: Memo) -> object:
    """The POOP value for a native that holds no cycle: a scalar or a set."""
    if isinstance(native, tuple):
        value: object = Tuple(*(_poop(item, memo) for item in native))  # ty: ignore[invalid-argument-type]
    elif isinstance(native, set):
        value = Set(*(_poop(item, memo) for item in native))  # ty: ignore[invalid-argument-type]
    elif isinstance(native, frozenset):
        value = FrozenSet(*(_poop(item, memo) for item in native))  # ty: ignore[invalid-argument-type]
    elif type(native) is array.array:
        value = _array_class()._of(native[:])  # ty: ignore[missing-attribute]
    elif isinstance(native, random.Random):
        generator = random.Random()  # noqa: S311 — the one the data holds
        generator.setstate(native.getstate())
        value = RandomGenerator._of(generator)
    elif isinstance(native, frozendict):
        value = FrozenDict._wrapping(
            {_poop(k, memo): _poop(v, memo) for k, v in native.items()}  # ty: ignore[invalid-argument-type]
        )
    else:
        if isinstance(type(native), PoopMeta) or _tampered(native):
            _unloadable(native)
        value = to_poop(native)
        if not isinstance(type(value), PoopMeta):
            _unloadable(native)
    return value


def _tampered(native: object) -> bool:
    """Whether the data set a `Fraction`'s parts to something but `int`s.

    `pickle`'s `BUILD` sets the attributes of the value it last made, and a
    `Fraction`'s are the two slots its arithmetic reads.
    """
    return isinstance(native, fractions.Fraction) and not (
        type(native.numerator) is int and type(native.denominator) is int
    )


def _poop_container(native: object, memo: Memo) -> object:
    """A list or a dict, entered in the memo before its parts."""
    if isinstance(native, list):
        xs = List()
        memo[id(native)] = (native, xs)
        xs._items.extend(_poop(item, memo) for item in native)  # ty: ignore[invalid-argument-type]
        return xs
    mapping = Dict()
    memo[id(native)] = (native, mapping)
    for key, item in native.items():  # ty: ignore[missing-attribute]
        mapping._data[_poop(key, memo)] = _poop(item, memo)  # ty: ignore[invalid-assignment]
    return mapping


def _rebuilt(ghost: _Ghost, memo: Memo) -> object:
    """The program instance `ghost` recorded, built from POOP values.

    Called if the data called the class, made by `__new__` if it only made
    one, then given its state: through the class's `__setstate__` if it has
    one, and into its attributes if not, as `pickle`'s `BUILD` gives it.
    """
    cls: Any = type(ghost)._cls
    args = [_poop(item, memo) for item in ghost._args]
    kwargs = {key: _poop(item, memo) for key, item in ghost._kwargs.items()}
    # A part of the arguments may hold an instance whose state holds this one.
    if id(ghost) in memo:
        return memo[id(ghost)][1]
    # A named tuple's items are set by `__init__`, where Python's `__new__`
    # sets them, so a named tuple made by `__new__` is called.
    if ghost._called or issubclass(cls, _NamedTuple):
        instance = cls(*args, **kwargs)
    else:
        instance = cls.__new__(cls, *args, **kwargs)
    memo[id(ghost)] = (ghost, instance)
    # `at_put` and `append` are the messages Python's `[]=` and `append` are.
    for item in ghost._items:
        instance.append(_poop(item, memo))
    for key, item in ghost._pairs:
        instance.at_put(_poop(key, memo), _poop(item, memo))
    if ghost._stated:
        _restore(instance, ghost._state, memo)
    return instance


def _restore(instance: object, state: object, memo: Memo) -> None:
    setstate = getattr(instance, "__setstate__", None)
    if setstate is not None:
        setstate(_poop(state, memo))
        return
    slots: object = None
    if isinstance(state, tuple) and len(state) == 2:
        state, slots = state
    attributes, slot_values = (_state_part(part, instance) for part in (state, slots))
    for key, item in attributes.items():
        _named(key, instance)
        vars(instance)[sys.intern(key)] = _poop(item, memo)
    for key, item in slot_values.items():
        _named(key, instance)
        setattr(instance, key, _poop(item, memo))


def _state_part(part: object, instance: object) -> dict[Any, object]:
    """A part of the state `BUILD` sets, a `dict` or nothing, as `pickle` takes it."""
    if part is None:
        return {}
    if type(part) is dict:
        return cast("dict[Any, object]", part)
    raise UnpicklingError(
        f"cannot load the state of {article(type(instance).__name__)} "
        f"— it is {article(type(part).__name__)}, not a dict"
    )


def _named(key: object, instance: object) -> None:
    if type(key) is not str:
        raise UnpicklingError(
            f"cannot load the state of {article(type(instance).__name__)} "
            f"— an attribute is named by {article(type(key).__name__)}"
        )


def _program_class_named(name: object) -> type:
    namespace = program_namespace()
    found = (
        namespace.get(name) if namespace is not None and isinstance(name, str) else None
    )
    if _by_name(found):
        return cast("type", found)
    raise UnpicklingError(f"this program defines no class named {name!s}")


class _Pickler(pickle._Pickler):
    """`pickle`'s own writer, naming a program class as Python names one.

    A class the program defines, its enums and named tuples included, is
    written as the global `__main__.Point`, as Python writes a class of the
    script that runs, without looking it up in the interpreter's own
    `__main__`, which is not the program's (ADR 244).

    With `consult`, the program's subclass of `Pickler` that overrides
    `persistent_id`, each native written for a POOP value is first handed to
    that override as the POOP value it was written for.
    """

    def __init__(
        self,
        file: Any,  # noqa: ANN401 — a native file
        protocol: int | None = None,
        *,
        fix_imports: bool = True,
        consult: Any = None,  # noqa: ANN401 — the program's subclass
    ) -> None:
        super().__init__(file, protocol, fix_imports=fix_imports)
        self._consult = consult
        self._origins: dict[int, object] = {}

    def dump_walked(self, native: object, memo: Memo) -> None:
        """Write `native`, the twin `_native` walked into `memo`."""
        self._origins = {id(twin): value for value, twin in memo.values()}
        try:
            self.dump(native)
        except _Carried as carried:
            raise carried.carried from None
        finally:
            self._origins = {}

    def save(self, obj: object, save_persistent_id: bool = True) -> None:
        # `pickle`'s writer adds a note to whatever fails beneath it, naming
        # the twin it was writing, which no program wrote: what fails is
        # carried past it.
        try:
            super().save(obj, save_persistent_id)  # ty: ignore[missing-attribute]
        except _Carried:
            raise
        except BaseException as exc:  # noqa: BLE001 — carried out unchanged
            raise _Carried(exc) from None

    def persistent_id(self, obj: object) -> object:
        if self._consult is not None and id(obj) in self._origins:
            pid = self._consult.persistent_id(self._origins[id(obj)])
            if pid is not none and pid is not None:
                return _native(pid, Memo())
        return None

    def save_global(self, obj: object, name: str | None = None) -> None:
        if not _by_name(obj):
            super().save_global(obj, name)  # ty: ignore[missing-attribute]
            return
        named = cast("type", obj).__name__
        namespace = program_namespace()
        if namespace is not None and namespace.get(named) is not obj:
            raise PicklingError(
                f"cannot pickle the class {named} — only a class "
                "the program defines at its top level is found again by name"
            )
        if self.proto >= 4:  # ty: ignore[missing-attribute]
            self.save(_PROGRAM_MODULE)
            self.save(named)
            self.write(pickle.STACK_GLOBAL)  # ty: ignore[missing-attribute]
        else:
            self._save_toplevel_by_name(_PROGRAM_MODULE, named)  # ty: ignore[missing-attribute]
        self.memoize(obj)  # ty: ignore[missing-attribute]


class _Carried(Exception):
    """What failed while `_Pickler` wrote, carried out unchanged."""

    def __init__(self, carried: BaseException) -> None:
        super().__init__()
        self.carried = carried


class _Foreign(Exception):
    """A global the data names that is read in a process of its own."""


class _Stub:
    """What a global read elsewhere stands for while `find_class` is asked.

    It takes any call, state, item or attribute, so the rest of the data is
    walked and every global it names is put to the program's `find_class`
    before any of them is read.
    """

    def __new__(cls, *_args: object, **_kwargs: object) -> Self:
        return object.__new__(cls)

    def __init__(self, *_args: object, **_kwargs: object) -> None:
        pass

    def __call__(self, *_args: object, **_kwargs: object) -> _Stub:
        return _Stub()

    def __setstate__(self, _state: object) -> None:
        pass

    def __setitem__(self, _key: object, _value: object) -> None:
        pass

    def __getattr__(self, _name: str) -> _Stub:
        return _Stub()


class _Kept:
    """A POOP value a program's `persistent_load` answered, inside what was read."""

    __slots__ = ("value",)

    def __init__(self, value: object) -> None:
        self.value = value


class _Sealed(type):
    """A class the data's `BUILD` cannot change, as it can change a Python class.

    `pickle`'s `BUILD` hands the value it last made its state, a class
    included: to its `__setstate__` if it has one, and into its attributes if
    not. This one is found on the class before the class's own, so the
    classes made here are refused it, and stay as they were made.
    """

    @property
    def __setstate__(cls) -> Callable[[object], Never]:  # noqa: PLE0302 — a property, read on the class
        def changed(_state: object) -> Never:
            raise UnpicklingError(
                f"cannot load data that changes the class {cls.__name__}"
            )

        return changed


class _Ghost:
    """An instance of a program class the data makes, recorded and not made.

    `pickle` calls the class, or its `__new__`, and hands the instance its
    state, with the natives it read. The program's code is run with POOP
    values instead, once the data is read: `_rebuilt` makes the instance.
    """

    __slots__ = (
        "_args",
        "_called",
        "_items",
        "_kwargs",
        "_pairs",
        "_state",
        "_stated",
    )

    # The program class, and whether the state is the record `_elsewhere`
    # writes; set when each `_Sealed` class is made.
    _cls: type
    _records: bool

    _args: tuple[object, ...]
    _called: bool
    _kwargs: dict[str, object]
    _stated: bool
    _state: object
    _items: list[object]
    _pairs: list[tuple[object, object]]

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        ghost = object.__new__(cls)
        ghost._args = args
        ghost._kwargs = kwargs
        ghost._called = False
        ghost._stated = False
        ghost._state = None
        ghost._items = []
        ghost._pairs = []
        return ghost

    def __init__(self, *_args: object, **_kwargs: object) -> None:
        self._called = True

    def extend(self, items: list[object]) -> None:
        self._items.extend(items)

    def __setitem__(self, key: object, item: object) -> None:
        self._pairs.append((key, item))

    def __setstate__(self, state: object) -> None:
        if type(self)._records:
            called, args, kwargs, stated, state = _record(state)
            self._called = called
            self._args = args
            self._kwargs = kwargs
        else:
            stated = True
        self._stated = stated
        self._state = state


def _record(
    state: object,
) -> tuple[bool, tuple[object, ...], dict[str, object], bool, object]:
    """The record the process of its own writes of an instance it read."""
    if isinstance(state, tuple) and len(state) == 5:
        called, args, kwargs, stated, value = state
        if (
            type(called) is bool
            and type(args) is tuple
            and type(kwargs) is dict
            and all(type(key) is str for key in kwargs)
            and type(stated) is bool
        ):
            return called, args, kwargs, stated, value
    raise UnpicklingError("cannot load what the process that read the data answered")


# The natives POOP's values are written as, by module, and the two functions
# older protocols write `bytes` and an instance with: what is read here.
_LOADABLE: dict[str, frozenset[str]] = {
    "builtins": frozenset(
        {"bytearray", "bytes", "complex", "frozendict", "frozenset", "set"}
    ),
    "_codecs": frozenset({"encode"}),
    "array": frozenset({"_array_reconstructor", "array"}),
    "datetime": frozenset({"date", "datetime", "time", "timedelta", "timezone"}),
    "decimal": frozenset({"Decimal"}),
    "zoneinfo": frozenset({"ZoneInfo"}),
}

_NATIVES: dict[str, object] = {
    "builtins": builtins,
    "_codecs": sys.modules["_codecs"],
    "array": array,
    "datetime": datetime,
    "decimal": decimal,
    "zoneinfo": zoneinfo,
}


def _loadable(  # noqa: PLR0911 — one answer for each class read here
    module: str, name: str, foreign: Callable[[str], object]
) -> object | None:
    """What the data's `module.name` is read as here, or `None` if not here.

    The classes are immutable, so the data's `BUILD` cannot change them. The
    two Python functions, and `Fraction`, `Random` and `LogRecord`, Python classes,
    are answered by stand-ins made for this one name, so a change the data makes to one
    reaches nothing else. So is `SimpleNamespace`, whose attributes are natives.
    """
    if name in _LOADABLE.get(module, ()):
        return getattr(_NATIVES[module], name)
    if (module, name) == ("copyreg", "__newobj__"):
        return _newobj()
    if (module, name) == ("builtins", "getattr"):
        return _zone_getattr(foreign)
    if (module, name) == ("fractions", "Fraction"):
        return _Sealed("Fraction", (), {"__slots__": (), "__new__": _fraction})
    if (module, name) == ("random", "Random"):
        return _Sealed("Random", (random.Random,), {"__slots__": ()})
    if (module, name) == ("logging", "LogRecord"):
        body = {"__slots__": (), "_cls": LogRecord, "_records": False}
        return _Sealed("LogRecord", (_Ghost,), body)
    if (module, name) == ("types", "SimpleNamespace"):
        body = {"__slots__": (), "_cls": SimpleNamespace, "_records": False}
        return _Sealed("SimpleNamespace", (_Ghost,), body)
    return None


def _newobj() -> Callable[..., object]:
    def newobj(cls: Any, *args: object) -> object:  # noqa: ANN401 — whatever the data names
        return cls.__new__(cls, *args)

    return newobj


def _zone_getattr(
    foreign: Callable[[str], object],
) -> Callable[[object, object], object]:
    """`getattr` as a `ZoneInfo` is written with; for any other, read elsewhere."""

    def zone_getattr(owner: object, name: object) -> object:
        if owner is zoneinfo.ZoneInfo and name == "_unpickle":
            return zoneinfo.ZoneInfo._unpickle  # ty: ignore[missing-attribute]
        return foreign("builtins.getattr")

    return zone_getattr


def _fraction(_cls: type, *args: object, **kwargs: object) -> fractions.Fraction:
    return fractions.Fraction(*args, **kwargs)  # ty: ignore[no-matching-overload]


class _Unpickler(pickle.Unpickler):
    """`pickle`'s own reader, reading only the natives POOP's values are written as.

    Any other global is `_Foreign`, read in a process of its own; reading
    what that process answers (`records`), it is refused. A name `__main__`
    holds is a program class, answered by a `_Sealed` class whose instances
    are `_Ghost`s.

    With `consult`, the program's subclass of `Unpickler`, every global goes
    first to its `find_class`, and to its `persistent_load` every reference.
    A global its `find_class` lets be read elsewhere is a `_Stub` here, so
    the whole of the data is asked about; `allowed` maps each global the
    data names to the one `find_class` answered for it.
    """

    def __init__(  # noqa: PLR0913 — Python's keywords, and the two of POOP's
        self,
        file: Any,  # noqa: ANN401 — a native file
        *,
        fix_imports: bool = True,
        encoding: str = "ASCII",
        errors: str = "strict",
        records: bool = False,
        consult: Any = None,  # noqa: ANN401 — the program's subclass
    ) -> None:
        super().__init__(
            file, fix_imports=fix_imports, encoding=encoding, errors=errors
        )
        self._fix_imports = fix_imports
        self._records = records
        self._ghosts: dict[str, type] = {}
        self._consult = consult
        self.allowed: dict[tuple[str, str], tuple[str, str]] = {}
        self.went_foreign = False

    def _foreign(self, name: str) -> object:
        """A global read elsewhere: a `_Stub` while `find_class` is asked."""
        if self._consult is None:
            raise _Foreign(name)
        self.went_foreign = True
        return _Stub

    def find_class(self, module: str, name: str) -> object:
        if self._consult is None:
            return self._found(module, name)
        answered = self._consult.find_class(Str(module), Str(name))
        if isinstance(answered, Global):
            target = (answered.module, answered.name)
        elif _by_name(answered):
            target = (_PROGRAM_MODULE, answered.__name__)
        else:
            raise mirrors.TypeError(
                "#find_class must answer what the mirror's own #find_class answers "
                f"or one of the program's classes, got {_described(answered)}"
            )
        self.allowed[module, name] = target
        return self._found(*target)

    def _found(self, module: str, name: str) -> object:
        # Python finds `__main__.Point` in the script that runs; the script
        # here is the POOP program, not the interpreter's own `__main__`.
        if module == _PROGRAM_MODULE:
            return self._ghost(name)
        # Python 2's names, which protocols 0 to 2 write, mapped as `pickle`'s
        # own `find_class` maps them.
        if self._fix_imports:
            module, name = _compat_pickle.NAME_MAPPING.get(
                (module, name),
                (_compat_pickle.IMPORT_MAPPING.get(module, module), name),
            )
        found = _loadable(module, name, self._foreign)
        if found is not None:
            return found
        if self._records:
            raise UnpicklingError(f"cannot load {module}.{name} — {_ONLY} loaded")
        return self._foreign(f"{module}.{name}")

    def persistent_load(self, pid: object) -> object:
        if isinstance(pid, str) and pid.startswith(_CLASS):
            # Python names a program class as the global `__main__.Point`,
            # which it puts to `find_class`; POOP writes it as a reference.
            if self._consult is not None:
                return self.find_class(_PROGRAM_MODULE, pid.removeprefix(_CLASS))
            return self._ghost(pid.removeprefix(_CLASS))
        if self._consult is not None:
            return _Kept(self._consult.persistent_load(_poop(pid, Memo())))
        raise UnpicklingError(f"refused to load the reference {pid!r}")

    def _ghost(self, name: str) -> type:
        if name not in self._ghosts:
            cls = _program_class_named(name)
            self._ghosts[name] = _Sealed(
                cls.__name__,
                (_Ghost,),
                {"__slots__": (), "_cls": cls, "_records": self._records},
            )
        return self._ghosts[name]


# The process that reads data naming a foreign global: Python's own reader,
# isolated (`-I`), with every `__main__` name and class reference a stand-in
# that records how the data made it. It answers one line of JSON, then what
# it read, written again for `_Unpickler` to read with `records`: only the
# natives `_LOADABLE` names, and each stand-in as a `copyreg.__newobj__` of
# its class and its record.
_ELSEWHERE = r"""
import array, copyreg, datetime, decimal, fractions, io, json, os, pickle, sys, types
import zoneinfo

data_fd, answer_fd = int(sys.argv[1]), int(sys.argv[2])
allowed = json.loads(sys.argv[6])
allowed = None if allowed is None else {(m, n): (tm, tn) for m, n, tm, tn in allowed}
os.set_inheritable(data_fd, False)
os.set_inheritable(answer_fd, False)
chunks = []
while chunk := os.read(data_fd, 65536):
    chunks.append(chunk)
os.close(data_fd)


class Ghost:
    called, args, kwargs, stated, state = False, (), {}, False, None

    def __new__(cls, *args, **kwargs):
        ghost = object.__new__(cls)
        ghost.args, ghost.kwargs = args, kwargs
        return ghost

    def __init__(self, *args, **kwargs):
        self.called = True

    def __setstate__(self, state):
        self.stated, self.state = True, state

    def __reduce_ex__(self, protocol):
        record = (self.called, self.args, self.kwargs, self.stated, self.state)
        return (copyreg.__newobj__, (type(self),), record)


ghosts = {}


def ghost(name):
    if name not in ghosts:
        ghosts[name] = type(name, (Ghost,), {"__module__": "__main__"})
    return ghosts[name]


class Reader(pickle.Unpickler):
    def find_class(self, module, name):
        if allowed is not None:
            if (module, name) not in allowed:
                raise pickle.UnpicklingError(
                    f"find_class was not asked about {module}.{name}"
                )
            module, name = allowed[module, name]
        if module == "__main__":
            return ghost(name)
        return super().find_class(module, name)

    def persistent_load(self, pid):
        if isinstance(pid, str) and pid.startswith("class:"):
            return ghost(pid.removeprefix("class:"))
        raise pickle.UnpicklingError(f"refused to load the reference {pid!r}")


class Writer(pickle.Pickler):
    def persistent_id(self, obj):
        if isinstance(obj, type) and obj in ghosts.values():
            return "class:" + obj.__name__
        return None


LEAVES = {
    type(None), bool, int, float, complex, str, bytes, bytearray, array.array,
    decimal.Decimal, fractions.Fraction, datetime.date, datetime.datetime,
    datetime.time, datetime.timedelta, datetime.timezone, zoneinfo.ZoneInfo,
}


def refused(value):
    seen, waiting = set(), [value]
    while waiting:
        item = waiting.pop()
        if id(item) in seen:
            continue
        seen.add(id(item))
        kind = type(item)
        if kind in LEAVES or (isinstance(item, type) and item in ghosts.values()):
            continue
        if kind in (list, tuple, set, frozenset):
            waiting.extend(item)
        elif kind in (dict, frozendict):
            waiting.extend(item.keys())
            waiting.extend(item.values())
        elif kind in ghosts.values():
            waiting.extend((item.args, item.kwargs, item.state))
        elif kind is types.SimpleNamespace:
            waiting.append(vars(item))
        elif isinstance(item, type):
            return {"refused": [True, item.__name__]}
        else:
            return {"refused": [False, kind.__name__]}
    return None


def raised(exc):
    kind, args = type(exc), list(exc.args)
    try:
        json.dumps(args)
        same = str(kind(*args)) == str(exc)
    except Exception:
        same = False
    return {"raised": [kind.__module__, kind.__qualname__, args if same else [str(exc)]]}


stream, written = io.BytesIO(b"".join(chunks)), b""
try:
    value = Reader(
        stream,
        fix_imports=sys.argv[3] == "1",
        encoding=sys.argv[4],
        errors=sys.argv[5],
    ).load()
    answer = refused(value)
    if answer is None:
        out = io.BytesIO()
        Writer(out, 5).dump(value)
        answer, written = {"loaded": stream.tell()}, out.getvalue()
except BaseException as exc:
    answer = raised(exc)
with open(answer_fd, "wb") as sink:
    sink.write(json.dumps(answer).encode() + b"\n" + written)
"""


def _elsewhere(
    data: bytes,
    *,
    fix_imports: bool,
    encoding: str,
    errors: str,
    allowed: dict[tuple[str, str], tuple[str, str]] | None = None,
) -> tuple[object, int]:
    """What `data` holds, read in a Python process of its own, and its length.

    What the data calls runs there, so it reaches the system as it does in
    Python and nothing of the interpreter that runs the program. The process
    shares the program's standard streams and directory. With `allowed`, the
    process reads only the globals a program's `find_class` was asked about,
    as the ones it answered.
    """
    told_allowed = (
        None
        if allowed is None
        else [[*key, *target] for key, target in allowed.items()]
    )
    data_read, data_write = os.pipe()
    answer_read, answer_write = os.pipe()
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            stream.flush()
    try:
        reader = subprocess.Popen(  # noqa: S603 — the interpreter itself, with a fixed script
            [
                sys.executable,
                "-I",
                "-c",
                _ELSEWHERE,
                str(data_read),
                str(answer_write),
                "1" if fix_imports else "0",
                encoding,
                errors,
                json.dumps(told_allowed),
            ],
            pass_fds=(data_read, answer_write),
        )
    except BaseException:
        os.close(data_write)
        os.close(answer_read)
        raise
    finally:
        os.close(data_read)
        os.close(answer_write)
    with os.fdopen(data_write, "wb") as sink, contextlib.suppress(BrokenPipeError):
        sink.write(data)
    with os.fdopen(answer_read, "rb") as source:
        answer = source.read()
    code = reader.wait()
    head, _, written = answer.partition(b"\n")
    try:
        told = json.loads(head)
    except ValueError as exc:
        reraise_programs_own(exc)
        raise UnpicklingError(
            f"the process that read the data ended with code {code}"
        ) from None
    if "raised" in told:
        _raise(*told["raised"])
    if "refused" in told:
        _unloadable_named(*told["refused"])
    native = _Unpickler(io.BytesIO(written), records=True).load()
    return native, told["loaded"]


def _raise(module: str, name: str, args: list[object]) -> Never:
    """Raise what reading the data raised in the process of its own.

    A builtin exception is raised as it was, and `pickle`'s own failure as
    its mirror; any other is named in a `Pickle.UnpicklingError`.
    """
    if module in ("pickle", "_pickle") and name == "UnpicklingError":
        raise UnpicklingError(*args)
    kind = getattr(builtins, name, None) if module == "builtins" else None
    if isinstance(kind, type) and issubclass(kind, BaseException):
        try:
            error = kind(*args)
        except Exception:  # noqa: BLE001 — a class its message alone does not make
            error = None
        if error is not None:
            raise error
    message = ": ".join([name, *(str(arg) for arg in args[:1])])
    raise UnpicklingError(f"reading the data raised {message}")


def _protocol(value: object, selector: str) -> int | None:
    return an_int(value, selector, "protocol", None)


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _binary(value: object, selector: str) -> Any:  # noqa: ANN401 — a native file
    if isinstance(value, File) and value._binary:
        return value._file
    needed = "read" if selector == "Unpickler" else "write"
    if (own := filelike(value, needed)) is not None:
        return own
    raise mirrors.TypeError(
        f"#{selector}'s file must be a file opened as bytes, "
        f"got {article(type(value).__name__)}"
    )


def _guarded[R](fn: Callable[[], R]) -> R:
    """`fn`'s answer, with `pickle`'s failure to write raised as its mirror.

    A `TypeError` or `AttributeError` is a value `pickle` cannot write.
    """
    try:
        return fn()
    except (pickle.PicklingError, TypeError, AttributeError) as exc:
        reraise_programs_own(exc)
        raise PicklingError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _read[R](fn: Callable[[], R]) -> R:
    """`fn`'s answer, with `pickle`'s failure to read raised as its mirror.

    Anything else is the data's: a global it names that no module holds, or a
    function it calls that fails, is raised as Python raises it.
    """
    try:
        return fn()
    except pickle.UnpicklingError as exc:
        reraise_programs_own(exc)
        raise UnpicklingError(str(exc)) from None


def dumped(obj: object, protocol: int | None = None) -> bytes:
    """`obj` written as `pickle.dumps` writes its native twin."""
    buffer = io.BytesIO()
    memo = Memo(protocol)
    native = _native(obj, memo)
    _guarded(lambda: _Pickler(buffer, protocol).dump_walked(native, memo))
    return buffer.getvalue()


def loaded(
    data: bytes,
    *,
    fix_imports: bool = True,
    encoding: str = "ascii",
    errors: str = "strict",
) -> object:
    """The POOP value `data` holds, its globals found as Python finds them."""
    reader = _Unpickler(
        io.BytesIO(data), fix_imports=fix_imports, encoding=encoding, errors=errors
    )
    try:
        native = _read(reader.load)
    except _Foreign as foreign:
        native = foreign
    # Read outside the handler, so a failure there is not told as following one.
    if isinstance(native, _Foreign):
        native, _ = _elsewhere(
            data, fix_imports=fix_imports, encoding=encoding, errors=errors
        )
    return _poop(native, Memo())


def _overrides(cls: type, name: str) -> bool:
    """Whether a class the program wrote, below the mirror, defines `name`."""
    return any(name in vars(k) for k in cls.__mro__ if _program_class(k))


# What a subclass of Python's pickler overrides that has no POOP form.
_LEFT_OUT_HOOKS = ("reducer_override", "dispatch_table")


@final
class Global(Object, name="global"):
    """A global as `Unpickler.find_class` finds it: `<global os.getcwd>`.

    What the mirror's own `find_class` answers for a module other than the
    program's, for a program's override to answer in turn; the global is
    read as Python's `pickle` reads it, in a process of its own when it is
    not one of POOP's values (ADR 241).
    """

    __slots__ = ("module", "name")

    module: str
    name: str

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError("a global is answered by an Unpickler's #find_class")

    @classmethod
    def _of(cls, module: str, name: str) -> Global:
        found = object.__new__(cls)
        found.module = module
        found.name = name
        return found

    def __str__(self) -> str:
        return f"<global {self.module}.{self.name}>"


def _a_str(value: object, selector: str, role: str) -> str:
    native = to_python(value)
    if not isinstance(native, str):
        raise mirrors.TypeError(
            f"#{selector}'s {role} must be a str, got {_described(value)}"
        )
    return native


class Pickler(Object, name="Pickler"):
    """A writer onto a file opened as bytes: `Pickle.Pickler(f)`.

    Each `dump` writes one value; a value written twice is written once and
    named the second time, as Python's pickler does, until `clear_memo`.
    """

    __slots__ = ("_memo", "_native")

    _native: _Pickler
    _memo: Memo

    # In `__init__`, as Python's: what a subclass is built with reaches its own.
    def __init__(
        self,
        file: File,
        protocol: Int | int | NoneClass | None = None,
        fix_imports: Flag = True,
    ) -> None:
        cls = type(self)
        native = _binary(file, "Pickler")
        number = _protocol(protocol, "Pickler")
        flag = _flag(fix_imports, "Pickler", "fix_imports")
        for hook in _LEFT_OUT_HOOKS:
            if _overrides(cls, hook):
                raise mirrors.TypeError(
                    f"{cls.__name__} defines {hook}, which has no POOP form — "
                    "a pickler writes POOP's values and the program's classes"
                )
        consult = self if _overrides(cls, "persistent_id") else None
        self._native = _guarded(
            lambda: _Pickler(native, number, fix_imports=flag, consult=consult)
        )
        self._memo = Memo(number)

    def dump(self, obj: object) -> NoneClass:
        native = _native(obj, self._memo)
        _guarded(lambda: self._native.dump_walked(native, self._memo))
        return none

    def persistent_id(self, _obj: object) -> NoneClass:
        return none

    def clear_memo(self) -> NoneClass:
        self._native.clear_memo()
        self._memo.clear()
        return none

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


class Unpickler(Object, name="Unpickler"):
    """A reader from a file opened as bytes: `Pickle.Unpickler(f)`.

    Each `load` reads one value, finding its globals as Python's unpickler
    does, and answers it as POOP values.
    """

    __slots__ = ("_file", "_memo", "_native", "_options")

    _native: _Unpickler
    _memo: Memo
    _file: Any
    _options: dict[str, Any]

    def __init__(
        self,
        file: File,
        *,
        fix_imports: Flag = True,
        encoding: object = "ASCII",
        errors: object = "strict",
    ) -> None:
        cls = type(self)
        self._file = _binary(file, "Unpickler")
        self._options = {
            "fix_imports": _flag(fix_imports, "Unpickler", "fix_imports"),
            "encoding": encoding_name(encoding, "Unpickler"),
            "errors": handler_name(errors, "Unpickler"),
        }
        consult = (
            self
            if _overrides(cls, "find_class") or _overrides(cls, "persistent_load")
            else None
        )
        self._native = _Unpickler(self._file, consult=consult, **self._options)
        self._memo = Memo()

    def load(self) -> object:
        """The next value, read elsewhere from where it starts if it names a
        foreign global, and the file left where that value ends."""
        file = self._file
        # A program's own file need not say whether it can seek.
        seekable = getattr(file, "seekable", None)
        start = file.tell() if seekable is not None and seekable() else None
        reader = self._native
        reader.went_foreign = False
        try:
            native = _read(reader.load)
        except _Foreign as foreign:
            native = foreign
        if isinstance(native, _Foreign) or reader.went_foreign:
            if start is None:
                raise UnpicklingError(
                    f"cannot load {native if isinstance(native, _Foreign) else 'a global'} "
                    "from a file that cannot seek back — data that names it is "
                    "read again, in a process of its own"
                )
            file.seek(start)
            native, length = _elsewhere(
                file.read(),
                allowed=dict(reader.allowed) if reader.went_foreign else None,
                **self._options,
            )
            file.seek(start + length)
        return _poop(native, self._memo)

    def find_class(self, module: object, name: object) -> object:
        """The global `module.name`, as Python's `find_class` finds it: one of
        the program's classes for `__main__`, a `global` for any other."""
        found_module = _a_str(module, "find_class", "module")
        found_name = _a_str(name, "find_class", "name")
        if found_module == _PROGRAM_MODULE:
            return _program_class_named(found_name)
        return Global._of(found_module, found_name)

    def persistent_load(self, _pid: object) -> Never:
        raise UnpicklingError(
            "A load persistent id instruction was encountered, but no "
            "persistent_load function was specified."
        )

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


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
