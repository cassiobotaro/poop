from typing import TYPE_CHECKING, Self

if TYPE_CHECKING:
    from collections.abc import Callable


class Steps[T]:
    """An iterator that asks `step` for each element, until it raises `StopIteration`.

    What stands behind a mirror of an iterator CPython writes in C, where a
    generator would answer differently: threads may share this one (a
    generator refuses the second with `generator already executing`), and an
    element that failed does not end it, so the next one can still be asked.
    """

    __slots__ = ("_step",)

    def __init__(self, step: Callable[[], T]) -> None:
        self._step = step

    def __iter__(self) -> Self:
        return self

    def __next__(self) -> T:
        return self._step()
