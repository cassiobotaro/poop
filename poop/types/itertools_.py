"""`Itertools`, the injected class that mirrors Python's `itertools` module.

Reached as a module is in Python
(`doc/adr/0105-itertools-is-an-injected-class-mirroring-the-itertools-module.md`):
every name of `itertools` is an attribute of the class, under `itertools`'s
name and with its parameters. CPython's are classes, and so are POOP's:
`Itertools.count` is the iterator class cloaked as `count`, so
`Itertools.count(1)` builds one and `Itertools.chain.from_iterable(xs)` is a
class-side message. `tee`, a function in CPython, is a message.

Each iterator is a one-shot `_IteratorBase`, so it answers `next`, `has_next`
and the collection protocol, and prints as `<chain>` without being walked: an
infinite one is safe to show. `count` and `repeat` print as Python's do,
`count(3)`. Its constructor checks the arguments' kinds,
builds the native iterator at once, as Python does, and hands the base another
of CPython's own over it that turns what the native yields into POOP values: a
generator there would refuse a second thread and end at the first failure
(`doc/adr/0319-an-iterator-python-writes-in-c-is-not-a-generator.md`).
"""

import itertools
import numbers
import operator
import threading
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, a_collection, a_key, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._guarded import guarded
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING, UNPEEKED
from poop.types._steps import Steps
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types._value_first import _ValueFirst
from poop.types.none import none
from poop.types.object import Object
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types.boolean import Boolean
    from poop.types.int import Int
    from poop.types.none import NoneClass


def _a_block(
    value: object, selector: str, param: str = "item"
) -> Callable[..., object]:
    return guarded(a_block(value, selector, param=param))


def _a_length(value: object, selector: str, role: str) -> int:
    """An `r` or `n`: an int, whose sign `itertools` itself refuses."""
    return an_int(value, selector, role)


def _value_error(exc: ValueError) -> Exception:
    """`itertools`'s value refusal as its mirror, with its own sentence.

    Those reached through here name no call and no operator (`r cannot be
    negative`, `n must be at least one`), so they pass as written (ADR 38).
    """
    return mirrored_value_error(exc)


def _poop(native: Iterable[Any]) -> Iterable[Object]:
    """`native`, read as yielding POOP values.

    What a block answers, or a value a program handed in, is a POOP value,
    and `itertools` passes it through untouched; typeshed cannot follow that.
    """
    return native


def _one(value: object) -> Object:
    """A value a program handed in, which is a POOP value as `_poop` says."""
    return cast("Object", value)


def _tuples(native: Iterator[tuple[Object, ...]]) -> Iterator[Tuple]:
    return itertools.starmap(Tuple, native)


class _Itertool(_ValueFirst, _IteratorBase[Object], name="object"):
    """Base of the iterators `Itertools` answers.

    `iterating=` is the mutation refusal's subject: what changed is the
    collection behind the iterator, which it cannot name, as the lazy views
    cannot.
    """

    __slots__ = ()

    def __init_subclass__(cls, *, name: str | None = None, **kwargs: object) -> None:
        super().__init_subclass__(name=name, iterating="the collection", **kwargs)

    def __reduce_ex__(self, _protocol: object) -> Never:
        # Since Python 3.14 none of `itertools`'s is copied.
        raise mirrors.TypeError(f"cannot pickle {type(self).__name__!r} object")

    @classmethod
    def _of(cls, answers: Iterable[Object]) -> Self:
        made = object.__new__(cls)
        _IteratorBase.__init__(made, answers)
        return made


@final
class Accumulate(_Itertool, name="accumulate"):
    __slots__ = ()

    def __init__(
        self,
        iterable: object,
        func: object = None,
        *,
        initial: object = None,
    ) -> None:
        source = a_collection(iterable, "accumulate")
        block = None if _is_absent(func) else _a_block(func, "accumulate", "a, b")
        start = None if _is_absent(initial) else initial
        super().__init__(_poop(itertools.accumulate(source, block, initial=start)))


