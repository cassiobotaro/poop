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
from typing import TYPE_CHECKING, Never, cast, final, overload

from poop.types import mirrors
from poop.types._argument import a_collection, a_number, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._message import article
from poop.types._raised import reraise_programs_own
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


def _real(value: object, selector: str) -> int | float:
    return a_number(value, selector, real=True)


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
        raise mirrors.ValueError(str(exc)) from None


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
    if isinstance(value, (List, Tuple)):
        return value._items
    if isinstance(value, (Str, Bytes, ByteArray)):
        return _Elements(value._value)
    if isinstance(value, Range):
        return _Elements(value._range())
    raise mirrors.TypeError(
        f"#{selector} expects a sequence, got {article(type(value).__name__)}"
    )


def _reals(values: object, selector: str) -> list[int | float]:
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


@final
class Random(Object, name="Random"):
    """Python's `random`, as a class: `Random.randint(1, 6)`.

    Every documented function of Python 3.15's `random`. Its undocumented
    constants and its command-line `main` are left out, and so are its
    classes: `Random` has no instances, so it cannot stand for one.
    `tests/test_types/test_random.py` holds the class to `dir(random)`, so a
    function a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Random has no instances — send its functions to the class, "
            "as in Random.randint(1, 6)"
        )

    # Bookkeeping functions.

    @staticmethod
    def seed(a: object = None, version: Int | int = 2) -> NoneClass:
        _answer(_GENERATOR.seed, _seed(a), an_int(version, "seed", "version"))
        return none

    @staticmethod
    def getstate() -> Tuple:
        return to_poop(_GENERATOR.getstate())

    @staticmethod
    def setstate(state: Tuple) -> NoneClass:
        if not isinstance(state, Tuple):
            raise mirrors.TypeError(
                f"#setstate expects a tuple, got {article(type(state).__name__)}"
            )
        # CPython's refusals of a malformed state spell `Random.setstate()` or
        # name its internals (`state vector is the wrong size`); the one thing
        # a program can do about any of them is hand back what it was given.
        try:
            _GENERATOR.setstate(cast("tuple[object, ...]", to_python(state)))
        except (TypeError, ValueError, OverflowError) as exc:
            reraise_programs_own(exc)
            raise mirrors.ValueError(
                "#setstate expects a state that #getstate answered"
            ) from None
        return none

    @staticmethod
    def getrandbits(k: Int, /) -> Int:
        return Int(_GENERATOR.getrandbits(_non_negative(k, "getrandbits", "k")))

    # Functions for bytes.

    @staticmethod
    def randbytes(n: Int) -> Bytes:
        return Bytes(_GENERATOR.randbytes(_non_negative(n, "randbytes", "n")))

    # Functions for integers.

    @staticmethod
    def randrange(start: Int, stop: Int | Absent = None, step: Int | int = 1) -> Int:
        first = an_int(start, "randrange", "start")
        stride = an_int(step, "randrange", "step")
        if _is_absent(stop):
            _span("randrange", 0, first, stride, f"stop {first}")
            return Int(_answer(_GENERATOR.randrange, 0, first, stride))
        last = an_int(stop, "randrange", "stop")
        _span(
            "randrange",
            first,
            last,
            stride,
            f"start {first}, stop {last}, step {stride}",
        )
        return Int(_answer(_GENERATOR.randrange, first, last, stride))

    @staticmethod
    def randint(a: Int, b: Int) -> Int:
        low = an_int(a, "randint", "a")
        high = an_int(b, "randint", "b")
        _span("randint", low, high + 1, 1, f"{low} to {high}")
        return Int(_GENERATOR.randint(low, high))

    # Functions for sequences.

    @staticmethod
    def choice(seq: Object) -> object:
        return _answer(_GENERATOR.choice, _population(seq, "choice"))

    @staticmethod
    def choices(
        population: Object,
        weights: Object | Absent = None,
        *,
        cum_weights: Object | Absent = None,
        k: Int | int = 1,
    ) -> List:
        drawn = _answer(
            _GENERATOR.choices,
            _population(population, "choices"),
            None if _is_absent(weights) else _reals(weights, "choices"),
            cum_weights=(
                None if _is_absent(cum_weights) else _reals(cum_weights, "choices")
            ),
            k=an_int(k, "choices", "k"),
        )
        return List(*drawn)

    @staticmethod
    def sample(population: Object, k: Int, *, counts: Object | Absent = None) -> List:
        drawn = _answer(
            _GENERATOR.sample,
            _population(population, "sample"),
            an_int(k, "sample", "k"),
            counts=None if _is_absent(counts) else _counts(counts, "sample"),
        )
        return List(*drawn)

    @staticmethod
    def shuffle(x: List | ByteArray) -> NoneClass:
        # In place, as `random.shuffle` is, and answering `none` as `sort`
        # and `reverse` do.
        if isinstance(x, List):
            _GENERATOR.shuffle(x._items)
        elif isinstance(x, ByteArray):
            _GENERATOR.shuffle(x._value)
        else:
            kind = article(type(x).__name__)
            raise mirrors.TypeError(
                f"#shuffle expects a list or a bytearray, got {kind}"
            )
        return none

    # Discrete distributions.

    @staticmethod
    def binomialvariate(n: Int | int = 1, p: Real | float = 0.5) -> Int:
        return Int(
            _answer(
                _GENERATOR.binomialvariate,
                an_int(n, "binomialvariate", "n"),
                _real(p, "binomialvariate"),
            )
        )

    # Real-valued distributions.

    @staticmethod
    def random() -> Float:
        return Float(_GENERATOR.random())

    @staticmethod
    def uniform(a: Real, b: Real) -> Float:
        return Float(
            _answer(_GENERATOR.uniform, _real(a, "uniform"), _real(b, "uniform"))
        )

    @staticmethod
    def triangular(
        low: Real | float = 0.0, high: Real | float = 1.0, mode: Real | Absent = None
    ) -> Float:
        return Float(
            _answer(
                _GENERATOR.triangular,
                _real(low, "triangular"),
                _real(high, "triangular"),
                None if _is_absent(mode) else _real(mode, "triangular"),
            )
        )

    @staticmethod
    def betavariate(alpha: Real, beta: Real) -> Float:
        return _two_reals(_GENERATOR.betavariate, alpha, beta, "betavariate")

    @staticmethod
    def expovariate(lambd: Real | float = 1.0) -> Float:
        return Float(_answer(_GENERATOR.expovariate, _real(lambd, "expovariate")))

    @staticmethod
    def gammavariate(alpha: Real, beta: Real) -> Float:
        return _two_reals(_GENERATOR.gammavariate, alpha, beta, "gammavariate")

    @staticmethod
    def gauss(mu: Real | float = 0.0, sigma: Real | float = 1.0) -> Float:
        return _two_reals(_GENERATOR.gauss, mu, sigma, "gauss")

    @staticmethod
    def lognormvariate(mu: Real, sigma: Real) -> Float:
        return _two_reals(_GENERATOR.lognormvariate, mu, sigma, "lognormvariate")

    @staticmethod
    def normalvariate(mu: Real | float = 0.0, sigma: Real | float = 1.0) -> Float:
        return _two_reals(_GENERATOR.normalvariate, mu, sigma, "normalvariate")

    @staticmethod
    def vonmisesvariate(mu: Real, kappa: Real) -> Float:
        return _two_reals(_GENERATOR.vonmisesvariate, mu, kappa, "vonmisesvariate")

    @staticmethod
    def paretovariate(alpha: Real) -> Float:
        return Float(_answer(_GENERATOR.paretovariate, _real(alpha, "paretovariate")))

    @staticmethod
    def weibullvariate(alpha: Real, beta: Real) -> Float:
        return _two_reals(_GENERATOR.weibullvariate, alpha, beta, "weibullvariate")
