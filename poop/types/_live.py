"""The list or `dict` a Python object keeps, as the one POOP answers for it.

Python hands out the very list `logger.handlers` names and keeps the very one
`args.files = xs` gives it, so a change made on either side is seen on the
other. A POOP `list` holds POOP values and a native one Python's, so one side
keeps its own and the other reads it through a view:

- `live` answers a POOP collection over a native one, which Python made;
- `lent` answers a native view of a POOP collection, which the program made
  and Python is given to keep.

Each finds its way back: a native one always answers the same POOP object
while a program holds it, and a view of a program's answers the program's own
(`doc/adr/0338-a-list-an-object-keeps-is-the-one-it-answers.md`).
"""

import copy
import enum
import weakref
from collections.abc import (
    Callable,
    Collection,
    Iterable,
    Iterator,
    MutableMapping,
    MutableSequence,
    MutableSet,
)
from typing import Any, NamedTuple, Self, cast, override

from poop.types._bridge import _to_poop, to_poop, to_python
from poop.types.dict import Dict
from poop.types.list import List
from poop.types.set import Set
from poop.types.string import Str
from poop.types.tuple import Tuple


class Crossing(NamedTuple):
    """How a value goes from Python's side to the program's, and back."""

    read: Callable[[Any], Any]
    write: Callable[[Any], Any]
    # A `dict`'s key as Python's side holds it.
    key: Callable[[Any], Any] = to_python


# --- the operators of a view that is a `list` or a `dict` everywhere else -----


class _Listed(MutableSequence[Any]):
    """What a `list` answers beyond `MutableSequence`, read whole each time."""

    __slots__ = ()

    def sort(self, **kwargs: Any) -> None:  # noqa: ANN401 — `list.sort`'s own
        """`list.sort`, which a `MutableSequence` does not bring."""
        self[:] = sorted(self, **kwargs)

    def copy(self) -> list[Any]:
        return list(self)

    def __copy__(self) -> list[Any]:
        return list(self)

    def __deepcopy__(self, memo: dict[int, Any]) -> list[Any]:
        return copy.deepcopy(list(self), memo)

    def __add__(self, other: Iterable[Any]) -> list[Any]:
        return [*self, *other]

    def __radd__(self, other: Iterable[Any]) -> list[Any]:
        return [*other, *self]

    def __mul__(self, count: int) -> list[Any]:
        return list(self) * count

    def __imul__(self, count: int) -> Self:
        self[:] = list(self) * count
        return self

    def __eq__(self, other: object) -> bool:
        return isinstance(other, (list, _Listed)) and list(self) == list(other)

    def __lt__(self, other: Iterable[Any]) -> bool:
        return list(self) < list(other)

    def __le__(self, other: Iterable[Any]) -> bool:
        return list(self) <= list(other)

    def __gt__(self, other: Iterable[Any]) -> bool:
        return list(self) > list(other)

    def __ge__(self, other: Iterable[Any]) -> bool:
        return list(self) >= list(other)

    __hash__ = None  # type: ignore[assignment] — a list changes

    def __repr__(self) -> str:
        return repr(list(self))


class _Mapped(MutableMapping[Any, Any]):
    """What a `dict` answers beyond `MutableMapping`."""

    __slots__ = ()

    def copy(self) -> dict[Any, Any]:
        return dict(self.items())

    def __copy__(self) -> dict[Any, Any]:
        return self.copy()

    def __deepcopy__(self, memo: dict[int, Any]) -> dict[Any, Any]:
        return copy.deepcopy(self.copy(), memo)

    def __or__(self, other: Any) -> dict[Any, Any]:  # noqa: ANN401 — a mapping
        return self.copy() | dict(other)

    def __ror__(self, other: Any) -> dict[Any, Any]:  # noqa: ANN401 — a mapping
        return dict(other) | self.copy()

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, (dict, _Mapped)) and self.copy() == dict(other)

    __hash__ = None  # type: ignore[assignment] — a dict changes

    @override
    def __repr__(self) -> str:
        return repr(self.copy())


