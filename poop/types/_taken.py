"""The collections an argument takes where Python only walks or indexes it.

Python's function asks a collection for what it needs and never for its class:
`subprocess.run` joins any iterable of words, `random.choice` draws from
whatever has a length and positions
(`doc/adr/0340-an-argument-takes-every-kind-python-takes.md`). Each function
here answers `None` for a value that is not one, for the caller to refuse in
its own words.
"""

from collections.abc import Iterable, Sequence
from typing import Any, overload, override

from poop.types._bridge import to_python
from poop.types._mapping import _MappingMixin
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import MappingProxy, entries_of
from poop.types.string import Str
from poop.types.tuple import Tuple


def walked(value: object) -> Iterable[Any] | None:
    """What walking `value` meets, or `None` for a scalar and for text.

    Python walks a `str` too, one character at a time, which a caller that
    takes a `str` for one item, or for none, does not want.
    """
    if isinstance(value, Iterable) and not isinstance(value, (Str, Bytes, ByteArray)):
        return value
    return None


def entered(value: object) -> dict[Any, Any] | None:
    """The entries of any mapping, as Python's values, or `None`."""
    entries = entries_of(value)
    if entries is None:
        return None
    return {to_python(key): to_python(held) for key, held in entries.items()}


class _Positions(Sequence[Any]):
    """A POOP sequence as Python indexes it: each step a message to it."""

    __slots__ = ("_poop",)

    def __init__(self, poop: Any) -> None:  # noqa: ANN401 — whatever answers `at` and `len`
        self._poop = poop

    @override
    def __len__(self) -> int:
        return int(self._poop.len())

    @overload
    def __getitem__(self, index: int) -> Any: ...  # noqa: ANN401 — whatever the sequence holds
    @overload
    def __getitem__(self, index: slice) -> list[Any]: ...
    @override
    def __getitem__(self, index: Any) -> Any:
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(len(self)))]
        return self._poop.at(Int(index))


def _answers(value: object, message: str) -> bool:
    return any(message in vars(cls) for cls in type(value).__mro__)


def positions(value: object) -> Sequence[Any] | None:
    """The elements of any sequence, by position, or `None`.

    A `list` or a `tuple` hands over the elements it holds, unless a program's
    class may answer others.
    """
    if isinstance(value, (List, Tuple)) and type(value).__module__ != "__main__":
        return value._items
    if isinstance(value, (_MappingMixin, MappingProxy)):
        return None
    if _answers(value, "at") and _answers(value, "len"):
        return _Positions(value)
    return None


def listed(value: object) -> Sequence[Any] | None:
    """`positions` for a list of texts, or `None` for one text given in its place.

    Python reads `"abc"` as three lines of one letter, which is a slip in
    every program that writes it.
    """
    if isinstance(value, (Str, Bytes, ByteArray)):
        return None
    return positions(value)
