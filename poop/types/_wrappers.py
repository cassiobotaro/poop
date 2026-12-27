import weakref
from typing import TYPE_CHECKING, Any, ClassVar

if TYPE_CHECKING:
    from collections.abc import Callable


class Wrappers[W]:
    """The POOP object standing for each native one, the same one while held.

    A program that reads an object twice, `m.re` or `root.at(0)`, gets one
    object in Python, and compares it with `is_identical`. Keyed by identity:
    the wrapper holds its native, so the id is not reused while the entry
    lives.
    """

    __slots__ = ("_held",)

    # Every table, for a copy to stand for its native object where the object
    # copied stands for its own.
    _tables: ClassVar[list[Wrappers[Any]]] = []

    def __init__(self) -> None:
        self._tables.append(self)
        self._held: weakref.WeakValueDictionary[int, W] = weakref.WeakValueDictionary()

    def of(self, native: object, build: Callable[[], W]) -> W:
        wrapper = self._held.get(id(native))
        # `setdefault`: two threads may both have found nothing.
        return (
            self._held.setdefault(id(native), build()) if wrapper is None else wrapper
        )

    @classmethod
    def copied(
        cls, wrapper: object, native: object, copy: object, twin: object
    ) -> None:
        """Let `twin` stand for `copy`, where `wrapper` stands for `native`."""
        for table in cls._tables:
            if table._held.get(id(native)) is wrapper:
                table.keep(copy, twin)

    def keep(self, native: object, wrapper: W) -> None:
        self._held[id(native)] = wrapper
