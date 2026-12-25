"""`Bisect`, the injected class that mirrors Python's `bisect` module.

Built as `Math` is
(`doc/adr/0107-bisect-is-an-injected-class-mirroring-the-bisect-module.md`):
its functions are messages of the class, under `bisect`'s names and with
`bisect`'s parameters. A POOP `list` or `tuple` keeps its elements in a native
`list` or `tuple`, and that is what `bisect` searches, so `insort` changes the
program's own `list` in place. Any other sequence is searched through the
messages it answers
(`doc/adr/0321-bisect-searches-any-sequence.md`).
"""

import bisect
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_key, an_int
from poop.types._mapping import _MappingMixin
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import MappingProxy
from poop.types.none import none
from poop.types.object import Object
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types._argument import Key
    from poop.types.none import NoneClass

    type Bound = Int | NoneClass | None


# Gradual on purpose, as `_sorted`'s kwargs are: typeshed's `bisect` demands
# elements it can prove comparable, and POOP's are compared when the search
# runs — a refusal there is reworded as `list.sort`'s is, not ruled out here.
_bisect: Any = bisect


class _Sent:
    """A sequence as `bisect` reads and changes it: each step a message to it.

    CPython asks for `__len__`, `__getitem__` and `insert`; POOP's sequences
    answer the messages behind the first two, and so does a program's class
    that writes the slots.
    """

    __slots__ = ("_sequence",)

    def __init__(self, sequence: object) -> None:
        self._sequence: Any = sequence

    def __len__(self) -> int:
        return int(self._sequence.len())

    def __getitem__(self, index: int) -> object:
        return self._sequence.at(Int(index))

    def insert(self, index: int, item: object) -> None:
        self._sequence.insert(Int(index), item)


def _answers(value: object, message: str) -> bool:
    return any(message in vars(cls) for cls in type(value).__mro__)


def _searched(value: object, selector: str) -> object:
    """`value` as `bisect` searches it, or POOP's refusal.

    A `list` or a `tuple` hands over the elements it holds. A subclass may
    write its own `__getitem__`, so it is sent `at` as any other sequence is.
    A mapping answers `at` too, by key, and has no order to search.
    """
    if type(value) in (List, Tuple):
        return cast("List | Tuple", value)._items
    if _answers(value, "at") and not isinstance(value, (_MappingMixin, MappingProxy)):
        return _Sent(value)
    raise mirrors.TypeError(
        f"#{selector} expects a sequence, got {article(type(value).__name__)}"
    )


def _inserted(value: object, selector: str) -> object:
    """`value` as `insort` changes it: a sequence that answers `insert`."""
    if _answers(value, "insert"):
        return _searched(value, selector)
    raise mirrors.TypeError(
        f"#{selector} expects a sequence that answers insert, "
        f"got {article(type(value).__name__)}"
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
        a: object,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> Int:
        return Int(
            _answer(
                _bisect.bisect_left,
                _searched(a, "bisect_left"),
                x,
                **_bounds("bisect_left", lo, hi, key),
            )
        )

    @staticmethod
    def bisect_right(
        a: object,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> Int:
        return Int(
            _answer(
                _bisect.bisect_right,
                _searched(a, "bisect_right"),
                x,
                **_bounds("bisect_right", lo, hi, key),
            )
        )

    @staticmethod
    def bisect(
        a: object,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> Int:
        return Int(
            _answer(
                _bisect.bisect_right,
                _searched(a, "bisect"),
                x,
                **_bounds("bisect", lo, hi, key),
            )
        )

    @staticmethod
    def insort_left(
        a: object,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> NoneClass:
        _answer(
            _bisect.insort_left,
            _inserted(a, "insort_left"),
            x,
            **_bounds("insort_left", lo, hi, key),
        )
        return none

    @staticmethod
    def insort_right(
        a: object,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> NoneClass:
        _answer(
            _bisect.insort_right,
            _inserted(a, "insort_right"),
            x,
            **_bounds("insort_right", lo, hi, key),
        )
        return none

    @staticmethod
    def insort(
        a: object,
        x: Object,
        lo: Int | int = 0,
        hi: Bound = None,
        *,
        key: Key[Object] = None,
    ) -> NoneClass:
        _answer(
            _bisect.insort_right,
            _inserted(a, "insort"),
            x,
            **_bounds("insort", lo, hi, key),
        )
        return none
