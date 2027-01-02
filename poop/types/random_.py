"""`Random`, the injected class that mirrors Python's `random` module.

The second stdlib module a program reaches
(`doc/adr/0095-random-is-an-injected-class-mirroring-the-random-module.md`),
built as `Math` is: its functions are messages of the class, under `random`'s
names and with `random`'s parameters. Each guards its arguments' kinds in
POOP's words, hands the natives to one generator private to POOP, and answers
a POOP value.
"""

import random
from collections.abc import Sequence
from random import Random as NativeRandom
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, final, overload

from poop.types import mirrors
from poop.types._argument import a_collection, a_real_among_floats, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._mapping import _MappingMixin
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._taken import positions
from poop.types._unequal import overrides
from poop.types._unwrap import _is_absent, _searched
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.float import Float
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.range import Range
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass

    type Real = Int | Float | Boolean
    type Absent = NoneClass | None


# Private to POOP, so a program's `Random.seed` neither perturbs nor is
# perturbed by the host's `random` module, which the interpreter and its test
# suite share. One per process, as `random`'s own module generator is. Not for
# secrets, as `random`'s is not: POOP mirrors `random`, not `secrets`.
_GENERATOR = random.Random()  # noqa: S311


def _real(value: object, selector: str) -> Any:  # noqa: ANN401 — a native real
    return a_real_among_floats(value, selector)


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with a value refusal raised as its mirror.

    `random`'s sentences name no construct POOP forbids — `Cannot choose from
    an empty sequence`, `Sample larger than population or is negative` — so
    they pass through unchanged (ADR 38); only the class becomes the one
    `except_` catches. The two that spell a call are checked before the call
    is made, in `_span`.
    """
    try:
        return fn(*args, **kwargs)
    except ZeroDivisionError as exc:
        reraise_programs_own(exc)
        raise mirrors.ZeroDivisionError(str(exc)) from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None
    except IndexError as exc:
        reraise_programs_own(exc)
        raise mirrors.IndexError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _span(selector: str, start: int, stop: int, step: int, bounds: str) -> None:
    """Refuse an empty or zero-step range before `random` words it.

    CPython answers `empty range in randrange(5, 4)` and `zero step for
    randrange()`: the function spelt as a call, and under `randrange`'s name
    even when the program sent `randint`.
    """
    if step == 0:
        raise mirrors.ValueError(f"#{selector}'s step must not be zero")
    if not range(start, stop, step):
        raise mirrors.ValueError(f"#{selector}'s range is empty: {bounds}")


class _Elements(Sequence[object]):
    """A native sequence read as POOP values, one element at a time.

    Lazy, so `Random.choice(range(10 ** 12))` indexes the range rather than
    building it, as `random.choice` does on a native range.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Sequence[object]) -> None:
        self._native = native

    def __len__(self) -> int:
        return len(self._native)

    @overload
    def __getitem__(self, index: int) -> object: ...
    @overload
    def __getitem__(self, index: slice) -> Sequence[object]: ...
    def __getitem__(self, index: int | slice) -> object:
        return to_poop(self._native[index])


def _population(value: object, selector: str) -> Sequence[object]:
    """The elements `choice`, `choices` and `sample` draw from.

    A `list` or a `tuple` hands over the elements it holds, so the one drawn
    is that element and not a copy. A `set` or a `dict` is refused, as
    Python 3.11+ refuses it: neither has an order to draw a position from.
    """
    if isinstance(value, (Str, Bytes, ByteArray)):
        return _Elements(value._value)
    if isinstance(value, Range):
        return _Elements(value._range())
    if (given := positions(value)) is not None:
        return given
    raise mirrors.TypeError(
        f"#{selector} expects a sequence, got {article(type(value).__name__)}"
    )


def _exchanges(value: object) -> bool:
    # The class is not asked: it understands no message of its instances'.
    return not isinstance(value, _MappingMixin) and all(
        hasattr(value, message) for message in ("at", "at_put", "len")
    )


class _Exchanged:
    """A sequence as `random.shuffle` asks it: its length, and two at a time."""

    def __init__(self, poop: Any) -> None:  # noqa: ANN401 — whatever `_exchanges`
        self._poop = poop

    def __len__(self) -> int:
        return int(self._poop.len())

    def __getitem__(self, index: int) -> object:
        return self._poop.at(Int(index))

    def __setitem__(self, index: int, value: object) -> None:
        self._poop.at_put(Int(index), value)


def _reals(values: object, selector: str) -> list[Any]:
    return [_real(v, selector) for v in a_collection(values, selector)]


def _counts(values: object, selector: str) -> list[int]:
    return [an_int(v, selector, "count") for v in a_collection(values, selector)]


def _two_reals(
    fn: Callable[[float, float], float], a: object, b: object, selector: str
) -> Float:
    return Float(_answer(fn, _real(a, selector), _real(b, selector)))


_SEED_KINDS = "none, an int, a float, a str, a bytes or a bytearray"


def _non_negative(value: object, selector: str, role: str) -> int:
    # CPython: `Cannot convert negative int`, which names neither the message
    # nor the argument.
    n = an_int(value, selector, role)
    if n < 0:
        raise mirrors.ValueError(f"#{selector}'s {role} must be non-negative, got {n}")
    return n


def _seed(value: object) -> int | float | str | bytes | bytearray | None:
    if _is_absent(value):
        return None
    raw = _searched(value)
    if isinstance(raw, int | float | str | bytes | bytearray):
        return raw
    raise mirrors.TypeError(
        f"#seed expects {_SEED_KINDS}, got {article(type(value).__name__)}"
    )


# What `random`'s functions send to their own generator, so an override of one
# changes the rest: `uniform` draws from `random`, `randint` from `getrandbits`.
_HOOKS = (
    "seed",
    "random",
    "getrandbits",
    "normalvariate",
    "gammavariate",
    "binomialvariate",
    "sample",
    "getstate",
    "setstate",
)


class _Hooked(NativeRandom):
    """A native generator that sends what a program's class overrides to it."""

    owner: RandomGenerator | None = None
    _kind: ClassVar[type[NativeRandom]] = NativeRandom


def _seen(native: object) -> object:
    # The positions `sample` draws from when it is given `counts`.
    if isinstance(native, range):
        return Range._from_native(native)
    return to_poop(native)


def _hook(name: str) -> Callable[..., object]:
    def send(self: _Hooked, *args: object, **named: object) -> object:
        if self.owner is None:
            # `random` seeds a generator as it makes it; the program's `seed`
            # is sent by `__init__`, once there is an object to send it to.
            return None
        if not overrides(self.owner, name):
            return getattr(self._kind, name)(self, *args, **named)
        message = getattr(self.owner, name)
        given = {key: _seen(value) for key, value in named.items()}
        return to_python(message(*map(_seen, args), **given))

    return send


def _engine_for(cls: type[RandomGenerator]) -> type[NativeRandom]:
    """The native class behind `cls`: `random`'s, with the program's overrides.

    `random` picks how it draws an integer from the more derived of
    `getrandbits` and `random`, and reads its own classes to tell; the
    program's are read here for it.
    """
    if cls.__module__ != "__main__":
        return cls._kind
    drawn = next(
        name
        for klass in cls.__mro__
        for name in ("getrandbits", "random")
        if name in vars(klass)
    )
    # Every one is a hook, for a program may set it on the generator it made.
    hooks: dict[str, object] = {name: _hook(name) for name in _HOOKS}
    hooks["_kind"] = cls._kind
    hooks["_randbelow"] = (
        NativeRandom._randbelow_with_getrandbits  # ty: ignore[missing-attribute]
        if drawn == "getrandbits"
        else NativeRandom._randbelow_without_getrandbits  # ty: ignore[missing-attribute]
    )
    return type(cls.__name__, (_Hooked, cls._kind), hooks)


class RandomGenerator(Object, name="Random"):
    """Python's `random.Random`, a generator of its own: `Random.Random(42)`.

    It answers every function of `random` as a message, drawn from its own
    state, as Python's instance does. `Random`'s class-side messages are this
    class's, sent to the one generator private to POOP
    (`doc/adr/0295-random-random-and-systemrandom-are-generators-a-program-holds.md`).
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: NativeRandom

    _kind: ClassVar[type[NativeRandom]] = random.Random
    _engine: ClassVar[type[NativeRandom]] = random.Random

    def __init_subclass__(cls, **kwargs: Any) -> None:  # noqa: ANN401 — passed through to Object's
        super().__init_subclass__(**kwargs)
        cls._engine = _engine_for(cls)

    def __new__(cls, *_args: object, **_kwargs: object) -> Self:
        # Made here rather than in `__init__`, which a subclass may write
        # without sending the inherited one, as in Python.
        made = object.__new__(cls)
        made._native = cls._engine()
        if isinstance(made._native, _Hooked):
            made._native.owner = made
        return made

    def __init__(self, x: object = None) -> None:
        self._native.seed(_seed(x))

    def _own(self, name: str) -> Callable[..., Any]:
        """`random`'s own `name`, past any override of the program's.

        The override answers where `random` itself sends the message; this
        class's method is what the override's `super()` reaches.
        """
        return getattr(self._kind, name).__get__(self._native)

    @classmethod
    def _of(cls, native: NativeRandom) -> RandomGenerator:
        made = object.__new__(cls)
        made._native = native
        return made

    # A copy draws from a state of its own, as Python's does; the state is
    # the native's, which `copy` and `pickle` hand back as it was.

    def __reduce__(self) -> tuple[object, ...]:
        return (type(self), (), self._own("getstate")())

    def __setstate__(self, state: object) -> None:
        self._own("setstate")(to_python(state))

    # Bookkeeping functions.

    def seed(self, a: object = None, version: Int | int = 2) -> NoneClass:
        _answer(self._own("seed"), _seed(a), an_int(version, "seed", "version"))
        return none

    def getstate(self) -> Tuple:
        return to_poop(self._own("getstate")())

    def setstate(self, state: Tuple) -> NoneClass:
        if not isinstance(state, Tuple):
            raise mirrors.TypeError(
                f"#setstate expects a tuple, got {article(type(state).__name__)}"
            )
        # CPython's refusals of a malformed state spell `Random.setstate()` or
        # name its internals (`state vector is the wrong size`); the one thing
        # a program can do about any of them is hand back what it was given.
        try:
            self._own("setstate")(cast("tuple[object, ...]", to_python(state)))
        except (TypeError, ValueError, OverflowError) as exc:
            reraise_programs_own(exc)
            raise mirrors.ValueError(
                "#setstate expects a state that #getstate answered"
            ) from None
        return none

    def getrandbits(self, k: Int, /) -> Int:
        return Int(self._own("getrandbits")(_non_negative(k, "getrandbits", "k")))

    # Functions for bytes.

    def randbytes(self, n: Int) -> Bytes:
        return Bytes(self._own("randbytes")(_non_negative(n, "randbytes", "n")))

    # Functions for integers.

    def randrange(
        self, start: Int, stop: Int | Absent = None, step: Int | int = 1
    ) -> Int:
        first = an_int(start, "randrange", "start")
        stride = an_int(step, "randrange", "step")
        if _is_absent(stop):
            if stride != 1:
                raise mirrors.TypeError(
                    "#randrange takes a step other than 1 only beside a stop, "
                    "and was sent a start alone"
                )
            _span("randrange", 0, first, stride, f"stop {first}")
            return Int(_answer(self._own("randrange"), 0, first, stride))
        last = an_int(stop, "randrange", "stop")
        _span(
            "randrange",
            first,
            last,
            stride,
            f"start {first}, stop {last}, step {stride}",
        )
        return Int(_answer(self._own("randrange"), first, last, stride))

    def randint(self, a: Int, b: Int) -> Int:
        low = an_int(a, "randint", "a")
        high = an_int(b, "randint", "b")
        _span("randint", low, high + 1, 1, f"{low} to {high}")
        return Int(self._own("randint")(low, high))

    # Functions for sequences.

    def choice(self, seq: Object) -> object:
        return _answer(self._own("choice"), _population(seq, "choice"))

    def choices(
        self,
        population: Object,
        weights: Object | Absent = None,
        *,
        cum_weights: Object | Absent = None,
        k: Int | int = 1,
    ) -> List:
        drawn = _answer(
            self._own("choices"),
            _population(population, "choices"),
            None if _is_absent(weights) else _reals(weights, "choices"),
            cum_weights=(
                None if _is_absent(cum_weights) else _reals(cum_weights, "choices")
            ),
            k=an_int(k, "choices", "k"),
        )
        return List(*drawn)

    def sample(
        self, population: Object, k: Int, *, counts: Object | Absent = None
    ) -> List:
        drawn = _answer(
            self._own("sample"),
            _population(population, "sample"),
            an_int(k, "sample", "k"),
            counts=None if _is_absent(counts) else _counts(counts, "sample"),
        )
        return List(*drawn)

    def shuffle(self, x: object) -> NoneClass:
        # In place, as `random.shuffle` is, and answering `none` as `sort`
        # and `reverse` do.
        if isinstance(x, List):
            held: Any = x._items
        elif isinstance(x, ByteArray):
            held = x._value
        elif _exchanges(x):
            held = _Exchanged(x)
        else:
            kind = article(type(x).__name__)
            raise mirrors.TypeError(
                f"#shuffle expects a sequence that can change, got {kind}"
            )
        self._own("shuffle")(held)
        return none

    # Discrete distributions.

    def binomialvariate(self, n: Int | int = 1, p: Real | float = 0.5) -> Int:
        return Int(
            _answer(
                self._own("binomialvariate"),
                an_int(n, "binomialvariate", "n"),
                _real(p, "binomialvariate"),
            )
        )

    # Real-valued distributions.

    def random(self) -> Float:
        return Float(self._own("random")())

    def uniform(self, a: Real, b: Real) -> Float:
        return Float(
            _answer(self._own("uniform"), _real(a, "uniform"), _real(b, "uniform"))
        )

    def triangular(
        self,
        low: Real | float = 0.0,
        high: Real | float = 1.0,
        mode: Real | Absent = None,
    ) -> Float:
        return Float(
            _answer(
                self._own("triangular"),
                _real(low, "triangular"),
                _real(high, "triangular"),
                None if _is_absent(mode) else _real(mode, "triangular"),
            )
        )

    def betavariate(self, alpha: Real, beta: Real) -> Float:
        return _two_reals(self._own("betavariate"), alpha, beta, "betavariate")

    def expovariate(self, lambd: Real | float = 1.0) -> Float:
        return Float(_answer(self._own("expovariate"), _real(lambd, "expovariate")))

    def gammavariate(self, alpha: Real, beta: Real) -> Float:
        return _two_reals(self._own("gammavariate"), alpha, beta, "gammavariate")

    def gauss(self, mu: Real | float = 0.0, sigma: Real | float = 1.0) -> Float:
        return _two_reals(self._own("gauss"), mu, sigma, "gauss")

    def lognormvariate(self, mu: Real, sigma: Real) -> Float:
        return _two_reals(self._own("lognormvariate"), mu, sigma, "lognormvariate")

    def normalvariate(self, mu: Real | float = 0.0, sigma: Real | float = 1.0) -> Float:
        return _two_reals(self._own("normalvariate"), mu, sigma, "normalvariate")

    def vonmisesvariate(self, mu: Real, kappa: Real) -> Float:
        return _two_reals(self._own("vonmisesvariate"), mu, kappa, "vonmisesvariate")

    def paretovariate(self, alpha: Real) -> Float:
        return Float(_answer(self._own("paretovariate"), _real(alpha, "paretovariate")))

    def weibullvariate(self, alpha: Real, beta: Real) -> Float:
        return _two_reals(self._own("weibullvariate"), alpha, beta, "weibullvariate")


@final
class SystemRandomGenerator(RandomGenerator, name="SystemRandom"):
    """Python's `random.SystemRandom`: draws from the system's entropy source.

    It has no state, so `seed` does nothing and `getstate` and `setstate` are
    refused, as Python's are.
    """

    __slots__ = ()
    _kind = random.SystemRandom
    _engine = random.SystemRandom

    def getstate(self) -> Tuple:
        raise mirrors.NotImplementedError("System entropy source does not have state.")

    def setstate(self, state: Tuple) -> NoneClass:
        del state
        raise mirrors.NotImplementedError("System entropy source does not have state.")


# The generator `Random`'s class-side messages draw from.
_MODULE = RandomGenerator._of(_GENERATOR)


@final
class Random(Object, name="Random"):
    """Python's `random`, as a class: `Random.randint(1, 6)`.

    Every documented function of Python 3.15's `random`, sent to the class and
    drawn from one generator private to POOP, and its two generator classes,
    `Random.Random` and `Random.SystemRandom`, as attributes. Its undocumented
    constants and its command-line `main` are left out.
    `tests/test_types/test_random.py` holds the class to `dir(random)`, so a
    function a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    Random = RandomGenerator
    SystemRandom = SystemRandomGenerator

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Random has no instances — send its functions to the class, "
            "as in Random.randint(1, 6), or make a generator with Random.Random(42)"
        )


for _name in [name for name in vars(RandomGenerator) if name[:1] != "_"]:
    type.__setattr__(Random, _name, staticmethod(getattr(_MODULE, _name)))