@final
class Batched(_Itertool, name="batched"):
    __slots__ = ()

    def __init__(
        self, iterable: object, n: Int, *, strict: Boolean | NoneClass | None = None
    ) -> None:
        source = a_collection(iterable, "batched")
        try:
            native = itertools.batched(
                source,
                _a_length(n, "batched", "n"),
                strict=_unwrap_bool(strict, False),
            )
        except ValueError as exc:
            reraise_programs_own(exc)
            raise _value_error(exc) from None
        super().__init__(_tuples(native))

    def _pull(self) -> Object:
        try:
            return super()._pull()
        except ValueError as exc:
            # `batched(): incomplete batch` spells a call.
            reraise_programs_own(exc)
            if "incomplete batch" not in str(exc):
                raise
            raise mirrors.ValueError(
                "batched is strict: the last batch is incomplete"
            ) from None


@final
class Chain(_Itertool, name="chain"):
    __slots__ = ()

    def __init__(self, *iterables: object) -> None:
        sources = [a_collection(source, "chain") for source in iterables]
        super().__init__(itertools.chain(*sources))

    @classmethod
    def from_iterable(cls, iterable: object) -> Self:
        def checked(source: Object) -> Iterable[Object]:
            return a_collection(source, "from_iterable")

        # Checked one by one as they are reached: the outer collection is
        # walked lazily, as `chain.from_iterable` walks it.
        return cls._of(
            itertools.chain.from_iterable(
                map(checked, a_collection(iterable, "from_iterable"))
            )
        )


def _choose(
    fn: Callable[[Iterable[Object], int], Iterator[tuple[Object, ...]]],
    iterable: object,
    r: object,
    selector: str,
) -> Iterator[Tuple]:
    source = a_collection(iterable, selector)
    try:
        native = fn(source, _a_length(r, selector, "r"))
    except ValueError as exc:
        reraise_programs_own(exc)
        raise _value_error(exc) from None
    return _tuples(native)


@final
class Combinations(_Itertool, name="combinations"):
    __slots__ = ()

    def __init__(self, iterable: object, r: Int) -> None:
        super().__init__(_choose(itertools.combinations, iterable, r, "combinations"))


@final
class CombinationsWithReplacement(_Itertool, name="combinations_with_replacement"):
    __slots__ = ()

    def __init__(self, iterable: object, r: Int) -> None:
        super().__init__(
            _choose(
                itertools.combinations_with_replacement,
                iterable,
                r,
                "combinations_with_replacement",
            )
        )


@final
class Compress(_Itertool, name="compress"):
    __slots__ = ()

    def __init__(self, data: object, selectors: object) -> None:
        super().__init__(
            itertools.compress(
                a_collection(data, "compress"), a_collection(selectors, "compress")
            )
        )


def _a_number(value: object, role: str) -> Any:  # noqa: ANN401 — any number `count` adds up, `Decimal` included
    raw = to_python(value)
    if isinstance(raw, numbers.Number):
        return raw
    raise mirrors.TypeError(
        f"#count's {role} must be a number, got {article(type(value).__name__)}"
    )


@final
class Count(_Itertool, name="count"):
    __slots__ = ("_native", "_step")

    def __init__(self, start: object = MISSING, step: object = MISSING) -> None:
        first = 0 if start is MISSING else _a_number(start, "start")
        self._step = 1 if step is MISSING else _a_number(step, "step")
        self._native = itertools.count(first, self._step)
        super().__init__(map(to_poop, self._native))

    def __str__(self) -> str:
        # The number `has_next` parked is still the next one.
        if self._peeked is UNPEEKED:
            return repr(self._native)
        parked: Any = to_python(self._peeked)
        return repr(itertools.count(parked, self._step))


@final
class Cycle(_Itertool, name="cycle"):
    __slots__ = ()

    def __init__(self, iterable: object) -> None:
        super().__init__(itertools.cycle(a_collection(iterable, "cycle")))