# --- a native one, read by the program ----------------------------------------


class LiveItems(_Listed):
    """A native list as the storage of a POOP `list`."""

    __slots__ = ("__weakref__", "crossing", "native", "poop")

    def __init__(self, native: Any, crossing: Crossing) -> None:  # noqa: ANN401 — any list
        self.native = native
        self.crossing = crossing
        self.poop: Any = None

    @override
    def __getitem__(self, index: Any) -> Any:
        read = self.crossing.read
        if isinstance(index, slice):
            return [read(value) for value in self.native[index]]
        return read(self.native[index])

    @override
    def __setitem__(self, index: Any, value: Any) -> None:
        write = self.crossing.write
        if isinstance(index, slice):
            self.native[index] = [write(each) for each in value]
        else:
            self.native[index] = write(value)

    @override
    def __delitem__(self, index: Any) -> None:
        del self.native[index]

    @override
    def __len__(self) -> int:
        return len(self.native)

    @override
    def __iter__(self) -> Iterator[Any]:
        return map(self.crossing.read, self.native)

    @override
    def __reversed__(self) -> Iterator[Any]:
        return map(self.crossing.read, reversed(self.native))

    @override
    def insert(self, index: int, value: Any) -> None:
        self.native.insert(index, self.crossing.write(value))

    @override
    def append(self, value: Any) -> None:
        self.native.append(self.crossing.write(value))

    @override
    def extend(self, values: Iterable[Any]) -> None:
        self.native.extend([self.crossing.write(value) for value in values])

    @override
    def pop(self, index: int = -1) -> Any:
        return self.crossing.read(self.native.pop(index))

    @override
    def clear(self) -> None:
        self.native.clear()

    @override
    def reverse(self) -> None:
        self.native.reverse()


class LiveEntries(_Mapped):
    """A native `dict` as the storage of a POOP one."""

    __slots__ = ("__weakref__", "crossing", "native", "poop")

    def __init__(self, native: Any, crossing: Crossing) -> None:  # noqa: ANN401 — any mapping
        self.native = native
        self.crossing = crossing
        self.poop: Any = None

    @override
    def __getitem__(self, key: Any) -> Any:
        return self.crossing.read(self.native[self.crossing.key(key)])

    @override
    def __setitem__(self, key: Any, value: Any) -> None:
        self.native[self.crossing.key(key)] = self.crossing.write(value)

    @override
    def __delitem__(self, key: Any) -> None:
        del self.native[self.crossing.key(key)]

    @override
    def __iter__(self) -> Iterator[Any]:
        return map(to_poop, self.native)

    def __reversed__(self) -> Iterator[Any]:
        return map(to_poop, reversed(self.native))

    @override
    def __len__(self) -> int:
        return len(self.native)

    @override
    def clear(self) -> None:
        self.native.clear()

    @override
    def popitem(self) -> tuple[Any, Any]:
        key, value = self.native.popitem()
        return to_poop(key), self.crossing.read(value)


# The view over each native collection a program holds, by the native's id: the
# view keeps its native, so the id is not another's while the entry lives, and
# the POOP collection it is the storage of, so both live as long as either.
_VIEWS: weakref.WeakValueDictionary[int, LiveItems | LiveEntries] = (
    weakref.WeakValueDictionary()
)


def viewed(native: object, crossing: Crossing | None, listed: type[List] = List) -> Any:  # noqa: ANN401 — a List or a Dict
    view = _VIEWS.get(id(native))
    if view is None:
        mapping = isinstance(native, (dict, _Mapped))
        view = (LiveEntries if mapping else LiveItems)(native, crossing or VALUES)
        if mapping:
            view.poop = Dict._wrapping(cast("dict", view))
        else:
            view.poop = listed()
            view.poop._items = cast("list", view)
        # `setdefault`: two threads may both have found nothing.
        view = _VIEWS.setdefault(id(native), view)
    return view.poop


