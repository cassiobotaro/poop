import builtins
import operator
from contextlib import contextmanager
from functools import reduce as functools_reduce
from typing import TYPE_CHECKING, Any, overload

from poop.types import mirrors
from poop.types._argument import Key, a_block, a_key
from poop.types._minmax import _minmax
from poop.types._mixin import _Mixin
from poop.types._mutated import iterating, reword_if_native
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.boolean import false, true
from poop.types.int import Int
from poop.types.none import none

# circular: enumerate imports _iterable_mixin
lazy from poop.types.enumerate import Enumerate

# circular: filter imports _iterable_mixin
lazy from poop.types.filter import Filter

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
    from collections.abc import Callable, Generator, Iterable, Iterator

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.object import Object


def _sorted[T](
    iterable: Iterable[T],
    key: Key[T],
    reverse: object,
    selector: str = "sorted",
) -> list[T]:
    """Assemble the optional `key` kwarg and call `sorted`.

    Shared by List (`sorted` and the in-place `sort`) and Tuple, which each
    answer their own type and so cannot inherit a single message. Passing
    `key=None` explicitly would work at runtime but matches no `sorted`
    overload, so the kwarg is omitted when there is no key.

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
    return builtins.sorted(iterable, **kwargs)


@contextmanager
def _walking(receiver: object) -> Generator[None]:
    """Reword a mutation of `receiver` made while a message walks it.

    CPython's `dictionary changed size during iteration` names a `for` loop
    the program did not write, and a word POOP does not use for a `dict`. One
    `with` for every message that walks but `do`, which keeps the same
    rewording inline: a block's own `RuntimeError` is POOP's and passes
    through `reword_if_native` untouched, and its `StopIteration` is not a
    `RuntimeError` at all.
    """
    try:
        yield
    except RuntimeError as exc:
        raise reword_if_native(exc, iterating(receiver)) from None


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

    def do(self, block: Callable[[T], object] | MISSING = MISSING) -> NoneClass:
        block = a_block(block, "do")
        # A mutation mid-iteration is reworded here: CPython's `dictionary
        # changed size during iteration` names a `for` loop the program did
        # not write, and a word POOP does not use for a `dict`.
        try:
            # A plain loop, here and in `find`, `all` and `any`: a native
            # consumer (`map` drained into a `deque`, a generator expression)
            # reads a `StopIteration` the block raises as the collection
            # running out
            # (`doc/adr/0082-a-block-s-stopiteration-leaves-an-eager-message-as-itself.md`).
            for item in self._iter_items():
                block(item)
        except RuntimeError as exc:
            raise reword_if_native(exc, iterating(self)) from None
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
        with _walking(self):
            for item in self._iter_items():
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
        with _walking(self):
            return functools_reduce(block, self._iter_items(), init)

    def sum(self, start: Object | MISSING = MISSING) -> Object:
        items = self._iter_items()
        # The first element, not `Int(0)`, when there is one: a collection
        # of `Str`s or `List`s sums without a start that matches its kind.
        # Gradual on purpose, as `_sorted`'s kwargs are: the running total is
        # whatever the elements' own `+` answers — an `Int` beside a `Float`
        # is a `Float` — and `Object` declares no `+` for a checker to
        # follow, so the sum is added up the way `builtins.sum` adds.
        total: Any = next(items, Int(0)) if start is MISSING else start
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
        with _walking(self):
            return _minmax(builtins.min, "#min", self._iter_items(), key, default)

    @overload
    def max(self, *, key: Key[T] = None) -> T: ...
    @overload
    def max[D](self, *, key: Key[T] = None, default: D) -> T | D: ...
    def max[D](self, *, key: Key[T] = None, default: D | MISSING = MISSING) -> T | D:
        with _walking(self):
            return _minmax(builtins.max, "#max", self._iter_items(), key, default)

    def sorted(self, *, key: Key[T] = None, reverse: Boolean = false) -> List:
        return List(*_sorted(self._iter_items(), key, reverse))

    def all(self, block: Callable[[T], object] | MISSING = MISSING) -> Boolean:
        block = a_block(block, "all")
        # A loop, not `builtins.all` over `map`: see `do`.
        with _walking(self):
            for item in self._iter_items():
                if not block(item):
                    return false
        return true

    def any(self, block: Callable[[T], object] | MISSING = MISSING) -> Boolean:
        block = a_block(block, "any")
        # A loop, not `builtins.any` over `map`: see `do`.
        with _walking(self):
            for item in self._iter_items():
                if block(item):
                    return true
        return false

    def enumerate(self, start: Int | NoneClass | None = None) -> Enumerate:
        return Enumerate(self, start)

    def zip(self, *others: Object, strict: Boolean | NoneClass | None = None) -> Zip:
        return Zip(self, *others, strict=strict)
