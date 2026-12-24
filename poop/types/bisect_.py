"""`Bisect`, the injected class that mirrors Python's `bisect` module.

Built as `Math` is
(`doc/adr/0107-bisect-is-an-injected-class-mirroring-the-bisect-module.md`):
its functions are messages of the class, under `bisect`'s names and with
`bisect`'s parameters. A POOP `list` or `tuple` keeps its elements in a native
`list` or `tuple`, and that is what `bisect` searches, so `insort` changes the
program's own `list` in place.
"""

import bisect
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_key, an_int
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from poop.types._argument import Key
    from poop.types.none import NoneClass

    type Bound = Int | NoneClass | None


# Gradual on purpose, as `_sorted`'s kwargs are: typeshed's `bisect` demands
# elements it can prove comparable, and POOP's are compared when the search
# runs — a refusal there is reworded as `list.sort`'s is, not ruled out here.
_bisect: Any = bisect


def _sorted_sequence(value: object, selector: str) -> Sequence[Object]:
    """The native elements behind a POOP `list` or `tuple`, or POOP's refusal.

    Python's `bisect` searches any sequence, and CPython would answer
    `object of type 'set' has no len()` for anything else: a builtin `no_len`
    bans, about a set the program never asked the length of. A `list` and a
    `tuple` are the POOP sequences of arbitrary elements a program keeps in
    order.
    """
    if isinstance(value, (List, Tuple)):
        return value._items
    raise mirrors.TypeError(
        f"#{selector} expects a list or a tuple, got {article(type(value).__name__)}"
    )


def _sorted_list(value: object, selector: str) -> list[Object]:
    # `insort` inserts, so it takes the one POOP sequence that changes.
    if isinstance(value, List):
        return value._items
    raise mirrors.TypeError(
        f"#{selector} expects a list, got {article(type(value).__name__)}"
    )


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    # `lo cannot be negative` names nothing POOP forbids, so only the class
    # changes, to the mirror `except_(ValueError, …)` catches.
    try:
        return fn(*args, **kwargs)
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _bounds(selector: str, lo: object, hi: object, key: object) -> dict[str, object]:
    """`lo`, `hi` and `key` as `bisect` takes them, each guarded."""
    return {
        "lo": an_int(lo, selector, "lo"),
        "hi": an_int(hi, selector, "hi", None),
        "key": None if _is_absent(key) else a_key(key, selector),
    }


@final
class Bisect(Object, name="Bisect"):
    """Python's `bisect`, as a class: `Bisect.bisect_left([1, 3, 5], 3)`.

    Every name in Python 3.15's `bisect`. `tests/test_types/test_bisect.py`
    holds the class to it, so a function a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Bisect has no instances — send its functions to the class, "
            "as in Bisect.bisect([1, 3, 5], 4)"
        )

    # `bisect` and `insort` are `bisect_right` and `insort_right` under a
    # second name, in Python as here.

    @staticmethod
    def bisect_left(
        a: List | Tuple,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> Int:
        return Int(
            _answer(
                _bisect.bisect_left,
                _sorted_sequence(a, "bisect_left"),
                x,
                **_bounds("bisect_left", lo, hi, key),
            )
        )

    @staticmethod
    def bisect_right(
        a: List | Tuple,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> Int:
        return Int(
            _answer(
                _bisect.bisect_right,
                _sorted_sequence(a, "bisect_right"),
                x,
                **_bounds("bisect_right", lo, hi, key),
            )
        )

    @staticmethod
    def bisect(
        a: List | Tuple,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> Int:
        return Int(
            _answer(
                _bisect.bisect_right,
                _sorted_sequence(a, "bisect"),
                x,
                **_bounds("bisect", lo, hi, key),
            )
        )

    @staticmethod
    def insort_left(
        a: List,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> NoneClass:
        _answer(
            _bisect.insort_left,
            _sorted_list(a, "insort_left"),
            x,
            **_bounds("insort_left", lo, hi, key),
        )
        return none

    @staticmethod
    def insort_right(
        a: List,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> NoneClass:
        _answer(
            _bisect.insort_right,
            _sorted_list(a, "insort_right"),
            x,
            **_bounds("insort_right", lo, hi, key),
        )
        return none

    @staticmethod
    def insort(
        a: List,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> NoneClass:
        _answer(
            _bisect.insort_right,
            _sorted_list(a, "insort"),
            x,
            **_bounds("insort", lo, hi, key),
        )
        return none
