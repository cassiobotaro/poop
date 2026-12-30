"""`Statistics`, the injected class that mirrors Python's `statistics` module.

The second stdlib module a program reaches
(`doc/adr/0096-statistics-is-an-injected-class-mirroring-the-statistics-module.md`),
built as `Math` is: its functions are messages of the class, under
`statistics`'s names and with `statistics`'s parameters, and its two classes,
`NormalDist` and `StatisticsError`, are attributes. Each function guards its
arguments' kinds in POOP's words, hands the natives to `statistics`, and
answers a POOP value.
"""

import statistics
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_collection, a_real_or_exact, an_int, text_like
from poop.types._bridge import to_poop, to_python
from poop.types._conversion import a_double
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.block import Block
from poop.types.boolean import Boolean
from poop.types.decimal_ import Decimal
from poop.types.exceptions import NATIVE_TO_POOP, PoopExcMeta
from poop.types.float import Float
from poop.types.fraction import Fraction
from poop.types.int import Int
from poop.types.list import List
from poop.types.normal_dist import NormalDist
from poop.types.object import Object
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.exceptions import Mirror
    from poop.types.none import NoneClass
    from poop.types.string import Str

    type Real = Int | Float | Boolean


# `statistics.StatisticsError` is a `ValueError`, so its mirror is built under
# `ValueError`'s, as `_build` builds the builtin ones: `except_(ValueError, …)`
# catches it, as `except ValueError` does. It is reached as
# `Statistics.StatisticsError`, never as a bare name, so it stays out of
# `MIRRORS`, whose names are the builtins a program writes.
StatisticsError = cast(
    "type[Mirror]",
    PoopExcMeta(
        "StatisticsError",
        (mirrors.ValueError, statistics.StatisticsError),
        {
            "_native": statistics.StatisticsError,
            "__module__": "builtins",
            "__slots__": (),
        },
    ),
)
NATIVE_TO_POOP[statistics.StatisticsError] = StatisticsError


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — statistics' answers are generic over the data
    """`fn`'s answer, with a refusal raised as its mirror.

    `statistics`'s sentences name the function, never a call —
    `mean requires at least one data point`, `n must be at least 1` — so they
    pass through unchanged (ADR 38); only the class becomes the one `except_`
    catches.
    """
    try:
        return fn(*args, **kwargs)
    except statistics.StatisticsError as exc:
        reraise_programs_own(exc)
        raise StatisticsError(str(exc)) from None
    except ZeroDivisionError as exc:
        reraise_programs_own(exc)
        raise mirrors.ZeroDivisionError(str(exc)) from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def a_real(value: object, selector: str) -> Any:  # noqa: ANN401 — a native real
    # A `Decimal` or a `Fraction` too: `statistics` keeps their kind (ADR 247).
    return a_real_or_exact(value, selector)


def reals(values: object, selector: str) -> list[Any]:
    return [a_real(v, selector) for v in a_collection(values, selector)]


def _elements(values: object, selector: str) -> list[object]:
    return [to_python(v) for v in a_collection(values, selector)]


def _ordered(fn: Callable[..., Any], data: object, selector: str) -> Any:  # noqa: ANN401 — an element of the data
    # CPython answers `'<' not supported between instances of 'str' and 'int'`,
    # an operator and Python's word for a class.
    try:
        return answer(fn, _elements(data, selector))
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(
            f"#{selector} expects elements that can be ordered among themselves"
        ) from None


