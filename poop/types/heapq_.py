"""`Heapq`, the injected class that mirrors Python's `heapq` module.

Built as `Math` is
(`doc/adr/0106-heapq-is-an-injected-class-mirroring-the-heapq-module.md`): its
functions are messages of the class, under `heapq`'s names and with `heapq`'s
parameters. A heap is a POOP `list`, and the native `list` it keeps its
elements in is what `heapq` changes, so the program sees every push and pop
on its own `list`.
"""

import heapq
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_collection, a_key, an_int
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import false
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types._argument import Key
    from poop.types.boolean import Boolean
    from poop.types.int import Int
    from poop.types.none import NoneClass

# Gradual on purpose, as `_sorted`'s kwargs are: typeshed's `heapq` demands
# elements it can prove comparable, and POOP's are compared when the heap runs
# — a refusal there is reworded as `list.sort`'s is, not ruled out here.
_heapq: Any = heapq


def _heap(value: object, selector: str) -> list[Object]:
    """The native `list` behind a POOP `list`, or POOP's refusal.

    CPython answers `heappush() argument 1 must be list, not tuple`, the
    function spelt as a call and Python's word for a class.
    """
    if isinstance(value, List):
        return value._items
    raise mirrors.TypeError(
        f"#{selector} expects a list, got {article(type(value).__name__)}"
    )


def _sent(selector: str, heap: object, *item: object) -> Any:  # noqa: ANN401 — an element, or `None`
    """What `heapq`'s function answers for the heap, which it changes."""
    items = _heap(heap, selector)
    # `heapq` takes a `list` alone, not the view of one an object keeps.
    whole = items if type(items) is list else list(items)
    try:
        return getattr(_heapq, selector)(whole, *item)
    except IndexError as exc:
        # `index out of range` names nothing POOP forbids, so only the class
        # changes, to the mirror `except_(IndexError, …)` catches.
        reraise_programs_own(exc)
        raise mirrors.IndexError(str(exc)) from None
    finally:
        if whole is not items:
            items[:] = whole


def _key(key: object, selector: str) -> Callable[..., object] | None:
    return None if _is_absent(key) else a_key(key, selector)


@final
class Merge(_IteratorBase[Object], name="merge"):
    """What `merge` answers: the merged elements, one at a time.

    Python answers a generator, a word POOP does not use (`no_yield`), so the
    iterator is named after the message that made it, as `map` and `filter`
    are.
    """

    __slots__ = ()


@final
class Heapq(Object, name="Heapq"):
    """Python's `heapq`, as a class: `Heapq.heappush(heap, 3)`.

    Every name in Python 3.15's `heapq.__all__`. `tests/test_types/test_heapq.py`
    holds the class to it, so a function a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Heapq has no instances — send its functions to the class, "
            "as in Heapq.nsmallest(2, [3, 1, 2])"
        )

    # Min-heaps. Each answers `none` or the element it took out, as
    # `heapq`'s functions answer `None` or the element.

    @staticmethod
    def heappush(heap: List, item: Object, /) -> NoneClass:
        _sent("heappush", heap, item)
        return none

    @staticmethod
    def heappop(heap: List, /) -> Object:
        return _sent("heappop", heap)

    @staticmethod
    def heapify(heap: List, /) -> NoneClass:
        _sent("heapify", heap)
        return none

    @staticmethod
    def heapreplace(heap: List, item: Object, /) -> Object:
        return _sent("heapreplace", heap, item)

    @staticmethod
    def heappushpop(heap: List, item: Object, /) -> Object:
        return _sent("heappushpop", heap, item)

    # Max-heaps, Python 3.14's twins of the five above.

    @staticmethod
    def heappush_max(heap: List, item: Object, /) -> NoneClass:
        _sent("heappush_max", heap, item)
        return none

    @staticmethod
    def heappop_max(heap: List, /) -> Object:
        return _sent("heappop_max", heap)

    @staticmethod
    def heapify_max(heap: List, /) -> NoneClass:
        _sent("heapify_max", heap)
        return none

    @staticmethod
    def heapreplace_max(heap: List, item: Object, /) -> Object:
        return _sent("heapreplace_max", heap, item)

    @staticmethod
    def heappushpop_max(heap: List, item: Object, /) -> Object:
        return _sent("heappushpop_max", heap, item)

    # Over any collection.

    @staticmethod
    def nlargest(n: Int, iterable: Object, key: Key[Object] = None) -> List:
        return List(
            *_heapq.nlargest(
                an_int(n, "nlargest", "n"),
                a_collection(iterable, "nlargest"),
                key=_key(key, "nlargest"),
            )
        )

    @staticmethod
    def nsmallest(n: Int, iterable: Object, key: Key[Object] = None) -> List:
        return List(
            *_heapq.nsmallest(
                an_int(n, "nsmallest", "n"),
                a_collection(iterable, "nsmallest"),
                key=_key(key, "nsmallest"),
            )
        )

    @staticmethod
    def merge(
        *iterables: Object, key: Key[Object] = None, reverse: Boolean = false
    ) -> Merge:
        flag = as_flag(reverse)
        if flag is None:
            raise mirrors.TypeError(
                "#merge's reverse must be a bool, "
                f"got {article(type(reverse).__name__)}"
            )
        return Merge(
            _heapq.merge(
                *(a_collection(it, "merge") for it in iterables),
                key=_key(key, "merge"),
                reverse=flag,
            )
        )
