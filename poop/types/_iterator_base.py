from typing import TYPE_CHECKING, Any, ClassVar, Self

from poop.types._iterable_mixin import _IterableMixin
from poop.types._peek import _PeekMixin
from poop.types._sentinel import UNPEEKED
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator


class _IteratorBase[T: Object](_PeekMixin[T], _IterableMixin[T], Object, name="object"):
    """Base for one-shot POOP iterators.

    Wraps a Python iterator. `next()` raises `StopIteration` on exhaustion —
    catch it via `Try(...).except_(StopIteration, handler).run()`.

    Generic over the element type `T`: each concrete iterator declares
    the POOP type it yields (`ListIterator(_IteratorBase[Object])`,
    `StrIterator(_IteratorBase[Str])`, etc.). The `name=` kwarg sets
    the Python-style repr name so a single `__str__` can serve every
    iterator type:

        class ListIterator(_IteratorBase[Object], name="list_iterator"):
            __slots__ = ()
    """

    __slots__ = ("_iter",)

    # Whether `_iter` is a `map` that wraps the elements of a native iterator.
    _wraps_each: ClassVar[bool] = False

    def __init_subclass__(
        cls,
        *,
        name: str | None = None,
        iterating: str | None = None,
        **kwargs: object,
    ) -> None:
        super().__init_subclass__(name=name, **kwargs)
        if name is not None:
            # The collection this walks, for the mutation refusal in
            # `_PeekMixin`: CPython's iterator names carry it in front
            # (`list_iterator`, `dict_keyiterator`, `set_iterator`), so the
            # label follows the name a concrete iterator already declares
            # rather than being a second thing to keep in step. `iterating=`
            # is for the names where the prefix is not the collection's own
            # spelling (`memory_iterator` walks a `memoryview`), and for the
            # lazy views, which cannot name it: "the collection".
            cls._iterating = iterating or name.split("_", 1)[0]

    def __init__(self, iterable: Iterable[T]) -> None:
        self._iter: Iterator[T] = iter(iterable)
        self._peeked = UNPEEKED

    def _materialize(self) -> Iterator[T]:
        return self._iter

    def __iter__(self) -> Iterator[T]:
        # `self`, not the raw iterator: an element parked by `has_next` would
        # otherwise be skipped by whatever iterated next.
        return self

    def __length_hint__(self) -> int:
        # What the native iterator says is left, and the one `has_next` parked.
        native: Any = self._iter
        if self._wraps_each:
            # `map(Int, range(3))`: the map gives no hint, what it reads does.
            native = native.__reduce__()[1][1]
        hint = getattr(type(native), "__length_hint__", None)
        if hint is None:
            return NotImplemented
        return hint(native) + (self._peeked is not UNPEEKED)

    def iter(self) -> Self:
        """The iterator itself, as `iter(it) is it` in Python.

        `_IterableMixin` gives every iterator the collection protocol (ADR 30,
        `doc/adr/0030-every-iterator-answers-has-next-by-buffering-one-element.md`)
        — `do`, `map`, `filter`, `find`, `reduce`, `sum`, `min`, `max`, `all`,
        `any`, `enumerate`, `zip` — and `iter` lives on this shared base so
        every iterator and lazy view answers it, and answers `self`, the mirror
        of `iter(zip(...)) is zip(...)` recorded there. One family gives one
        answer to `no_iter`'s substitute column (`col.iter()`), whichever
        iterator the receiver hands back — and the concrete ones are reached by
        ordinary chaining, since `Dict.reversed()` and the three view
        `reversed()`s all answer one:

            [1, 2].iter().iter()          # the same list_iterator
            d.keys().reversed().iter()    # the same dict_reversekeyiterator
        """
        return self

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"
