from collections.abc import Buffer
from typing import TYPE_CHECKING, Any, ClassVar, Self, cast
lazy from collections.abc import Iterable

from poop.types._argument import a_collection, an_int
from poop.types._at import (
    indexing,
    no_element_at,
    no_element_equal_to,
    nothing_to_remove,
)
from poop.types._bytes_like import _BytesLikeMixin, _from_hex
from poop.types._iterable_mixin import _IterableMixin
from poop.types._ordered import _OrderedMixin
from poop.types._printf import printf
from poop.types._raised import reraise_programs_own
from poop.types._reflected import reflected
from poop.types._repeat import _repeat_count
from poop.types._sentinel import NOT_A_COUNT
from poop.types._unwrap import (
    _faithful,
    _is_absent,
)
from poop.types._value_eq import _ValueEqMixin
from poop.types.byte_array_iterator import ByteArrayIterator
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object

# circular: bytes imports byte_array, and so do the two that lend their bytes
lazy from poop.types.array_ import Array
lazy from poop.types.bytes import Bytes
lazy from poop.types.memory_view import MemoryView

if TYPE_CHECKING:
    from poop.types._index import Index
    from poop.types.none import NoneClass
    from poop.types.string import Str


class ByteArray(
    _BytesLikeMixin["ByteArray"],
    _OrderedMixin,
    _ValueEqMixin,
    _IterableMixin[Int],
    Object,
    name="bytearray",
):
    __slots__ = ("_value",)
    _value: bytearray
    _eq_attr: ClassVar[str] = "_value"
    _eq_group: ClassVar[str | None] = "bytes"
    _order_group: ClassVar[str | None] = "bytes"
    __hash__ = None

    def __init__(
        self,
        value: bytearray | bytes | ByteArray | Iterable[int] | None = None,
    ) -> None:
        if value is None:
            self._value = bytearray()
        elif isinstance(value, ByteArray):
            self._value = bytearray(value._value)
        else:
            self._value = bytearray(value)

    # A `bytearray` compares with whatever lends its bytes, a `memoryview` and
    # an `array` included. `bytes` compares with neither, so no group holds them.
    def _eq_comparable(self, other: object) -> bool:
        return super()._eq_comparable(other) or isinstance(other, Array)

    def _ordered_with(self, other: object) -> bool:
        return super()._ordered_with(other) or isinstance(other, (MemoryView, Array))

    def __str__(self) -> str:
        return f"{type(self).__name__}({bytes(self._value)!r})"

    def _rewrap(self, raw: bytes | bytearray) -> ByteArray:
        return ByteArray(raw)

    def at_put(self, index: Index, byte: Int) -> ByteArray:
        # `indexing` words both failures as `at` does — CPython's own names
        # the subscripting `no_subscript` bans (`bytearray indices must be
        # integers or slices, not str`).
        # The value first, by its own name: `indexing` reads every
        # `TypeError` as a wrong *index*, and CPython raises one for a wrong
        # value too, which checked inside it would be blamed on the index.
        raw = an_int(byte, "at_put", "byte")
        with indexing(self, self._value, index, "at_put"):
            self._value[index] = raw
        return self

    @classmethod
    def fromhex(cls, s: Str) -> ByteArray:
        """The writable twin of `Bytes.fromhex`, which CPython has too.

        `Bytes` and `ByteArray` mirror each other message for message, the
        class-side ones included: CPython spells `bytearray.fromhex(…)` as it
        spells `bytes.fromhex(…)`.
        """
        return _from_hex(cls, bytearray, s)

    def iter(self) -> ByteArrayIterator:
        return ByteArrayIterator(self)

    def __add__(self, other: object) -> ByteArray:
        # Every byte-like passes: CPython concatenates `bytearray + bytes` and
        # answers bytearray. Anything else -> faithful TypeError, not #_value.
        answer = reflected(other, "__radd__", self)
        if answer is not NotImplemented:
            return answer
        raw = _faithful(other)
        if not isinstance(raw, Buffer):
            return NotImplemented
        return ByteArray(self._value + raw)

    # In place, as Python's are: an alias of the receiver sees the bytes, and
    # the name keeps the object it named (ADR 305).

    def __iadd__(self, other: object) -> Self:
        answer = reflected(other, "__radd__", self)
        if answer is not NotImplemented:
            return answer
        raw = _faithful(other)
        if not isinstance(raw, Buffer):
            return NotImplemented
        self._value.extend(cast("Any", raw))
        return self

    def __imul__(self, other: object) -> Self:
        answer = reflected(other, "__rmul__", self)
        if answer is not NotImplemented:
            return answer
        count = _repeat_count(other)
        if count is NOT_A_COUNT:
            return NotImplemented
        self._value *= count
        return self

    def __mod__(self, values: object) -> ByteArray:
        # `template % values`, as `Str.__mod__` (ADR 262).
        return ByteArray(printf(self._value, values))

    def append(self, byte: Int) -> NoneClass:
        self._value.append(an_int(byte, "append", "byte"))
        return none

    def clear(self) -> NoneClass:
        self._value.clear()
        return none

    def copy(self) -> ByteArray:
        return ByteArray(self._value)

    def take_bytes(self, n: Int | NoneClass | None = None) -> Bytes:
        """The first `n` bytes as a `Bytes`, removed from the receiver.

        Python 3.15's `bytearray.take_bytes`: all of them by default, so
        `buf.take_bytes()` replaces `bytes(buf)` followed by `buf.clear()`.
        A negative `n` counts from the end, as a slice bound does, and one
        past the size is CPython's own `IndexError` — it names no construct
        POOP forbids. A mutator with an answer, so it returns the bytes
        rather than `none`.
        """
        return Bytes(self._value.take_bytes(an_int(n, "take_bytes", "n", None)))

    def resize(self, size: Index) -> NoneClass:
        """Python 3.15's `bytearray.resize`: the receiver's length becomes `size`.

        Growing appends zero bytes, shrinking drops the tail, in place. A void
        mutator, so it answers `none`. A negative size is CPython's own
        `ValueError` (`Can only resize to positive sizes, got -1`), which names
        no construct POOP forbids and leaves the receiver as it was; the type
        of the size is `an_int`'s to refuse, as every other integer argument.
        """
        self._value.resize(an_int(size, "resize", "size"))
        return none

    def extend(self, iterable: Object) -> NoneClass:
        source = a_collection(iterable, "extend")
        raw = _faithful(source)
        # Bytes are already bytes; anything else is a collection whose every
        # element must be one, checked in `extend`'s name — CPython answers for
        # the first that is not with `expected iterable of integers; got: 'str'`.
        if isinstance(raw, Buffer):
            self._value.extend(cast("Any", raw))
        else:
            self._value.extend(an_int(byte, "extend", "byte") for byte in source)
        return none

    def insert(self, i: Index, byte: Int) -> NoneClass:
        self._value.insert(an_int(i, "insert", "index"), an_int(byte, "insert", "byte"))
        return none

    def pop(self, index: Index | NoneClass | None = None) -> Int:
        try:
            if _is_absent(index):
                return Int(self._value.pop())
            return Int(self._value.pop(an_int(index, "pop", "index")))
        except IndexError as exc:
            # The same two sentences `List.pop` answers — `pop from empty
            # bytearray` and `pop index out of range` name the method as a
            # call and leave the receiver out of both.
            reraise_programs_own(exc)
            if _is_absent(index):
                raise nothing_to_remove(self, "IndexError") from None
            raise no_element_at(self, self._value, index) from None

    def remove(self, byte: Int) -> NoneClass:
        try:
            self._value.remove(an_int(byte, "remove", "byte"))
        except ValueError as exc:
            reraise_programs_own(exc)
            raise no_element_equal_to(self, byte) from None
        return none

    def reverse(self) -> NoneClass:
        """Reverse this byte array in place, answering `none`.

        The twin of `reversed`, which leaves the receiver alone and answers a
        new `ByteArray` — the same pair `List.reverse` / `List.reversed` are.
        """
        self._value.reverse()
        return none
