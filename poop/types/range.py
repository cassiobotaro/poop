import operator
from operator import index as _index
from typing import TYPE_CHECKING

from poop.types import mirrors
from poop.types._at import at_index, count_of, no_element_equal_to
from poop.types._iterable_mixin import _IterableMixin
from poop.types._raised import reraise_programs_own
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent, _searched
from poop.types.boolean import to_boolean
from poop.types.int import Int
from poop.types.object import Object
from poop.types.range_iterator import RangeIterator
from poop.types.slice import _resolve_py_slice

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types._index import Index
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.slice import Slice


class Range(_IterableMixin[Int], Object, name="range"):
    __slots__ = ("_start", "_step", "_stop")

    def __init__(
        self,
        start: Index,
        stop: Index,
        step: Index | NoneClass | None = None,
    ) -> None:
        # `_index` rather than `._value`: it takes the whole index rung of the
        # tower (`range(True, 5)` is `range(1, 5)` in CPython) and answers
        # CPython's own TypeError for anything else, where reading the slot
        # would leak `#_value`.
        first, last = _index(start), _index(stop)
        sign = 1 if first <= last else -1
        raw_step = sign if _is_absent(step) else _index(step)
        if raw_step == 0:
            raise mirrors.ValueError("step must not be zero")
        # Normalized to Int, as CPython does: `range(True, 5).start` is `1`,
        # not `True`. (A `slice`, by contrast, keeps what it was given.)
        self._start = Int(first)
        self._stop = Int(last)
        self._step: Int = Int(raw_step)

    def _range(self) -> range:
        start, stop, step = self._start._value, self._stop._value, self._step._value
        sign = 1 if step > 0 else -1
        return range(start, stop + sign, step)

    @staticmethod
    def _from_native(native: range) -> Range:
        """The `Range` over `native`, `_range`'s inverse.

        A native `range` excludes its stop and a `Range` includes it, so the
        stop is shifted back one step's sign to round-trip through
        `__init__`'s inclusive convention.
        """
        sign = 1 if native.step > 0 else -1
        return Range(Int(native.start), Int(native.stop - sign), Int(native.step))

    def __iter__(self) -> Iterator[Int]:
        return map(Int, self._range())

    def iter(self) -> RangeIterator:
        return RangeIterator(self)

    def slice(
        self,
        start_or_slice: Index | Slice | NoneClass | None,
        stop: Index | NoneClass | None = None,
        step: Index | NoneClass | None = None,
    ) -> Range:
        py = _resolve_py_slice(start_or_slice, stop, step)
        # A Range answers a Range, as `range(10)[1:3]` answers `range(1, 3)`
        # and as `reversed()` right below does. Wrapping the selected elements
        # in a List instead would allocate one Int per member of the result:
        # `range(1000000000000).slice(0, 3)` is three elements in CPython and
        # would be a materialized trillion here.
        return Range._from_native(self._range()[py])

    # The three searches unwrap through `_searched`, not `_faithful`, and the
    # difference matters. A `Range` holds raw Python ints — it is the only
    # receiver that does — so a searched value is compared by equality against
    # a native `int`, and a `Boolean` carries no `_value` for `_faithful` to
    # read. It would cross intact, `_num_value` has no branch for the raw `int`
    # on the other side, and both directions would decline: `includes(True)`
    # would answer false on a range starting at 1, while `includes(1)` and
    # `True == 1` answer true. `__init__` and `at` route through `_index`,
    # which names both rungs of the tower.
    # `Object`, not `Int`, on all three — the same parameter `List` and `Tuple`
    # declare. A search answers for whatever it is handed (`false`, `0`, or a
    # refusal naming the value), so `Int` does not describe what these accept,
    # and it excludes the other rung of the index tower that `_searched` folds.
    def includes(self, item: Object) -> Boolean:
        # A foreign value (List, Set, …) reaches `range.__contains__` whole
        # and is answered by its equality scan, as in Python, instead of
        # leaking the internal `_value` name through dispatch.
        return to_boolean(_searched(item) in self._range())

    # `count` and `index` take the native's own two paths, as `range_count`
    # and `range_index` do in CPython: an `int` needle is answered by
    # arithmetic, and any other kind — a `Float`, which `range(3).count(2.0)`
    # finds, or a foreign value, which it does not — by the equality scan
    # `operator.countOf` / `operator.indexOf` spell. typeshed types the two
    # methods over `int` alone, which is the arithmetic half.
    def count(self, value: Object) -> Int:
        needle = _searched(value)
        if isinstance(needle, int):
            return Int(self._range().count(needle))
        return Int(operator.countOf(self._range(), needle))

    def index(self, value: Object) -> Int:
        # `self`, not `self._range()`, as the receiver: the name in the message
        # is the one the reader wrote, which is why `at` passes the POOP Range
        # too. CPython answers `range.index(x): x not in range` — the method
        # as a call, with a placeholder where the value belongs.
        needle = _searched(value)
        try:
            if isinstance(needle, int):
                return Int(self._range().index(needle))
            return Int(operator.indexOf(self._range(), needle))
        except ValueError as exc:
            reraise_programs_own(exc)
            raise no_element_equal_to(self, value) from None

    @property
    def start(self) -> Int:
        return self._start

    @property
    def stop(self) -> Int:
        """The exclusive bound CPython answers — `range(3).stop` is `3`.

        Not the `_stop` slot. The inclusive upper bound is how a `Range` stores
        a sequence (`__eq__` calls it "an internal encoding" for the same
        reason), and `_range()` is the one place that encoding is undone.
        Answering the slot would publish it: `range(3).stop` would say `2`,
        while `Slice.stop` — handed its bound rather than encoding one — says
        what Python says, and one selector would have two meanings.
        """
        return Int(self._range().stop)

    @property
    def step(self) -> Int:
        return self._step

    def at(self, index: Index) -> Int:
        return Int(at_index(self._range(), index, self))

    def reversed(self) -> Range:
        # Reverse the materialized forward sequence and re-encode it as a
        # POOP Range. POOP ranges use an inclusive upper bound (`_range`
        # adds `sign` to stop), so the forward sequence's last element is
        # not necessarily `_stop`: Range(0, 10, 3) yields [0, 3, 6, 9], so
        # seeding the reversed range from `_stop` (10) would produce the
        # non-members [10, 7, 4, 1]. Slice-reverse gives the correct,
        # empty-safe sequence.
        return Range._from_native(self._range()[::-1])

    def len(self) -> Int:
        # `count_of`, not `len`: an `Int` holds the length of a range of any
        # size, where `len` answers a C integer and fails past `sys.maxsize`.
        return Int(count_of(self._range()))

    # The protocol slots every other collection wires. Without a truth of
    # its own the `Object` default holds and `range(0)` is truthy —
    # `range(0).not_()` would answer `False` and `assert_` pass on it — where
    # `[]`, `""`, `set()` and `b""` all read as empty. `__bool__` and not
    # `__len__` alone: CPython reads a truth off `__len__` when there is no
    # `__bool__`, and that fails for a range past `sys.maxsize`, where the
    # native range answers its own truth at any size. `__contains__` is what
    # CPython's `in` reads and what `includes` answers, folding a `Boolean` as
    # the searches above do.
    def __bool__(self) -> bool:
        return bool(self._range())

    # CPython's slot, answering a C integer: it raises past `sys.maxsize`, as
    # `len(range(10**30))` does. The message above is how a program asks.
    def __len__(self) -> int:
        return len(self._range())

    def __contains__(self, item: object) -> bool:
        return _searched(item) in self._range()

    def __eq__(self, other: object) -> Boolean:
        # Mirror Python's `range` value equality: two ranges are equal when
        # they produce the same sequence. POOP's inclusive upper bound is an
        # internal encoding, so compare the materialized native ranges rather
        # than the raw `_start`/`_stop`/`_step` fields (e.g. Range(0, 4, 2)
        # and Range(0, 5, 2) both yield [0, 2, 4] and must compare equal).
        if isinstance(other, Range):
            return to_boolean(self._range() == other._range())
        return unequal(other)

    def __hash__(self) -> int:
        # Equal ranges must hash equally; defer to the native range's hash,
        # which is consistent with its value-equality semantics.
        return hash(self._range())

    def __str__(self) -> str:
        # Through the materialized range, like `stop()`: printing the raw slots
        # would show `range(0, 2)` for `range(3)` — a spelling that, read back as
        # POOP source, is a *different* sequence. A displayed range has to be
        # the range it describes, and that is the exclusive form.
        native = self._range()
        if native.step == 1:
            return f"range({native.start}, {native.stop})"
        return f"range({native.start}, {native.stop}, {native.step})"