@final
class Dropwhile(_Itertool, name="dropwhile"):
    __slots__ = ()

    def __init__(self, predicate: object, iterable: object) -> None:
        block = _a_block(predicate, "dropwhile")
        super().__init__(
            itertools.dropwhile(block, a_collection(iterable, "dropwhile"))
        )


@final
class Filterfalse(_Itertool, name="filterfalse"):
    __slots__ = ()

    def __init__(self, predicate: object, iterable: object) -> None:
        # `none` keeps the falsy elements themselves, as `filterfalse(None, …)`
        # does.
        block = None if _is_absent(predicate) else _a_block(predicate, "filterfalse")
        super().__init__(
            itertools.filterfalse(block, a_collection(iterable, "filterfalse"))
        )


@final
class Grouper(_Itertool, name="grouper"):
    """One run of `groupby`: the elements that share a key, in order."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError("grouper has no constructor — groupby answers one")


def _guarding(native: Iterator[Any], lock: threading.RLock) -> Iterator[Any]:
    def step() -> object:
        with lock:
            return next(native)

    return Steps(step)


@final
class Groupby(_Itertool, name="groupby"):
    __slots__ = ()

    def __init__(self, iterable: object, key: object = None) -> None:
        source = a_collection(iterable, "groupby")
        if _is_absent(key):
            native = itertools.groupby(source)
        else:
            native = itertools.groupby(source, guarded(a_key(key, "groupby")))
        # A `groupby` and its groups walk one source and share one state, which
        # free-threaded CPython leaves unguarded: threads that shared one
        # crashed the process.
        lock = threading.RLock()

        def run(key: object, group: Iterator[Object]) -> Tuple:
            return Tuple(_one(key), Grouper._of(_guarding(group, lock)))

        super().__init__(itertools.starmap(run, _guarding(native, lock)))


def _a_bound(value: object, role: str, least: int) -> int | None:
    """One of `islice`'s bounds: `none`, or an int of at least `least`.

    CPython's `Stop argument for islice() must be None or an integer: 0 <= x
    <= sys.maxsize.` spells a call and two operators.
    """
    if _is_absent(value):
        return None
    bound = an_int(value, "islice", role)
    if bound < least:
        raise mirrors.ValueError(
            f"#islice's {role} must be none or an int of at least {least}"
        )
    return bound


@final
class Islice(_Itertool, name="islice"):
    __slots__ = ()

    def __init__(self, iterable: object, *bounds: object) -> None:
        source = a_collection(iterable, "islice")
        if len(bounds) == 1:
            start, stop, step = None, _a_bound(bounds[0], "stop", 0), None
        elif len(bounds) in {2, 3}:
            start = _a_bound(bounds[0], "start", 0)
            stop = _a_bound(bounds[1], "stop", 0)
            step = _a_bound(bounds[2], "step", 1) if len(bounds) == 3 else None
        else:
            raise mirrors.TypeError(
                "#islice takes a collection and a stop, or a start, a stop "
                "and an optional step — write Itertools.islice(xs, 5)"
            )
        super().__init__(itertools.islice(source, start, stop, step))


@final
class Pairwise(_Itertool, name="pairwise"):
    __slots__ = ()

    def __init__(self, iterable: object) -> None:
        super().__init__(
            _tuples(itertools.pairwise(a_collection(iterable, "pairwise")))
        )


@final
class Permutations(_Itertool, name="permutations"):
    __slots__ = ()

    def __init__(self, iterable: object, r: object = None) -> None:
        source = a_collection(iterable, "permutations")
        length = None if _is_absent(r) else _a_length(r, "permutations", "r")
        try:
            native = itertools.permutations(source, length)
        except ValueError as exc:
            reraise_programs_own(exc)
            raise _value_error(exc) from None
        super().__init__(_tuples(native))


@final
class Product(_Itertool, name="product"):
    __slots__ = ()

    def __init__(self, *iterables: object, repeat: Int | MISSING = MISSING) -> None:
        sources = [a_collection(source, "product") for source in iterables]
        times = 1 if repeat is MISSING else an_int(repeat, "product", "repeat")
        try:
            native = itertools.product(*sources, repeat=times)
        except ValueError as exc:
            reraise_programs_own(exc)
            raise _value_error(exc) from None
        super().__init__(_tuples(native))


@final
class Repeat(_Itertool, name="repeat"):
    __slots__ = ("_bounded", "_native", "_object")

    def __init__(self, object: object, times: object = None) -> None:  # noqa: A002 — `itertools.repeat`'s own parameter name
        if _is_absent(times):
            native = itertools.repeat(object)
        else:
            native = itertools.repeat(object, an_int(times, "repeat", "times"))
        self._native = native
        self._object = object
        self._bounded = not _is_absent(times)
        super().__init__(_poop(native))

    def __str__(self) -> str:
        if self._peeked is UNPEEKED or not self._bounded:
            return repr(self._native)
        # The one `has_next` parked is still to come.
        left = operator.length_hint(self._native) + 1
        return repr(itertools.repeat(self._object, left))


def _a_row(row: object) -> Iterable[Object]:
    if not isinstance(row, Iterable):
        raise mirrors.TypeError(
            "#starmap expects a collection of collections, "
            f"got {article(type(row).__name__)} among them"
        )
    return row


@final
class Starmap(_Itertool, name="starmap"):
    __slots__ = ()

    def __init__(self, function: object, iterable: object) -> None:
        block = _a_block(function, "starmap", "a, b")
        super().__init__(
            _poop(
                itertools.starmap(block, map(_a_row, a_collection(iterable, "starmap")))
            )
        )


@final
class Takewhile(_Itertool, name="takewhile"):
    __slots__ = ()

    def __init__(self, predicate: object, iterable: object) -> None:
        block = _a_block(predicate, "takewhile")
        super().__init__(
            itertools.takewhile(block, a_collection(iterable, "takewhile"))
        )


@final
class Tee(_Itertool, name="tee"):
    """One of the independent iterators `tee` answers."""

    __slots__ = ("__weakref__",)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError("tee has no constructor — Itertools.tee answers one")


@final
class ZipLongest(_Itertool, name="zip_longest"):
    __slots__ = ()

    def __init__(self, *iterables: object, fillvalue: object = MISSING) -> None:
        sources = [a_collection(source, "zip_longest") for source in iterables]
        fill = none if fillvalue is MISSING else _one(fillvalue)
        super().__init__(_tuples(itertools.zip_longest(*sources, fillvalue=fill)))


@final
class Itertools(Object, name="Itertools"):
    """Python's `itertools`, as a class: `Itertools.count(1)`.

    Every public name of Python 3.15's `itertools`.
    `tests/test_types/test_itertools.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    accumulate = Accumulate
    batched = Batched
    chain = Chain
    combinations = Combinations
    combinations_with_replacement = CombinationsWithReplacement
    compress = Compress
    count = Count
    cycle = Cycle
    dropwhile = Dropwhile
    filterfalse = Filterfalse
    groupby = Groupby
    islice = Islice
    pairwise = Pairwise
    permutations = Permutations
    product = Product
    repeat = Repeat
    starmap = Starmap
    takewhile = Takewhile
    zip_longest = ZipLongest

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Itertools has no instances — send its functions to the class, "
            "as in Itertools.count(1)"
        )

    @staticmethod
    def tee(iterable: object, n: Int | MISSING = MISSING, /) -> Tuple:
        source = a_collection(iterable, "tee")
        try:
            natives = itertools.tee(
                source, 2 if n is MISSING else an_int(n, "tee", "n")
            )
        except ValueError as exc:
            reraise_programs_own(exc)
            raise _value_error(exc) from None
        return Tuple(*(Tee._of(native) for native in natives))
