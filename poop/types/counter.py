"""`Counter`, injected under its own name from Python's `collections`.

A `Dict` of POOP keys and POOP counts. Every counting message crosses the
counts to natives, lets a `collections.Counter` do the arithmetic, and writes
the answer back: a POOP `Int` does not add to a native `int`, which is what
`collections.Counter` would ask of it, so the native one never holds a POOP
count. The keys never cross; they are hashed and compared as they are.
"""

import collections
import operator
import threading
from reprlib import recursive_repr
from types import GeneratorType
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, override

from poop.types import mirrors
from poop.types._argument import a_collection, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import crossing, hooked, past
from poop.types._mapping import stores
from poop.types._unequal import programs_own, written_by_program
from poop.types._unwrap import _is_absent
from poop.types._value_first import _ValueFirst
from poop.types.boolean import to_boolean
from poop.types.dict import Dict
from poop.types.list import List
from poop.types.list_iterator import ListIterator
from poop.types.mapping_proxy import _mapping_data, entries_of
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple
lazy from poop.types.frozen_dict import FrozenDict

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    from poop.types.boolean import Boolean
    from poop.types.int import Int
    from poop.types.none import NoneClass


type _Native = collections.Counter[Object]

# Held while a count is read, done and written back. Python's `update` and
# `subtract` of an iterable count in C, so threads counting into one
# `Counter` lose no count; here the count crosses to natives and back, which
# a thread switch could split.
_COUNTING = threading.RLock()

# The keys a count leaves alone, all as one.
_OTHERS = cast("Object", object())


def _counts(data: Mapping[Object, Object]) -> _Native:
    return collections.Counter({k: to_python(v) for k, v in data.items()})


class _Asked(dict[Any, object]):
    """A mapping's counts as natives, a key it lacks asked of it.

    Python's `&=` and `^=` read `other[key]` for each key the counter holds,
    and a `defaultdict` or a class with `__missing__` answers one it lacks.
    """

    def __init__(self, asked: Any, entries: Mapping[Object, object]) -> None:  # noqa: ANN401 — a mapping, whose `at` it sends
        super().__init__({key: to_python(count) for key, count in entries.items()})
        self._asked = asked

    def __missing__(self, key: Object) -> object:
        return to_python(self._asked.at(key))


def _pairs(answered: object) -> list[tuple[Object, object]]:
    """What the program's `items` or `most_common` answers, each count native."""
    pairs = (tuple(pair) for pair in cast("Iterable[Iterable[Object]]", answered))
    return [(key, to_python(count)) for key, count in pairs]


# What a counter asks itself for: its total is of its `values`, its text of
# what is `most_common`, and the rest of its `items`.
_HOOKS = {
    "items": crossing("items", sent=_pairs),
    "most_common": crossing("most_common", sent=_pairs),
    "values": crossing("values", sent=lambda counts: [to_python(n) for n in counts]),
}


