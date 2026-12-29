from typing import TYPE_CHECKING, Any, Self, cast, final

from poop.types import mirrors
from poop.types._iterator_base import _IteratorBase
from poop.types._sentinel import UNPEEKED
from poop.types.none import none
lazy from poop.types.error import held_by

if TYPE_CHECKING:
    from collections.abc import Generator as _Raw

    from poop.types.none import NoneClass
    from poop.types.object import Object


@final
class Generator(_IteratorBase["Object"], name="generator"):
    """What a method or a block with `yield` in it answers.

    Holds CPython's generator, so `next`, `has_next` and every collection
    message walk it as they walk any iterator, and adds the generator's own
    messages, `send`, `throw` and `close`
    (`doc/adr/0264-a-generator-is-an-iterator-answering-send-throw-and-close.md`).
    """

    __slots__ = (
        "__weakref__",
        "_returned",
    )

    @classmethod
    def _of(cls, raw: _Raw[Object, Any, object]) -> Self:
        generator = cls(raw)
        generator._returned = None
        return generator

    def _pull(self) -> Object:
        try:
            return super()._pull()
        except StopIteration as stop:
            # Kept for the `StopIteration` the walk reports, which is where
            # Python hands a generator's `return` value.
            self._returned = stop.value
            raise

    def _exhausted(self) -> Exception:
        returned, self._returned = self._returned, None
        # A method's body ends answering `none`, which is Python's `None`.
        if returned is None or returned is none:
            return super()._exhausted()
        return mirrors.StopIteration(returned)

    def _raw(self) -> _Raw[Object, Any, object]:
        return cast("_Raw[Object, Any, object]", self._iter)

    def _refuse_parked(self, selector: str) -> None:
        # `has_next` already ran the body to its next `yield`; a value sent now
        # would land after that one, which Python's generator never does.
        if self._peeked is not UNPEEKED:
            raise mirrors.ValueError(
                f"generator holds a value #has_next looked ahead to — send #next "
                f"for it before #{selector}"
            )

    def send(self, value: Object) -> Object:
        self._refuse_parked("send")
        try:
            # A program's `none` is Python's `None`, which a generator that has
            # not started yet is the only value it accepts.
            return self._raw().send(None if value is none else value)
        except StopIteration as stop:
            self._returned = stop.value
            raise self._exhausted() from None

    def throw(self, error: BaseException) -> Object:
        self._refuse_parked("throw")
        # A POOP body cannot catch what is thrown at its `yield` — a `Try`'s
        # block is a function of its own — so the error comes back out.
        return self._raw().throw(cast("BaseException", held_by(error)))

    def close(self) -> NoneClass:
        self._peeked = UNPEEKED
        self._raw().close()
        return none


def received(value: object) -> object:
    """What a `yield` expression answers: the value sent, `none` for `next`.

    CPython resumes a generator that `next` drove with `None`, and the
    program reads it as `none`.
    """
    return none if value is None else value