def live(native: object, crossing: Crossing | None = None) -> Any:  # noqa: ANN401 — as POOP has it
    """`native` as POOP's value: the collection it is, not a copy of it.

    `crossing` says how what it holds is read and written, for one that holds
    more than values.
    """
    kind = type(native)
    if kind is list or kind is dict:
        return viewed(native, crossing)
    if kind is tuple:
        return Tuple(*map(live, cast("tuple", native)))
    return to_poop(native)


# --- a program's own, read by Python ------------------------------------------


class LentItems(_Listed):
    """A POOP `list` as Python reads the one it was given."""

    __slots__ = ("poop",)

    def __init__(self, poop: List) -> None:
        self.poop = poop

    @override
    def __getitem__(self, index: Any) -> Any:
        found = self.poop._items[index]
        return [lent(v) for v in found] if isinstance(index, slice) else lent(found)

    @override
    def __setitem__(self, index: Any, value: Any) -> None:
        if isinstance(index, slice):
            self.poop._items[index] = [live(each) for each in value]
        else:
            self.poop._items[index] = live(value)

    @override
    def __delitem__(self, index: Any) -> None:
        del self.poop._items[index]

    @override
    def __len__(self) -> int:
        return len(self.poop._items)

    @override
    def __iter__(self) -> Iterator[Any]:
        return map(lent, self.poop._items)

    @override
    def insert(self, index: int, value: Any) -> None:
        self.poop._items.insert(index, live(value))

    @override
    def __repr__(self) -> str:
        return repr(self.poop)

    @override
    def __str__(self) -> str:
        return str(self.poop)


class LentEntries(_Mapped):
    """A POOP `dict` as Python reads the one it was given."""

    __slots__ = ("poop",)

    def __init__(self, poop: Dict) -> None:
        self.poop = poop

    @override
    def __getitem__(self, key: Any) -> Any:
        return lent(self.poop._data[to_poop(key)])

    @override
    def __setitem__(self, key: Any, value: Any) -> None:
        self.poop._data[to_poop(key)] = live(value)

    @override
    def __delitem__(self, key: Any) -> None:
        del self.poop._data[to_poop(key)]

    @override
    def __iter__(self) -> Iterator[Any]:
        return map(to_python, self.poop._data)

    @override
    def __len__(self) -> int:
        return len(self.poop._data)

    @override
    def __repr__(self) -> str:
        return repr(self.poop)

    @override
    def __str__(self) -> str:
        return str(self.poop)


class LentMembers(MutableSet[Any]):
    """A POOP `set` as Python reads the one it was given."""

    __slots__ = ("poop",)

    def __init__(self, poop: Set) -> None:
        self.poop = poop

    @classmethod
    @override
    def _from_iterable(cls, it: Iterable[Any]) -> Any:
        return set(it)

    @override
    def __contains__(self, value: object) -> bool:
        return to_poop(value) in self.poop._data

    @override
    def __iter__(self) -> Iterator[Any]:
        return map(to_python, self.poop._data)

    @override
    def __len__(self) -> int:
        return len(self.poop._data)

    @override
    def add(self, value: Any) -> None:
        self.poop._data.add(to_poop(value))

    @override
    def discard(self, value: Any) -> None:
        self.poop._data.discard(to_poop(value))

    @override
    def __repr__(self) -> str:
        return repr(self.poop)

    @override
    def __str__(self) -> str:
        return str(self.poop)


class LentText(str):
    """The text of an object of a program's own class of `str`."""

    __slots__ = ("poop",)

    poop: Str

    @override
    def __repr__(self) -> str:
        return repr(self.poop)

    @override
    def __str__(self) -> str:
        return str(self.poop)


class LentTuple(tuple[Any, ...]):
    """A program's own kind of `tuple`, which `tuple` itself reads."""

    poop: Tuple

    @override
    def __repr__(self) -> str:
        return repr(self.poop)

    @override
    def __str__(self) -> str:
        return str(self.poop)