class Counter(_ValueFirst, Dict, name="Counter"):
    __slots__ = ("__weakref__",)
    _made_from_arguments: ClassVar[bool] = False

    def __init__(
        self, other: Object | NoneClass | None = None, /, **pairs: Object
    ) -> None:
        self._data = {}
        self.update(other, **pairs)

    @classmethod
    def _of(cls, native: Mapping[Object, object]) -> Self:
        counter = cls()
        counter._load(native)
        return counter

    def _native(self) -> _Native:
        kind = hooked(collections.Counter, self, _HOOKS)
        return kind({k: to_python(v) for k, v in self._data.items()})

    def _load(self, native: Mapping[Object, object]) -> None:
        # In place, so a view or an alias of this counter sees the change.
        fresh = cast("dict[Object, Object]", {k: to_poop(v) for k, v in native.items()})
        self._data.clear()
        self._data.update(fresh)

    def _asks(self) -> bool:
        """Whether the program writes a message each count goes through."""
        return stores(type(self)) or programs_own(type(self), "get")

    def _counted(
        self,
        selector: str,
        other: Object | NoneClass | None,
        pairs: dict[str, Object],
        apply: Callable[[_Native, Mapping[Object, object] | Iterable[Object]], None],
    ) -> None:
        sources: list[Mapping[Object, object] | Iterable[Object]] = []
        other_data = _mapping_data(other)
        if other_data is not None:
            sources.append(_counts(other_data))
        elif not _is_absent(other):
            walk = iter(a_collection(other, selector))
            if isinstance(walk, (Object, GeneratorType)):
                # A program's own code may answer each key, and Python has
                # counted the ones before it by then.
                for key in walk:
                    self._tallied([[key]], apply)
            else:
                sources.append(list(walk))
        if pairs:
            sources.append(_counts({Str(k): v for k, v in pairs.items()}))
        self._tallied(sources, apply)

    def _tallied(
        self,
        sources: list[Mapping[Object, object] | Iterable[Object]],
        apply: Callable[[_Native, Mapping[Object, object] | Iterable[Object]], None],
    ) -> None:
        with _COUNTING:
            # Only what is counted now crosses, or each word added to a large
            # count would cost as much as all of them.
            native = _counts(
                {
                    key: self._data[key]
                    for source in sources
                    for key in source
                    if key in self._data
                }
            )
            if self._data:
                # Python copies a mapping into an empty counter and adds it to
                # any other, so one that holds other keys is not to look empty.
                native[_OTHERS] = 0
            for source in sources:
                apply(native, source)
            native.pop(_OTHERS, None)
            # In place, key by key: a count only grows or shrinks here, so
            # no key leaves, and a thread reading meanwhile sees each one.
            for key, count in native.items():
                self._data[key] = to_poop(count)

    def update(
        self, other: Object | NoneClass | None = None, /, **pairs: Object
    ) -> NoneClass:
        if pairs and not self._data and not self._asks():
            # Python counts the pairs after, as one more mapping.
            self.update(other)
            other = None
            if not self._data:
                self._data.update({Str(k): v for k, v in pairs.items()})
                return none
        held = None
        if not (self._data or pairs) and _mapping_data(other) is not None:
            held = entries_of(other)
        if self._asks():
            self._stored("update", other, pairs, 1)
        elif held is not None:
            # Python copies a mapping into an empty counter, its counts as they are.
            self._data.update(held)
        else:
            self._counted("update", other, pairs, collections.Counter.update)
        return none

    def _stored(
        self,
        selector: str,
        other: Object | NoneClass | None,
        pairs: dict[str, Object],
        sign: int,
    ) -> None:
        """Each count changed through the program's own `get` and `at_put`, as Python
        does.

        `update` with a mapping fills an empty counter without it, as
        `dict.update` does.
        """
        for source in (_mapping_data(other), {Str(k): v for k, v in pairs.items()}):
            if source and sign > 0 and not self._data:
                self._data.update(dict(source))
            else:
                for key, count in (source or {}).items():
                    self._add(key, sign * cast("int", to_python(count)))
        if _mapping_data(other) is None and not _is_absent(other):
            for key in a_collection(other, selector):
                self._add(key, sign)

    def _add(self, key: Object, change: int) -> None:
        count = cast("int", to_python(self.get(key, to_poop(0))))
        self.at_put(key, to_poop(count + change))

    def subtract(
        self, other: Object | NoneClass | None = None, /, **pairs: Object
    ) -> NoneClass:
        if self._asks():
            self._stored("subtract", other, pairs, -1)
        else:
            self._counted("subtract", other, pairs, collections.Counter.subtract)
        return none

    @override
    def __missing__(self, key: Object) -> Object:
        # Python's `c[k]` answers 0 for a missing key and stores nothing.
        return to_poop(0)

    def total(self) -> Object:
        return to_poop(past(self._native()).total())

    def most_common(self, n: Int | NoneClass | None = None) -> List:
        count = an_int(n, "most_common", "n", None)
        return List(
            *(Tuple(k, to_poop(v)) for k, v in past(self._native()).most_common(count))
        )

    def elements(self) -> ListIterator:
        return ListIterator(list(past(self._native()).elements()))

    @classmethod
    def fromkeys(cls, iterable: object, value: object = None) -> Never:  # noqa: ARG003 — refuses whatever it is handed
        raise mirrors.NotImplementedError(
            "Counter.fromkeys is undefined — use Counter(collection) instead"
        )

    def copy(self) -> Self:
        # The class called with this counter, as Python calls it.
        return type(self)(self)

    # The multiset operators: each answers a new Counter of positive counts.

    def _with(
        self, other: object, op: Callable[[_Native, _Native], _Native]
    ) -> Counter:
        if not isinstance(other, Counter):
            return NotImplemented
        return Counter._of(op(self._native(), other._native()))

    def __add__(self, other: object) -> Counter:
        return self._with(other, collections.Counter.__add__)

    def __sub__(self, other: object) -> Counter:
        return self._with(other, collections.Counter.__sub__)

    def __or__(self, other: object) -> Counter | Dict:
        # `Counter` declines a mapping that is no `Counter`, and the `dict` it
        # is asks in its place: Python answers one merged `dict`.
        if (
            isinstance(other, (Dict, FrozenDict))
            and not isinstance(other, Counter)
            and not any("__ror__" in vars(cls) for cls in type(other).__mro__)
        ):
            return Dict._wrapping(self._data | other._data)
        return self._with(other, collections.Counter.__or__)

    def __and__(self, other: object) -> Counter:
        return self._with(other, collections.Counter.__and__)

    def __xor__(self, other: object) -> Counter:
        return self._with(other, collections.Counter.__xor__)

    def negated(self) -> Counter:
        # `-c` keeps the negative counts, made positive, as Python's does.
        return Counter._of(-self._native())

    def positive(self) -> Counter:
        # `+c` keeps the positive counts, as Python's does.
        return Counter._of(+self._native())

    def _in_place(self, other: object, op: Callable[[_Native, Any], _Native]) -> Self:
        # Any mapping of counts, where `+` takes a `Counter` alone.
        entries = _mapping_data(other)
        if entries is None:
            return NotImplemented
        counts = (
            other._native() if isinstance(other, Counter) else _Asked(other, entries)
        )
        self._load(op(self._native(), counts))
        return self

    def __iadd__(self, other: object) -> Self:
        return self._in_place(other, operator.iadd)

    def __isub__(self, other: object) -> Self:
        return self._in_place(other, operator.isub)

    def __ior__(self, other: object) -> Self:
        return self._in_place(other, operator.ior)

    def __iand__(self, other: object) -> Self:
        return self._in_place(other, operator.iand)

    def __ixor__(self, other: object) -> Self:
        return self._in_place(other, operator.ixor)

    # Equality and inclusion treat a missing count as zero, as Python's do;
    # against any other mapping, equality is the dict's.

    def __eq__(self, other: object) -> Boolean:
        if isinstance(other, Counter):
            return to_boolean(self._native() == other._native())
        if written_by_program(other, "__eq__"):
            # A `Counter` knows no other mapping, so Python asks that one first.
            return cast("Boolean", NotImplemented)
        return super().__eq__(other)

    __hash__ = None

    def _compare(
        self, other: object, op: Callable[[_Native, _Native], bool]
    ) -> Boolean:
        if not isinstance(other, Counter):
            return NotImplemented
        return to_boolean(op(self._native(), other._native()))

    def __le__(self, other: object) -> Boolean:
        return self._compare(other, collections.Counter.__le__)

    def __lt__(self, other: object) -> Boolean:
        return self._compare(other, collections.Counter.__lt__)

    def __ge__(self, other: object) -> Boolean:
        return self._compare(other, collections.Counter.__ge__)

    def __gt__(self, other: object) -> Boolean:
        return self._compare(other, collections.Counter.__gt__)

    @recursive_repr(fillvalue="...")
    def __str__(self) -> str:
        if not self._data:
            return f"{type(self).__name__}()"
        native = self._native()
        try:
            counts = native.most_common()
        except TypeError:
            # Counts of kinds that do not order, shown as they were added.
            counts = list(native.items())
        body = ", ".join(f"{k!r}: {self._held(k, v)!r}" for k, v in counts)
        return f"{type(self).__name__}({{{body}}})"

    def _held(self, key: Object, count: object) -> object:
        """The count as the program gave it, unless its `most_common` answers another."""
        held = self._data.get(key)
        if held is None or to_python(held) != count:
            return to_poop(count)
        return held
