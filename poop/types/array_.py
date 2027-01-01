"""`Array`, the type of Python's `array.array`, carrying the `array` module.

Built as `Decimal` and `Struct` are
(`doc/adr/0130-array-is-the-array-type-and-carries-the-array-module.md`): one
injected name is the type and the module. `Array("i", [1, 2, 3])` builds an
array of machine values of one type, which answers every method of Python's
`array.array` and every collection message a `list` answers; the class holds
the module's `typecodes` and its `ArrayType` alias as attributes.

Elements are held as natives, as Python's array holds them, and wrapped as POOP
values on the way out: an `int`, a `float`, a `complex` or a one-character
`str`, by the type code. Bytes in and out are POOP's `bytes`.
"""

import array
from typing import TYPE_CHECKING, Any, ClassVar, Self, cast, final

from poop.types import mirrors
from poop.types._argument import a_collection, an_int, bytes_like
from poop.types._at import (
    indexing,
    no_element_at,
    no_element_equal_to,
    nothing_to_remove,
)
from poop.types._bridge import to_poop, to_python
from poop.types._filelike import filelike
from poop.types._iterable_mixin import _IterableMixin, _sorted
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._ordered import _OrderedMixin
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import _faithful
from poop.types._reflected import reflected, repeated
from poop.types._repeat import _repeat_count
from poop.types._sentinel import NOT_A_COUNT
from poop.types._unwrap import _is_absent, _searched
from poop.types._value_eq import _ValueEqMixin
from poop.types._value_first import _ValueFirst
from poop.types.boolean import false, to_boolean
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.memory_view import MemoryView
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import answer as on_disk
from poop.types.slice import _resolve_py_slice
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator

    from poop.types._argument import Key
    from poop.types._index import Index
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.slice import Slice

type _Native = array.array[Any]

_INTEGERS = frozenset("bBhHiIlLqQ")
_REALS = frozenset("efd")
_COMPLEXES = frozenset({"Zf", "Zd"})
_CHARACTERS = frozenset("uw")


def _answer[R](fn: Callable[..., R], *args: object) -> R:
    """`fn`'s answer, with CPython's refusal raised as its mirror.

    What reaches here names no construct POOP forbids — `signed char is
    greater than maximum`, `bytes length not a multiple of item size`, `can
    only extend with array of same kind`, `bad typecode (must be b, B, …)` —
    so it passes through unchanged (ADR 38); only the class becomes the one
    `except_` catches.
    """
    try:
        return fn(*args)
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None


def _expected(typecode: str) -> str:
    if typecode in _INTEGERS:
        return "an int"
    if typecode in _REALS:
        return "an int or a float"
    if typecode in _COMPLEXES:
        return "a number"
    return "a str of one character"


def _converts(raw: object, *slots: str) -> bool:
    return any(hasattr(type(raw), slot) for slot in slots)


def _fits(typecode: str, raw: object) -> bool:
    # A number converts itself, a `Decimal`, a `Fraction` or a program's own.
    if typecode in _INTEGERS:
        return _converts(raw, "__index__")
    if typecode in _REALS:
        return _converts(raw, "__float__", "__index__")
    if typecode in _COMPLEXES:
        return _converts(raw, "__complex__", "__float__", "__index__")
    return isinstance(raw, str) and len(raw) == 1


def _element(typecode: str, value: object, selector: str) -> object:
    """`value` as the native an array of `typecode` holds, or POOP's refusal.

    CPython answers `'str' object cannot be interpreted as an integer`, `must
    be real number, not str` or `array item must be a unicode character, not
    int`, naming neither the message nor the array's type code.
    """
    raw = to_python(value)
    if _fits(typecode, raw):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects {_expected(typecode)} for an array of typecode "
        f"{typecode!r}, got {article(type(value).__name__)}"
    )


def _typecode(value: object) -> str:
    # CPython: `array() argument 1 must be str, not int`, a call where POOP
    # has a message.
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#Array expects a typecode as a str, got {article(type(value).__name__)}"
    )


def _binary_file(value: object, selector: str) -> object:
    """The native file behind a `File` opened in binary mode, or POOP's refusal."""
    if isinstance(value, File) and value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        f"#{selector} expects a file opened as bytes, "
        f"got {article(type(value).__name__)}"
    )


def _unicode_only(native: _Native, selector: str) -> None:
    # CPython: `tounicode() may only be called on unicode type arrays ('u' or
    # 'w')`, the message written as a Python call.
    if native.typecode not in _CHARACTERS:
        raise mirrors.ValueError(
            f"#{selector} is answered by an array of typecode 'u' or 'w' only, "
            f"got typecode {native.typecode!r}"
        )