def _held(value: Any) -> object:  # noqa: ANN401 — any of the views
    return value.poop


for _kind in (LentItems, LentEntries, LentMembers, LentText, LentTuple):
    _to_poop.register(_kind, _held)


def lent(value: object) -> Any:  # noqa: ANN401 — as Python has it
    """`value` for a Python object to keep, which `live` reads back as itself.

    A collection a program can change is given as a view of it, and an object
    of the program's own class as it is; any other value as `to_python` has it.
    """
    if type(value) is Tuple:
        return tuple(map(lent, value._items))
    for kind, view in _LENT:
        if isinstance(value, kind):
            storage = value._items if kind is List else value._data
            # One read off an object, given back: Python's own again.
            own = type(value) is kind and _values(storage)
            return cast("LiveItems", storage).native if own else view(value)
    # A member, whoever wrote its enum: what it is worth is a bare number or text.
    if type(value).__module__ != "__main__" and not isinstance(value, enum.Enum):
        native = to_python(value)
        if not (isinstance(value, Tuple) and type(native) is tuple):
            return native
        # A named tuple, which prints its fields' names.
    if isinstance(value, Tuple):
        own = LentTuple(map(lent, value._items))
        own.poop = value
        return own
    return _lent_text(value) if isinstance(value, Str) else value


_LENT: tuple[tuple[Any, Callable[[Any], object]], ...] = (
    (List, LentItems),
    (Dict, LentEntries),
    (Set, LentMembers),
)


def _lent_text(value: Str) -> LentText:
    text = LentText(value._value)
    text.poop = value
    return text


def _values(storage: object) -> bool:
    """Whether `storage` is a view whose native holds plain values."""
    return isinstance(storage, (LiveItems, LiveEntries)) and storage.crossing is VALUES


# What a collection of plain values crosses with.
VALUES = Crossing(live, lent)


class LentWalk(Collection[Any]):
    """Any other collection of a program's, which Python walks each time."""

    __slots__ = ("poop",)

    def __init__(self, poop: Iterable[object]) -> None:
        self.poop: Any = poop

    @override
    def __contains__(self, value: object) -> bool:
        if hasattr(type(self.poop), "__contains__"):
            return to_poop(value) in self.poop
        return value in list(self)

    @override
    def __iter__(self) -> Iterator[Any]:
        return map(lent, self.poop)

    @override
    def __len__(self) -> int:
        return sum(1 for _ in self)

    @override
    def __repr__(self) -> str:
        return repr(self.poop)


_to_poop.register(LentWalk, _held)


def adopted(value: List | Dict, crossing: Crossing = VALUES) -> Any:  # noqa: ANN401 — a list or a dict
    """`value` as a native collection of its own, where only one will do.

    An `Element` keeps its attributes in a `dict` and a message its parts in a
    `list`, and neither takes a view. So the program's collection becomes the
    view, and reads and writes the native one from here on.
    """
    storage: Any = value._items if isinstance(value, List) else value._data
    if isinstance(storage, (LiveItems, LiveEntries)):
        return storage.native
    write = crossing.write
    view: LiveItems | LiveEntries
    if isinstance(value, List):
        view = LiveItems([write(each) for each in storage], crossing)
        value._items = cast("list", view)
    else:
        natives = {to_python(k): write(v) for k, v in storage.items()}
        view = LiveEntries(natives, crossing)
        value._data = cast("dict", view)
    view.poop = value
    _VIEWS[id(view.native)] = view
    return view.native


def kept(owner: Any, name: str) -> Any:  # noqa: ANN401 — any native object, and its set
    """The `set` a native object keeps under `name`, as the one POOP answers.

    Python's code asks a set only what a view answers, so the object is given
    the view of a POOP one to keep in its place.
    """
    native = getattr(owner, name)
    if type(native) is set:
        native = lent(to_poop(native))
        setattr(owner, name, native)
    return to_poop(native)
