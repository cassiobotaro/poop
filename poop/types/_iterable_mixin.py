import builtins
import operator
from functools import reduce as functools_reduce
from itertools import chain
from typing import TYPE_CHECKING, Any, overload

from poop.types import mirrors
from poop.types._argument import Key, a_block, a_key
from poop.types._minmax import _minmax
from poop.types._mixin import _Mixin
from poop.types._mutated import iterating, reword_if_native
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean, false, true
from poop.types.int import Int
from poop.types.none import none

# circular: _bridge imports list, tuple and the rest, which import _iterable_mixin
lazy from poop.types._bridge import to_poop

# circular: collection_iterator imports _iterable_mixin
lazy from poop.types.collection_iterator import CollectionIterator

# circular: complex and float import object
lazy from poop.types.complex import Complex
lazy from poop.types.decimal_ import Decimal

# circular: enumerate imports _iterable_mixin
lazy from poop.types.enumerate import Enumerate

# circular: filter imports _iterable_mixin
lazy from poop.types.filter import Filter
lazy from poop.types.float import Float
lazy from poop.types.fraction import Fraction

# `no_sorted` forbids `sorted(col)` and names `col.sorted()`, so every
# collection answers it: `{2, 1}.sorted()` is the ordinary way to look at
# an unordered collection in order. A `List`, as CPython's `sorted` always
# answers a `list` whatever it was handed; `Tuple` overrides to keep its
# own type, which can hold an order.
# circular: list imports _iterable_mixin
lazy from poop.types.list import List

# circular: map imports _iterable_mixin
lazy from poop.types.map import Map

# circular: zip imports _iterable_mixin
lazy from poop.types.zip import Zip

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator

    from poop.types._iterator_base import _IteratorBase
    from poop.types.none import NoneClass
    from poop.types.object import Object


def _numbers(items: Iterator[Any], rest: list[Any]) -> Iterator[complex]:
    """The numbers `builtins.sum` adds itself, off the front of `items`.

    A program's subclass of one may write its own `+`, so it is not among them.
    The element that ends them goes to `rest`. Once a float or a complex is in
    the total, any `Int` is added by its value, a subclass's included.
    """
    inexact = False
    for item in items:
        kind = type(item)
        if kind is Int or (inexact and isinstance(item, Int)):
            yield item._value
        elif kind in (Float, Complex):
            inexact = True
            yield item._value
        elif isinstance(item, Boolean):
            yield bool(item)
        else:
            rest.append(item)
            return


def _sorted[T](iterable: Iterable[T], key: Key[T], reverse: object) -> list[T]:
    """`sorted(iterable, key, reverse)`, for `List` and `Tuple`.

    Each answers its own type, so they cannot inherit a single message.
    """
    return builtins.sorted(iterable, **_sorting(key, reverse, "sorted"))


def _sorting[T](key: Key[T], reverse: object, selector: str) -> dict[str, Any]:
    """The keywords of `sorted` and `list.sort`, for the message `selector`.

    Passing `key=None` explicitly would work at runtime but matches no
    `sorted` overload, so the kwarg is omitted when there is no key.

    Absent is `_is_absent`, the same test every other optional argument in the
    language uses: POOP's `None` is a `NoneClass` instance, so an `is None`
    test would let it through as a comparison block and `xs.sorted(key=None)`
    would fail with `'NoneType' object is not callable`.
    """
    # Gradual on purpose: typeshed's key-less `sorted` demands elements it can
    # prove comparable, and POOP's are compared when the sort runs — a
    # refusal there is reworded by `poop_message`, not ruled out here.
    kwargs: dict[str, Any] = {"reverse": bool(reverse)}
    if not _is_absent(key):
        # The one place every `sorted`/`sort` key passes through, as `_minmax`
        # is for `min`/`max`. Unchecked, a non-block reaches CPython's sort and
        # fails with `'int' object is not callable`.
        kwargs["key"] = a_key(key, selector)
    return kwargs


