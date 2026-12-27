from typing import TYPE_CHECKING, cast, final

from poop.types._iterator_base import _IteratorBase
from poop.types._sentinel import UNPEEKED
from poop.types._unequal import programs_own
from poop.types.block import _as_block
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types.string import Str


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

    def does_not_understand(self, name: Str) -> object:
        """What the program's own iterator answers beyond walking: `it.reset()`.

        Python hands the object itself over, so its methods and its state are
        read off this cursor too.
        """
        held, raw = self._iter, str(name)
        if raw in getattr(held, "__dict__", ()) or programs_own(type(held), raw):
            return _as_block(getattr(held, raw))
        return super().does_not_understand(name)