@final
class ArrayIterator(_IteratorBase[Object], name="arrayiterator"):
    """What `iter` answers: an array's elements, one at a time, as POOP values."""

    __slots__ = ()


@final
class Array(
    _OrderedMixin,
    _ValueEqMixin,
    _IterableMixin[Object],
    _ValueFirst,
    Object,
    name="array",
):
    """Python's `array.array`, and on its class side, Python's `array` module.

    Its name is Python's, `array`, as `type(a).__name__` reads: the injected
    name is PascalCase, as every mirrored module's is, and the value prints as
    `array('i', [1, 2, 3])`. `typecode` and `itemsize` are read-only attributes.
    `tests/test_types/test_array.py` holds an instance to `array.array`'s
    members and the class to the module's names, so a name a later Python adds
    fails the suite instead of going unmirrored.
    """

    __slots__ = (
        "__weakref__",
        "_value",
    )
    _value: _Native
    _eq_attr: ClassVar[str] = "_value"
    __hash__ = None

    typecodes = Tuple(*(Str(code) for code in array.typecodes))

    def __init__(self, typecode: Str, initializer: Object | None = None) -> None:
        code = _typecode(typecode)
        if _is_absent(initializer):
            self._value = _answer(array.array, code)
            return
        raw = _faithful(initializer)
        if isinstance(raw, (str, bytes, bytearray, memoryview, array.array)):
            self._value = _answer(array.array, code, raw)
            return
        source = a_collection(initializer, "Array")
        self._value = _answer(array.array, code)
        self._value.fromlist(self._natives(source, "Array"))

    def _eq_comparable(self, other: object) -> bool:
        return super()._eq_comparable(other) or isinstance(
            other, (ByteArray, MemoryView)
        )

    @classmethod
    def _of(cls, native: _Native) -> Array:
        made = object.__new__(cls)
        made._value = native
        return made

    def _natives(self, source: Iterable[object], selector: str) -> list[object]:
        code = self._value.typecode
        return [_element(code, value, selector) for value in source]

    def __iter__(self) -> Iterator[Object]:
        return (cast("Object", to_poop(value)) for value in self._value)

    def __len__(self) -> int:
        return len(self._value)

    def __contains__(self, item: object) -> bool:
        return _searched(item) in self._value

    # The attributes.

    @property
    def typecode(self) -> Str:
        return Str(self._value.typecode)

    @property
    def itemsize(self) -> Int:
        return Int(self._value.itemsize)

    # What a sequence answers, as `list` does.

    def len(self) -> Int:
        return Int(len(self._value))

    def at(self, index: Index) -> Object:
        with indexing(self, self._value, index):
            return cast("Object", to_poop(self._value[index]))

    def at_put(self, index: Index, x: Object) -> Array:
        """Replace the element at `index`, the write half of `at`, as on `list`."""
        raw = _element(self._value.typecode, x, "at_put")
        with indexing(self, self._value, index, "at_put"):
            _answer(self._value.__setitem__, index, raw)
        return self

    def slice(
        self,
        start_or_slice: Index | Slice | NoneClass | None,
        stop: Index | NoneClass | None = None,
        step: Index | NoneClass | None = None,
    ) -> Array:
        return Array._of(self._value[_resolve_py_slice(start_or_slice, stop, step)])

    def iter(self) -> ArrayIterator:
        return ArrayIterator(iter(self))

    def includes(self, x: Object) -> Boolean:
        return to_boolean(x in self)

    def reversed(self) -> Array:
        return Array._of(array.array(self._value.typecode, self._value[::-1]))

    def __add__(self, other: object) -> Array:
        if not isinstance(other, Array):
            return NotImplemented
        return Array._of(_answer(self._value.__add__, other._value))

    def __iadd__(self, other: object) -> Self:
        answer = reflected(other, "__radd__", self)
        if answer is not NotImplemented:
            return answer
        if not isinstance(other, Array):
            return NotImplemented
        _answer(self._value.__iadd__, other._value)
        return self

    def __mul__(self, other: object) -> Array:
        return repeated(self, other, lambda count: Array._of(self._value * count))

    def __rmul__(self, other: object) -> Array:
        count = _repeat_count(other)
        if count is NOT_A_COUNT:
            return NotImplemented
        return Array._of(self._value * count)

    def __imul__(self, other: object) -> Self:
        answer = reflected(other, "__rmul__", self)
        if answer is not NotImplemented:
            return answer
        count = _repeat_count(other)
        if count is NOT_A_COUNT:
            return NotImplemented
        self._value *= count
        return self

    def sorted(self, *, key: Key[Object] = None, reverse: Boolean = false) -> List:
        return List(*_sorted(list(self), key, reverse))

    # Python's methods.

    def append(self, x: Object) -> NoneClass:
        _answer(self._value.append, _element(self._value.typecode, x, "append"))
        return none

    def buffer_info(self) -> Tuple:
        address, length = self._value.buffer_info()
        return Tuple(Int(address), Int(length))

    def byteswap(self) -> NoneClass:
        _answer(self._value.byteswap)
        return none

    def clear(self) -> NoneClass:
        self._value.clear()
        return none

    def count(self, x: Object) -> Int:
        return Int(self._value.count(_searched(x)))

    def extend(self, iterable: Object) -> NoneClass:
        if isinstance(iterable, Array):
            _answer(self._value.extend, iterable._value)
        else:
            source = a_collection(iterable, "extend")
            # One by one: the block behind an iterator sees the elements before
            # its own, and they stay when it fails, as in Python.
            code = self._value.typecode
            for value in source:
                _answer(self._value.append, _element(code, value, "extend"))
        return none

    def frombytes(self, buffer: Object, /) -> NoneClass:
        _answer(self._value.frombytes, bytes_like(buffer, "frombytes"))
        return none

    def fromfile(self, f: File, n: Int, /) -> NoneClass:
        native = _binary_file(f, "fromfile")
        count = an_int(n, "fromfile", "n")
        try:
            on_disk(self._value.fromfile, cast("Any", native), count)
        except EOFError as caught:
            # CPython: `read() didn't return enough bytes`, a call to a method
            # POOP's `File` answers as a message. The items read are kept, as
            # in Python.
            reraise_programs_own(caught)
            raise mirrors.EOFError(
                f"#fromfile read fewer than {count} items — the file ended"
            ) from None
        return none

    def fromlist(self, list: List, /) -> NoneClass:  # noqa: A002 — array's own name
        # CPython: `arg must be list`, with neither the message nor the kind
        # it was given.
        if not isinstance(list, List):
            raise mirrors.TypeError(
                f"#fromlist expects a list, got {article(type(list).__name__)}"
            )
        _answer(self._value.fromlist, self._natives(list, "fromlist"))
        return none

    def fromunicode(self, ustr: Str, /) -> NoneClass:
        _unicode_only(self._value, "fromunicode")
        raw = _faithful(ustr)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                f"#fromunicode expects a str, got {article(type(ustr).__name__)}"
            )
        self._value.fromunicode(raw)
        return none

    def index(
        self,
        x: Object,
        start: Index | NoneClass | None = None,
        stop: Index | NoneClass | None = None,
        /,
    ) -> Int:
        begin = an_int(start, "index", "start", 0)
        end = an_int(stop, "index", "stop", len(self._value))
        try:
            return Int(self._value.index(_searched(x), begin, end))
        except ValueError as exc:
            reraise_programs_own(exc)
            raise no_element_equal_to(self, x) from None

    def insert(self, i: Index, x: Object, /) -> NoneClass:
        raw = _element(self._value.typecode, x, "insert")
        _answer(self._value.insert, an_int(i, "insert", "i"), raw)
        return none

    def pop(self, i: Index | NoneClass | None = None, /) -> Object:
        try:
            if _is_absent(i):
                return cast("Object", to_poop(self._value.pop()))
            return cast("Object", to_poop(self._value.pop(an_int(i, "pop", "i"))))
        except IndexError as exc:
            reraise_programs_own(exc)
            if not self._value:
                raise nothing_to_remove(self, "IndexError") from None
            raise no_element_at(self, self._value, i) from None

    def remove(self, x: Object, /) -> NoneClass:
        try:
            self._value.remove(_searched(x))
        except ValueError as exc:
            reraise_programs_own(exc)
            raise no_element_equal_to(self, x) from None
        return none

    def reverse(self) -> NoneClass:
        self._value.reverse()
        return none

    def tobytes(self) -> Bytes:
        return Bytes(self._value.tobytes())

    def tofile(self, f: File, /) -> NoneClass:
        on_disk(self._value.tofile, cast("Any", _binary_file(f, "tofile")))
        return none

    def tolist(self) -> List:
        return List(*self)

    def tounicode(self) -> Str:
        _unicode_only(self._value, "tounicode")
        return Str(self._value.tounicode())

    def __str__(self) -> str:
        return type(self).__name__ + repr(self._value).removeprefix("array")


# `array.ArrayType` is `array.array` under a second name, and so is this.
# Set past `PoopMeta.__setattr__`, which refuses a program's rebinding.
type.__setattr__(Array, "ArrayType", Array)