class _IterableMixin[T: Object](_Mixin):
    """The collection protocol, generic over the element it yields.

    Each concrete receiver names its element — `Str` yields `Str`, `Bytes`
    and `Range` yield `Int`, the sequences, sets and mappings yield `Object`
    — so a block parameter is a function over that element and `find`
    answers one of them, rather than a function from nothing to nothing.
    """

    __slots__ = ()  # empty, as `_Mixin` says every mixin's must be

    def __iter__(self) -> Iterator[T]:
        """Supplied by each collection; the mixin only consumes it."""
        raise NotImplementedError

    def _iter_items(self) -> Iterator[T]:
        return iter(self)

    def _walked(self) -> Iterator[T]:
        """The receiver's elements, with a change made while they are walked reworded.

        CPython's `dictionary changed size during iteration` names a `for`
        loop the program did not write, and a word POOP does not use for a
        `dict`. Only taking the next element is guarded: a block's own
        error, raised between two elements, reaches the caller as raised,
        and a `StopIteration` the block raises is not taken for the end.
        """
        items = self._iter_items()
        while True:
            try:
                item = next(items)
            except StopIteration:
                return
            except RuntimeError as exc:
                raise reword_if_native(exc, iterating(self)) from None
            yield item

    def iter(self) -> _IteratorBase[Any]:
        """An iterator over the elements, for a collection with no type of its own."""
        return CollectionIterator(self)

    def do(self, block: Callable[[T], object] | MISSING = MISSING) -> NoneClass:
        block = a_block(block, "do")
        # A plain loop, here and in `find`, `all` and `any`: a native
        # consumer (`map` drained into a `deque`, a generator expression)
        # reads a `StopIteration` the block raises as the collection
        # running out
        # (`doc/adr/0082-a-block-s-stopiteration-leaves-an-eager-message-as-itself.md`).
        for item in self._walked():
            block(item)
        return none

    def map[R: Object](self, block: Callable[[T], R] | MISSING = MISSING) -> Map[T, R]:
        # Eagerly, though the view is lazy: a `Map` built over a non-block
        # would fail later, somewhere else entirely — or never, if the view is
        # never walked.
        return Map(self, a_block(block, "map"))

    def filter(self, block: Callable[[T], object] | MISSING = MISSING) -> Filter[T]:
        return Filter(self, a_block(block, "filter"))

    def filter_false(
        self, block: Callable[[T], object] | MISSING = MISSING
    ) -> Filter[T]:
        block = a_block(block, "filter_false")
        return Filter(self, lambda x: not bool(block(x)))

    @overload
    def find(
        self, block: Callable[[T], object] | MISSING = MISSING
    ) -> T | NoneClass: ...
    @overload
    def find[D](
        self, block: Callable[[T], object] | MISSING = MISSING, *, default: D
    ) -> T | D: ...
    def find[D](
        self,
        block: Callable[[T], object] | MISSING = MISSING,
        *extra: object,
        default: D | MISSING = MISSING,
    ) -> T | D | NoneClass:
        # Smalltalk's `detect:ifNone:`, in the shape `next`, `min` and `max`
        # already take: without a default a miss and a match that *is* `none`
        # are the same answer. Keyword-only, as theirs is; a second
        # positional argument is refused by name rather than read as the
        # block's wrong arity.
        if extra:
            raise mirrors.TypeError(
                "#find takes a block and an optional default= — "
                "write .find(lambda item: …, default=…)"
            )
        block = a_block(block, "find")
        # A loop, not `next` over a generator expression: see `do`.
        for item in self._walked():
            if block(item):
                return item
        return none if default is MISSING else default

    def reduce[R](
        self,
        init: R | MISSING = MISSING,
        block: Callable[[R, T], R] | MISSING = MISSING,
    ) -> R:
        if init is MISSING:
            # Named separately: `#reduce expects a block, got nothing` would be
            # true and unhelpful for `xs.reduce()`, where the initial value is
            # what is missing first.
            raise mirrors.TypeError(
                "#reduce expects an initial value and a block, got nothing — "
                "write .reduce(start, lambda a, b: …)"
            )
        if block is MISSING and callable(init):
            # `xs.reduce(lambda a, b: …)`, written as `functools.reduce` and
            # Smalltalk's `fold:` read: the block landed in the start slot, and
            # `a_block`'s `got nothing` would ask for the code that just failed.
            raise mirrors.TypeError(
                "#reduce takes a start value first, then the block — "
                "write .reduce(start, lambda a, b: …)"
            )
        block = a_block(block, "reduce", param="a, b")
        return functools_reduce(block, self._walked(), init)

    def sum(self, start: Object | MISSING = MISSING) -> Object:
        items = self._iter_items()
        if start is MISSING:
            # The first element, not `Int(0)`, when it is no number: a
            # collection of `Str`s or `List`s sums without a start that matches
            # its kind. A number is added to the 0 Python starts from, so
            # `[True].sum()` is `1`.
            first = next(items, MISSING)
            if first is MISSING:
                return Int(0)
            if isinstance(first, (Int, Boolean, Float, Complex, Decimal, Fraction)):
                start, items = Int(0), chain((first,), items)
            else:
                start = first
        if type(start) in (Int, Float, Complex):
            # Numbers are `builtins.sum`'s to add: it carries the rounding
            # error of floats and complexes along, so `[0.1, 0.2, 0.3].sum()`
            # is `0.6`. The first element it does not add that way ends its
            # part for good, as it does in CPython's loop.
            rest: list[Object] = []
            native: Any = _faithful(start)
            start = to_poop(builtins.sum(_numbers(items, rest), native))
            items = chain(rest, items)
        # Gradual on purpose, as `_sorted`'s kwargs are: the running total is
        # whatever the elements' own `+` answers, and `Object` declares no `+`
        # for a checker to follow.
        total: Any = start
        # The binary `+`, never `+=`: an in-place add on a `List` extends it,
        # so `[a, b].sum()` would answer `a` itself, holding `b`'s elements,
        # and `xs.sum(acc)` would grow `acc`. `builtins.sum` adds with
        # `PyNumber_Add` and leaves its operands alone; so does this.
        # Bound to `Any` as `total` is: returned directly, the `Object` this
        # method answers is what a checker solves `reduce` for, and
        # `operator.add` has no overload over a type that declares no `+`.
        result: Any = functools_reduce(operator.add, items, total)
        return result

    # `min` and `max` are each an overload pair: without a default they
    # answer an element, with one they answer an element or it. One
    # signature saying `default: D | MISSING = MISSING` answers `T | D` for
    # both, and ty leaves `D` unsolved when nothing was passed.
    @overload
    def min(self, *, key: Key[T] = None) -> T: ...
    @overload
    def min[D](self, *, key: Key[T] = None, default: D) -> T | D: ...
    def min[D](self, *, key: Key[T] = None, default: D | MISSING = MISSING) -> T | D:
        # Keyword-only, as CPython spells `min(iterable, *, key, default)` and
        # as the scalar rungs take them: positionally a block is
        # indistinguishable from a value, and `xs.min(0)` — the plain reading
        # of "the smallest, or 0 if empty" — would hand `0` to the key slot.
        return _minmax(builtins.min, "#min", self._walked(), key, default)

    @overload
    def max(self, *, key: Key[T] = None) -> T: ...
    @overload
    def max[D](self, *, key: Key[T] = None, default: D) -> T | D: ...
    def max[D](self, *, key: Key[T] = None, default: D | MISSING = MISSING) -> T | D:
        return _minmax(builtins.max, "#max", self._walked(), key, default)

    def sorted(self, *, key: Key[T] = None, reverse: Boolean = false) -> List:
        return List(*_sorted(self._iter_items(), key, reverse))

    def all(self, block: Callable[[T], object] | MISSING = MISSING) -> Boolean:
        block = a_block(block, "all")
        # A loop, not `builtins.all` over `map`: see `do`.
        for item in self._walked():
            if not block(item):
                return false
        return true

    def any(self, block: Callable[[T], object] | MISSING = MISSING) -> Boolean:
        block = a_block(block, "any")
        # A loop, not `builtins.any` over `map`: see `do`.
        for item in self._walked():
            if block(item):
                return true
        return false

    def enumerate(self, start: Int | NoneClass | None = None) -> Enumerate:
        return Enumerate(self, start)

    def zip(self, *others: Object, strict: Boolean | NoneClass | None = None) -> Zip:
        return Zip(self, *others, strict=strict)
