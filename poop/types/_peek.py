"""One-element lookahead, so exhaustion is a question rather than an exception.

POOP's own iterator example teaches the cursor protocol — `has_next` / `next`,
driven by `while_true`:

    (lambda: cursor.has_next()).while_true(lambda: cursor.next().print())

and every built-in iterator answers it, so `[1, 2].iter()` is a `cursor` like any
other (`doc/adr/0030-every-iterator-answers-has-next-by-buffering-one-element.md`).
The alternatives are both unsatisfying: `next(default)` conflates an exhausted
iterator with one answering `none`, and a `Try` is a heavy spelling for "am I
done?".

**The cost is real and was chosen, not discovered.** A one-shot Python iterator
cannot be peeked, so `has_next` means buffering one element — and for `Map` and
`Filter` that pulls the user's block one step ahead of where it runs, which is
observable whenever the block prints or mutates. The buffer is filled *only* by
`has_next`: a program that never asks is unaffected, and one that does has
opted into the lookahead. The alternative — `has_next` only on the iterators
that can answer it structurally (`ListIterator`, `RangeIterator`, `StrIterator`)
— leaves a protocol half the iterators answer, which is the opposite of having
one.
"""

from typing import TYPE_CHECKING, ClassVar, overload

from poop.types import mirrors
from poop.types._mixin import _Mixin
from poop.types._mutated import reword_if_native
from poop.types._sentinel import MISSING, UNPEEKED
from poop.types.boolean import false, true

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types.boolean import Boolean
    from poop.types.object import Object


class _PeekMixin[T: Object](_Mixin):
    """`has_next` / `next` over an iterator that can be looked ahead by one.

    Generic over the element the iterator yields, which is also what the
    buffer holds: a concrete iterator hands `_materialize` an iterator of
    its own element, wrapping on the way in where the raw one differs — the
    dict item iterators, whose raw iterator yields `(k, v)` pairs.
    """

    __slots__ = ("_peeked",)
    _peeked: T | UNPEEKED

    # What the mutation refusal calls the collection being walked. `_mutated`
    # exists so that refusal names its receiver (`dict changed while it was
    # being iterated`), and the cursor names it too, so `d.do(...)` and
    # `d.iter().next()` report the same fact in one vocabulary.
    # `_IteratorBase` derives this from the CPython iterator
    # name each concrete iterator already declares; the lazy views (`Map`,
    # `Filter`, `Zip`, `Enumerate`) say "the collection", which is honest: the
    # mutated collection is the one behind them, and they cannot name it.
    _iterating: ClassVar[str] = "the collection"

    def _materialize(self) -> Iterator[T]:
        """The underlying Python iterator. Supplied by the concrete class."""
        raise NotImplementedError

    def _exhausted(self) -> Exception:
        stop = mirrors.StopIteration(
            f"{type(self).__name__} is exhausted — "
            "send #next with a default, or ask #has_next"
        )
        # Python's exhausted iterator carries no value; the sentence is the
        # message, not what the walk answered.
        vars(StopIteration)["value"].__set__(stop, None)
        return stop

    def _pull(self) -> T:
        """The next element, with CPython's mutation sentence reworded.

        The one place `has_next`, `next` and `__next__` pull from. CPython
        answers a dict mutated mid-walk with `dictionary changed size during
        iteration` — a word POOP does not use for a `dict`, describing a `for` loop the
        program did not write. POOP's own RuntimeErrors pass through
        untouched; `StopIteration` is not one, and reaches each caller.
        """
        try:
            return next(self._materialize())
        except RuntimeError as exc:
            raise reword_if_native(exc, self._iterating) from None

    def has_next(self) -> Boolean:
        if self._peeked is UNPEEKED:
            try:
                self._peeked = self._pull()
            except StopIteration:
                return false
        return true

    def _buffered(self) -> T | UNPEEKED:
        """What `has_next` parked, if anything — and the buffer emptied either way."""
        value, self._peeked = self._peeked, UNPEEKED
        return value

    @overload
    def next(self) -> T: ...
    @overload
    def next[D](self, default: D) -> T | D: ...
    def next[D](self, default: D | MISSING = MISSING) -> T | D:
        buffered = self._buffered()
        if buffered is not UNPEEKED:
            return buffered
        try:
            return self._pull()
        except StopIteration:
            if default is not MISSING:
                return default
            # Still a mirrored StopIteration — it is in `_HIERARCHY` precisely
            # so a Try can catch it — but with a sentence. The native carries
            # no message at all, so the error would print as a bare class name:
            # a word naming the CPython protocol that drives `for`, the loop
            # POOP forbids, with nothing to say what went wrong.
            raise self._exhausted() from None

    def __next__(self) -> T:
        # Every iteration path goes through the buffer, or a peeked element
        # would be skipped by the `do`/`map`/`filter` that came after the ask.
        buffered = self._buffered()
        if buffered is not UNPEEKED:
            return buffered
        return self._pull()
