from typing import TYPE_CHECKING, cast, final

from poop.types._iterator_base import _IteratorBase
from poop.types._sentinel import UNPEEKED
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Iterator


@final
class ProgramIterator(_IteratorBase[Object], name="iterator"):
    """What `iter` answers for a program's class that is its own iterator.

    Python's `iter(it)` answers `it` itself, and the `for` loop walks it. POOP
    has no `for`: a program walks with `do`, `map` and `filter`, which a
    program's class does not answer, so `iter` hands back this cursor over the
    object instead (`doc/adr/0287-a-program-s-protocol-methods-answer-the-messages-python-s-builtins-stand-for.md`).

    Held as it is, never through `iter()` again: CPython takes any object with
    `__next__` as an iterator, so one whose class declares no `__iter__` is
    still walked.
    """

    __slots__ = ()

    def __init__(self, walk: Iterator[object]) -> None:
        self._iter = cast("Iterator[Object]", walk)
        self._peeked = UNPEEKED
