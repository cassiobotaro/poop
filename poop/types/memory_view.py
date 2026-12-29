from typing import TYPE_CHECKING, Any, ClassVar, Literal, cast

from poop.types import mirrors
from poop.types._argument import _opt_stop, a_bound, an_int, text_like
from poop.types._at import at_index, indexing, no_element_equal_to
from poop.types._bytes_like import hex_of
from poop.types._iterable_mixin import _IterableMixin
from poop.types._raised import reraise_programs_own
from poop.types._unwrap import _is_absent, _searched
from poop.types._value_eq import _ValueEqMixin
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.int import Int
from poop.types.list import List
from poop.types.memory_view_iterator import MemoryViewIterator
from poop.types.object import Object
from poop.types.slice import _resolve_py_slice
lazy from poop.types._bridge import to_poop, to_python

# circular: both import what this module does
lazy from poop.types.array_ import Array

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types._index import Index
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.slice import Slice
    from poop.types.string import Str


def _element(raw: object) -> Any:  # noqa: ANN401 — an int, or what an `Array` holds
    return Int(raw) if type(raw) is int else to_poop(raw)


class MemoryView(_ValueEqMixin, _IterableMixin[Int], Object, name="memoryview"):
    __slots__ = (
        "__weakref__",
        "_value",
    )
    _eq_attr: ClassVar[str] = "_value"
    # CPython compares memoryview equal by value to bytes/bytearray (and
    # other memoryviews): `memoryview(b"abc") == b"abc"` is True. Share the
    # "bytes" group so the same holds in POOP.
    _eq_group: ClassVar[str | None] = "bytes"

    def __init__(self, value: memoryview | MemoryView) -> None:
        self._value = value._value if isinstance(value, MemoryView) else value

    def _eq_comparable(self, other: object) -> bool:
        return super()._eq_comparable(other) or isinstance(other, Array)

    def __hash__(self) -> int:
        # Mirror CPython: a memoryview is hashable iff it is read-only and of
        # byte format, and then hashes equal to the underlying bytes. Keeping
        # this in sync with the "bytes" eq group preserves the eq/hash
        # invariant against Bytes.
        return hash(self._value)

    def hash(self) -> Int:
        """`Object.hash`, with the one reason CPython words differently.

        The other unhashable receivers answer `unhashable type: 'list'`, which
        `cannot_be_hashed` rewords. A writable memoryview answers `cannot hash
        writable memoryview object` — a `ValueError`, not a `TypeError`, so that
        rewrite never sees it, and the only sentence in the language that says
        *object* where POOP says receiver. "Writable" is a buffer-protocol word
        that POOP keeps out deliberately (ADR 50,
        `doc/adr/0050-memoryview-is-a-one-dimensional-byte-view-that-answers-index-and-count.md`),
        so the reason is given in terms of what the reader wrote instead.
        """
        try:
            return super().hash()
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrors.TypeError(
                "a memoryview over a bytearray cannot be hashed — "
                "the bytes behind it can still change"
            ) from None

    def len(self) -> Int:
        return Int(len(self._value))

    def __len__(self) -> int:
        return len(self._value)

    def at(self, index: Index) -> Object:
        return _element(at_index(self._value, index, self))

    def at_put(self, index: Index, byte: Int) -> MemoryView:
        """Writes through to the `bytearray` behind the view."""
        if self._value.readonly:
            raise mirrors.TypeError(
                "this memoryview cannot be written through — "
                "the bytes behind it cannot change"
            )
        if self._value.format != "B":
            self._put(index, byte)
            return self
        raw = an_int(byte, "at_put", "byte")
        if not 0 <= raw < 256:
            raise mirrors.ValueError("byte must be in range(0, 256)")
        with indexing(self, self._value, index, "at_put"):
            self._value[index] = raw
        return self

    def _put(self, index: Index, value: object) -> None:
        """Writes an element of an `Array`, which may be no byte."""
        with indexing(self, self._value, index, "at_put"):
            try:
                self._value[index] = to_python(value)
            except ValueError as exc:
                reraise_programs_own(exc)
                raise mirrors.ValueError(str(exc)) from None
            except TypeError as exc:
                reraise_programs_own(exc)
                raise mirrors.TypeError(str(exc)) from None

    def slice(
        self,
        start_or_slice: Index | Slice | NoneClass | None,
        stop: Index | NoneClass | None = None,
        step: Index | NoneClass | None = None,
    ) -> MemoryView:
        # `mv[0:2]` is a `memoryview` in CPython and `no_subscript` names
        # `.slice(...)` as the substitute, which every sequence answers.
        return MemoryView(self._value[_resolve_py_slice(start_or_slice, stop, step)])

    def includes(self, byte: Int) -> Boolean:
        # `98 in memoryview(b"ab")` is True in CPython and `no_in` names
        # `col.includes(x)`. Unwrapped through `_searched`, as `Range` does:
        # a foreign argument (List, Set, …) reaches CPython whole and is
        # answered by its equality scan, and a `Boolean` — which carries no
        # `_value` — folds to its int, since a memoryview holds raw ints too:
        # `includes(True)` on `b"\x01"` answers `True`, as every sibling does.
        return to_boolean(_searched(byte) in self._value)

    def __contains__(self, item: object) -> bool:
        return _searched(item) in self._value

    def count(self, byte: Int) -> Int:
        # One argument, as CPython's `memoryview.count` takes — unlike the
        # text wrappers', which carry `start`/`end`.
        return Int(self._value.count(_searched(byte)))

    def index(
        self,
        byte: Int,
        start: Int | NoneClass | None = None,
        stop: Index | NoneClass | None = None,
    ) -> Int:
        # `includes` is the substitute `no_in` names, and a sequence that can be
        # told an element is there can be asked where — `List`, `Tuple`,
        # `Range`, `Bytes` and `ByteArray` all answer both. The failure routes
        # through `no_element_equal_to` for the reason it exists: CPython says
        # `memoryview.index(x): x not found`, the message written as a call with
        # a placeholder where the value the reader passed belongs.
        try:
            return Int(
                self._value.index(
                    _searched(byte),
                    a_bound(start, "index", "start") or 0,
                    _opt_stop(a_bound(stop, "index", "stop"), len(self._value)),
                )
            )
        except ValueError as exc:
            reraise_programs_own(exc)
            raise no_element_equal_to(self, byte) from None

    def hex(
        self,
        sep: Str | Bytes | NoneClass | None = None,
        bytes_per_sep: Int | NoneClass | None = None,
    ) -> Str:
        # The one message that shows the contents: `__str__` summarizes, and
        # `tobytes` copies the whole buffer to show any of it.
        return hex_of(self._value, sep, bytes_per_sep)

    def __iter__(self) -> Iterator[Int]:
        return map(_element, self._value)

    def iter(self) -> MemoryViewIterator:
        return MemoryViewIterator(self)

    def reversed(self) -> MemoryView:
        # `reversed(memoryview(b"ab"))` works in CPython and `no_reversed`
        # bans it — this is the substitute it points at. A `MemoryView`
        # rather than an iterator of `Int`s: every receiver answers its own
        # kind, and the reversed native view is O(1) — it copies nothing.
        return MemoryView(self._value[::-1])

    def tobytes(self, order: Str | NoneClass | None = None) -> Bytes:
        raw = "C" if _is_absent(order) else text_like(order, "tobytes", "a str", (str,))
        return Bytes(self._value.tobytes(cast("Literal['C', 'F', 'A']", raw)))

    def tolist(self) -> List:
        # `memoryview.tolist`: the bytes as a `List` of `Int`, one per byte —
        # what `__iter__` already yields, materialized. The other way to see
        # the contents besides `hex` and `tobytes`, and the one that answers a
        # collection the iterable protocol can keep working on.
        return List(*map(_element, self._value))

    @property
    def readonly(self) -> Boolean:
        # An attribute, as in CPython (ADR 114). `true` over `bytes`, `false`
        # over a `bytearray` — the question `hash` answers in prose when it
        # refuses a view whose bytes can still change.
        return to_boolean(self._value.readonly)

    def __str__(self) -> str:
        # CPython prints `<memory at 0x70cb7ab59240>`: the raw pointer
        # `Object.__hash__` refuses to answer, under a class name (`memory`)
        # that is neither the POOP name nor the cloak — and unstable across
        # runs, so no test could pin it and no example could show it. Printing
        # the bytes themselves would re-materialize an arbitrarily large
        # buffer just to print it, a cost already refused elsewhere, so
        # this summarizes and `hex()` shows the contents on request.
        return f"<memoryview of {self._value.nbytes} bytes>"
