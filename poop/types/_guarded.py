from typing import TYPE_CHECKING

from poop.types import mirrors

if TYPE_CHECKING:
    from collections.abc import Callable


def guarded[**P, R](block: Callable[P, R]) -> Callable[P, R]:
    """`block`, with a `StopIteration` it raises reported instead of obeyed.

    CPython's C iterators read a `StopIteration` from the function they call
    as the end of their input, so a `map` or a `takewhile` whose block ran off
    an iterator would stop early and answer a quietly short result.
    """

    def call(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return block(*args, **kwargs)
        except StopIteration:
            raise mirrors.RuntimeError(
                "a block ran off the end of an iterator — ask #has_next before #next"
            ) from None

    return call