def _middle(items: list[Object], keys: list[Any], *, low: bool) -> Object:
    """The element itself, of whatever class it is, whose key is in the middle."""
    order = sorted(range(len(keys)), key=keys.__getitem__)
    return items[order[(len(order) - low) // 2]]


def _a_middle(
    fn: Callable[..., Any], data: object, selector: str, *, low: bool
) -> Object:
    items = list(a_collection(data, selector))
    # Asked for the refusal of no data and of elements with no order.
    _ordered(fn, items, selector)
    return _middle(items, [to_python(item) for item in items], low=low)


class _Term:
    """An element that is not a number, such as a `TimeDelta`.

    `statistics` averages whatever adds, and multiplies and divides by an
    `int`; its own are natives, which a POOP object is not divided by.
    """

    __slots__ = ("value",)

    def __init__(self, value: Any) -> None:  # noqa: ANN401 — any object of the program's
        self.value = value

    def __lt__(self, other: _Term) -> bool:
        return bool(self.value < other.value)

    def __add__(self, other: _Term) -> _Term:
        return _Term(self.value + other.value)

    def __mul__(self, count: int) -> _Term:
        return _Term(self.value * Int(count))

    def __truediv__(self, count: int) -> _Term:
        return _Term(self.value / Int(count))


def _is_a_number(value: object) -> bool:
    return isinstance(value, (Int, Float, Decimal, Fraction, bool, Boolean))


def _terms(items: list[Object], selector: str) -> list[_Term]:
    # Asked for the refusal of elements with no order.
    _ordered(sorted, items, selector)
    return [_Term(item) for item in items]


def _weights(weights: object, selector: str) -> list[int | float] | None:
    return None if _is_absent(weights) else reals(weights, selector)


def _optional_real(value: object, selector: str) -> int | float | None:
    return None if _is_absent(value) else a_real(value, selector)


def _word(value: object, selector: str) -> str:
    return text_like(value, selector, "a str", (str,))


@final
class LinearRegression(Tuple, name="LinearRegression"):
    """What `linear_regression` answers: a pair that names its two parts.

    `statistics.LinearRegression` is a named tuple, so it is a `tuple` here
    too — `slope, intercept = Statistics.linear_regression(x, y)` takes it
    apart — and its fields are attributes, as a named tuple's are.
    """

    __slots__ = ()

    @property
    def slope(self) -> Object:
        return self._items[0]

    @property
    def intercept(self) -> Object:
        return self._items[1]

    def __str__(self) -> str:
        return f"{type(self).__name__}(slope={self.slope}, intercept={self.intercept})"

    def __repr__(self) -> str:
        return str(self)


@final
class Statistics(Object, name="Statistics"):
    """Python's `statistics`, as a class: `Statistics.mean([1, 2, 3])`.

    Every name in Python 3.15's `statistics.__all__`.
    `tests/test_types/test_statistics.py` holds the class to it, so a function
    a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    NormalDist = NormalDist
    StatisticsError = StatisticsError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Statistics has no instances — send its functions to the class, "
            "as in Statistics.mean([1, 2, 3])"
        )

    # Averages and measures of central location.

    @staticmethod
    def mean(data: object, /) -> Object:
        return to_poop(answer(statistics.mean, reals(data, "mean")))

    @staticmethod
    def fmean(data: object, /, weights: object = None) -> Float:
        return Float(
            answer(
                statistics.fmean,
                reals(data, "fmean"),
                _weights(weights, "fmean"),
            )
        )

    @staticmethod
    def geometric_mean(data: object, /) -> Float:
        return Float(answer(statistics.geometric_mean, reals(data, "geometric_mean")))

    @staticmethod
    def harmonic_mean(data: object, /, weights: object = None) -> Object:
        return to_poop(
            answer(
                statistics.harmonic_mean,
                reals(data, "harmonic_mean"),
                _weights(weights, "harmonic_mean"),
            )
        )

    @staticmethod
    def kde(
        data: object,
        /,
        h: Real,
        kernel: Str | MISSING = MISSING,
        *,
        cumulative: Boolean | NoneClass | None = None,
    ) -> Block[[Real], Float]:
        estimate = answer(
            statistics.kde,
            reals(data, "kde"),
            a_real(h, "kde"),
            "normal" if kernel is MISSING else _word(kernel, "kde"),
            cumulative=_unwrap_bool(cumulative, False),
        )

        def density(x: Real) -> Float:
            return Float(answer(estimate, a_real(x, "kde")))

        return Block(density)

    @staticmethod
    def kde_random(
        data: object,
        /,
        h: Real,
        kernel: Str | MISSING = MISSING,
        *,
        seed: object = None,
    ) -> Block[[], Float]:
        draw = answer(
            statistics.kde_random,
            reals(data, "kde_random"),
            a_real(h, "kde_random"),
            "normal" if kernel is MISSING else _word(kernel, "kde_random"),
            seed=None if _is_absent(seed) else to_python(seed),
        )

        def sample() -> Float:
            return Float(draw())

        return Block(sample)

    @staticmethod
    def median(data: object, /) -> Object:
        items = list(a_collection(data, "median"))
        if not all(map(_is_a_number, items)):
            middle = answer(statistics.median, _terms(items, "median"))
            return cast("Object", middle.value)
        numbers = [a_real(item, "median") for item in items]
        halfway = answer(statistics.median, numbers)
        if len(items) % 2:
            return _middle(items, numbers, low=True)
        return to_poop(halfway)

    @staticmethod
    def median_low(data: object, /) -> Object:
        return _a_middle(statistics.median_low, data, "median_low", low=True)

    @staticmethod
    def median_high(data: object, /) -> Object:
        return _a_middle(statistics.median_high, data, "median_high", low=False)

    @staticmethod
    def median_grouped(data: object, /, interval: Real | MISSING = MISSING) -> Float:
        width = 1.0 if interval is MISSING else a_double(interval, "median_grouped")
        return Float(
            answer(statistics.median_grouped, reals(data, "median_grouped"), width)
        )

    @staticmethod
    def mode(data: object, /) -> Object:
        return cast("Object", answer(statistics.mode, a_collection(data, "mode")))

    @staticmethod
    def multimode(data: object, /) -> Object:
        return List(*answer(statistics.multimode, a_collection(data, "multimode")))

    @staticmethod
    def quantiles(
        data: object,
        /,
        *,
        n: Int | MISSING = MISSING,
        method: Str | MISSING = MISSING,
    ) -> Object:
        items = list(a_collection(data, "quantiles"))
        numbers = all(map(_is_a_number, items))
        cuts = answer(
            statistics.quantiles,
            reals(items, "quantiles") if numbers else _terms(items, "quantiles"),
            n=4 if n is MISSING else an_int(n, "quantiles", "n"),
            method="exclusive" if method is MISSING else _word(method, "quantiles"),
        )
        return to_poop(cuts) if numbers else List(*(cut.value for cut in cuts))

    # Measures of spread.

    @staticmethod
    def pstdev(data: object, /, mu: object = None) -> Object:
        return to_poop(
            answer(
                statistics.pstdev,
                reals(data, "pstdev"),
                _optional_real(mu, "pstdev"),
            )
        )

    @staticmethod
    def pvariance(data: object, /, mu: object = None) -> Object:
        return to_poop(
            answer(
                statistics.pvariance,
                reals(data, "pvariance"),
                _optional_real(mu, "pvariance"),
            )
        )

    @staticmethod
    def stdev(data: object, /, xbar: object = None) -> Object:
        return to_poop(
            answer(
                statistics.stdev,
                reals(data, "stdev"),
                _optional_real(xbar, "stdev"),
            )
        )

    @staticmethod
    def variance(data: object, /, xbar: object = None) -> Object:
        return to_poop(
            answer(
                statistics.variance,
                reals(data, "variance"),
                _optional_real(xbar, "variance"),
            )
        )

    # Statistics for relations between two inputs.

    @staticmethod
    def covariance(x: object, y: object, /) -> Float:
        return Float(
            answer(
                statistics.covariance, reals(x, "covariance"), reals(y, "covariance")
            )
        )

    @staticmethod
    def correlation(
        x: object, y: object, /, *, method: Str | MISSING = MISSING
    ) -> Float:
        return Float(
            answer(
                statistics.correlation,
                reals(x, "correlation"),
                reals(y, "correlation"),
                method="linear" if method is MISSING else _word(method, "correlation"),
            )
        )

    @staticmethod
    def linear_regression(
        x: object,
        y: object,
        /,
        *,
        proportional: Boolean | NoneClass | None = None,
    ) -> LinearRegression:
        slope, intercept = answer(
            statistics.linear_regression,
            reals(x, "linear_regression"),
            reals(y, "linear_regression"),
            proportional=_unwrap_bool(proportional, False),
        )
        return LinearRegression(Float(slope), Float(intercept))
