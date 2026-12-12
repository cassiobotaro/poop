"""`at`'s failures, worded as POOP rather than as Python.

`at` is POOP's substitute for subscripting. A wrapper that hands the index
straight to CPython answers Python's failure, about the construct POOP forbids:

    "abc".at(10)     ->  IndexError: string index out of range
    [1, 2].at("x")   ->  TypeError: list indices must be integers or slices, not str
    {"a": 1}.at("b") ->  KeyError: 'b'

`list indices` and `string index` describe subscripting, which `no_subscript`
bans; the third is a bare `repr` with no sentence at all. The wording belongs to
whoever owns the operation, and many wrappers own the same one, so it lives here.
"""

from contextlib import contextmanager
from typing import TYPE_CHECKING, Protocol, SupportsIndex

from poop.types import mirrors
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types.exceptions import MIRRORS, MirrorName, PoopExcMeta

if TYPE_CHECKING:
    from collections.abc import Generator, Mapping, Sized


class _Indexed[T](Protocol):
    """What `at_index` reads: a sequence CPython indexes through `__index__`.

    Not `Sequence`, whose `__getitem__` is typed over `int` alone — a POOP
    `Int` is an index without being one, as `_index.py` says — and not a
    `Mapping`, whose lookup fails by `KeyError` rather than `IndexError`.
    """

    def __getitem__(self, index: SupportsIndex, /) -> T: ...

    def __len__(self) -> int: ...


def _size(count: int) -> str:
    if count == 0:
        return "it is empty"
    return f"it has {count} element" if count == 1 else f"it has {count} elements"


def count_of(items: Sized) -> int:
    """How many elements `items` has, for a range of any size too.

    `len` answers a C integer, and fails on a native `range` with more
    elements than `sys.maxsize`: `Python int too large to convert to C
    ssize_t`. A range's truth, its first and its last element are exact at any
    size, so its count is arithmetic on them
    (`doc/adr/0085-a-range-counts-itself.md`).
    """
    if not isinstance(items, range):
        return len(items)
    if not items:
        return 0
    return (items[-1] - items[0]) // items.step + 1


def no_element_at(receiver: object, items: Sized, index: object) -> Exception:
    """The mirrored `IndexError` for an index the receiver has no element at.

    Answers the exception rather than raising it, so a call site reads
    `raise no_element_at(...) from None` — the `from None` is the point, and it
    has to be written where the original is caught.
    """
    return mirrors.IndexError(
        f"{type(receiver).__name__} has no element at {index} — "
        f"{_size(count_of(items))}"
    )


def no_element_equal_to(
    receiver: object, value: object, mirror: MirrorName = "ValueError"
) -> Exception:
    """The mirrored `ValueError` for a value the receiver does not hold.

    CPython spells this as `list.index(x): x not in list` — the method written
    as a Python call rather than sent as a message, and the placeholder `x`
    where the value the reader passed belongs.

    `mirror` because the sentence is the same one on every receiver but the
    class is not: `set.remove` answers a `KeyError` where `list.remove` answers
    a `ValueError`, and a handler naming the one CPython names must keep
    matching.
    """
    return MIRRORS[mirror](
        f"{type(receiver).__name__} has no element equal to {value!r}"
    )


def no_key(receiver: object, key: object) -> Exception:
    """The mirrored `KeyError` for a key the receiver does not hold."""
    return mirrors.KeyError(f"{type(receiver).__name__} has no key {key!r}")


def nothing_to_remove(receiver: object, mirror: MirrorName = "KeyError") -> Exception:
    """The mirrored refusal for a removal from an empty receiver.

    CPython spells it four ways — `popitem(): dictionary is empty`, `pop from
    an empty set`, `pop from empty bytearray`, `pop from empty list` — three of
    them naming the method as a call and one naming a type by a word POOP does
    not use. `mirror` for the same reason `no_element_equal_to` takes one.
    """
    return MIRRORS[mirror](
        f"{type(receiver).__name__} has no element to remove — it is empty"
    )


@contextmanager
def indexing(
    receiver: object, items: Sized, index: object, selector: str = "at"
) -> Generator[None]:
    """POOP's wording for the two ways indexing `items` at `index` can fail.

    One `with` around the read or the write, shared by `at_index`, `List.at_put`
    and `ByteArray.at_put`, which differ only in the selector the sentence
    names. A `from None` raised inside the generator propagates out of
    `__exit__` exactly as it would from an inline `except` clause.

    `receiver` is the POOP object the message was sent to — the same thing as
    `items` for most wrappers, but a `Range` materializes its sequence first,
    and a name read off the wrong one would say `range` where the reader wrote
    a `Range`, or vice versa.
    """
    try:
        yield
    except IndexError as caught:
        reraise_programs_own(caught)
        raise no_element_at(receiver, items, index) from None
    except TypeError as exc:
        # A refusal POOP wrote passes through: an index whose own answer was
        # refused (`A's index must be an int, got a str`) is not "not an
        # index". The test is `reword_if_native`'s.
        if isinstance(type(exc), PoopExcMeta):
            raise
        # The only native TypeError a sequence lookup raises: the index is not
        # one. CPython's own says `list indices must be integers or slices,
        # not str` — `indices` naming the subscripting this message replaces.
        raise mirrors.TypeError(
            f"{type(receiver).__name__}.{selector} expects an int index, "
            f"got {article(type(index).__name__)}"
        ) from None


def at_index[T](items: _Indexed[T], index: SupportsIndex, receiver: object) -> T:
    """`items[index]`, with POOP's wording for the two ways it can fail."""
    with indexing(receiver, items, index):
        return items[index]


def at_key[K, V](data: Mapping[K, V], key: K, receiver: object) -> V:
    """`data[key]`, answering a sentence instead of the missing key's repr.

    An unhashable key is left to CPython: that failure is about the key, not
    about the lookup, and its message (`cannot use 'list' as a dict key`) is
    already in POOP's vocabulary — `Dict` has keys.
    """
    try:
        return data[key]
    except KeyError as exc:
        reraise_programs_own(exc)
        raise no_key(receiver, key) from None
