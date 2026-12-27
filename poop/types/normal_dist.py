"""`NormalDist`, `statistics.NormalDist` as a POOP object.

Reached as `Statistics.NormalDist`
(`doc/adr/0096-statistics-is-an-injected-class-mirroring-the-statistics-module.md`).
It wraps the native distribution and answers its methods as messages. Its
five read-only properties, `mean`, `median`, `mode`, `stdev` and `variance`,
are read-only attributes, as in Python (`doc/adr/0114-a-python-attribute-is-an-attribute.md`).
"""

import operator
import statistics
from typing import TYPE_CHECKING, Any, Self, cast

from poop.types import mirrors
from poop.types._argument import (
    a_collection,
    a_real_among_floats,
    a_real_or_exact,
    an_int,
)
from poop.types._bridge import to_python
from poop.types._conversion import a_double
from poop.types._hooked import begun, crossing, past
from poop.types._message import article
from poop.types._numeric_compare import _num_value
from poop.types._sentinel import MISSING, NOT_NUMERIC
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.float import Float
from poop.types.list import List
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import NotImplementedType

    from poop.types.boolean import Boolean
    from poop.types.int import Int

    type Real = Int | Float | Boolean


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    # circular: statistics_ imports this module for its attribute.
    from poop.types.statistics_ import answer  # noqa: PLC0415

    return answer(fn, *args, **kwargs)


def _real(value: object, selector: str) -> Any:  # noqa: ANN401 — a native real
    return a_real_among_floats(value, selector)


def _distribution(value: object, selector: str) -> statistics.NormalDist:
    if isinstance(value, NormalDist):
        return value._native
    raise mirrors.TypeError(
        f"#{selector} expects a NormalDist, got {article(type(value).__name__)}"
    )


def _wrapped(dist: statistics.NormalDist) -> NormalDist:
    made = object.__new__(NormalDist)
    made._native = dist
    return made


# What a distribution asks itself for: `quantiles` the inverse, `overlap` each
# one's own probabilities.
_HOOKS = {"cdf": crossing("cdf"), "inv_cdf": crossing("inv_cdf")}


class NormalDist(Object, name="NormalDist"):
    """A normal distribution: `Statistics.NormalDist(100, 15)`."""

    __slots__ = ("_native",)

    _native: statistics.NormalDist

    def __init__(
        self, mu: Real | MISSING = MISSING, sigma: Real | MISSING = MISSING
    ) -> None:
        _answer(
            begun(self, statistics.NormalDist, _HOOKS),
            0.0 if mu is MISSING else a_double(mu, "NormalDist"),
            1.0 if sigma is MISSING else a_real_or_exact(sigma, "NormalDist"),
        )

    @classmethod
    def from_samples(cls, data: object) -> Self:
        samples = [
            a_real_or_exact(v, "from_samples")
            for v in a_collection(data, "from_samples")
        ]
        found = _answer(statistics.NormalDist.from_samples, samples)
        # Python's makes one of the class it is sent to, `__init__` and all.
        return cls(Float(found.mean), Float(found.stdev))

    @property
    def mean(self) -> Float:
        return Float(self._native.mean)

    @property
    def median(self) -> Float:
        return Float(self._native.median)

    @property
    def mode(self) -> Float:
        return Float(self._native.mode)

    @property
    def stdev(self) -> Float:
        return Float(self._native.stdev)

    @property
    def variance(self) -> Float:
        return Float(self._native.variance)

    def samples(self, n: Int, *, seed: object = None) -> List:
        count = an_int(n, "samples", "n")
        source = cast(
            "float | str | bytes | bytearray | None",
            None if _is_absent(seed) else to_python(seed),
        )
        return List(*(Float(x) for x in past(self._native).samples(count, seed=source)))

    def pdf(self, x: Real) -> Float:
        return Float(_answer(past(self._native).pdf, _real(x, "pdf")))

    def cdf(self, x: Real) -> Float:
        return Float(_answer(past(self._native).cdf, _real(x, "cdf")))

    def inv_cdf(self, p: Real) -> Float:
        return Float(_answer(past(self._native).inv_cdf, a_real_or_exact(p, "inv_cdf")))

    def overlap(self, other: NormalDist) -> Float:
        return Float(
            _answer(past(self._native).overlap, _distribution(other, "overlap"))
        )

    def quantiles(self, n: Int | MISSING = MISSING) -> List:
        count = 4 if n is MISSING else an_int(n, "quantiles", "n")
        return List(*(Float(q) for q in _answer(past(self._native).quantiles, count)))

    def zscore(self, x: Real) -> Float:
        return Float(_answer(past(self._native).zscore, _real(x, "zscore")))

    # Arithmetic: a constant shifts or scales the distribution, and two
    # independent distributions add and subtract, as in Python.

    def _arith(
        self,
        other: object,
        op: Callable[[Any, Any], statistics.NormalDist],
        *,
        dist: bool,
        reflected: bool = False,
    ) -> NormalDist | NotImplementedType:
        if dist and isinstance(other, NormalDist):
            value: object = other._native
        else:
            value = _num_value(other)
            if value is NOT_NUMERIC or isinstance(value, complex):
                return NotImplemented
        return _wrapped(
            op(value, self._native) if reflected else op(self._native, value)
        )

    def __add__(self, other: object) -> NormalDist | NotImplementedType:
        return self._arith(other, operator.add, dist=True)

    def __radd__(self, other: object) -> NormalDist | NotImplementedType:
        return self._arith(other, operator.add, dist=False, reflected=True)

    def __sub__(self, other: object) -> NormalDist | NotImplementedType:
        return self._arith(other, operator.sub, dist=True)

    def __rsub__(self, other: object) -> NormalDist | NotImplementedType:
        return self._arith(other, operator.sub, dist=False, reflected=True)

    def __mul__(self, other: object) -> NormalDist | NotImplementedType:
        return self._arith(other, operator.mul, dist=False)

    def __rmul__(self, other: object) -> NormalDist | NotImplementedType:
        return self._arith(other, operator.mul, dist=False, reflected=True)

    def __truediv__(self, other: object) -> NormalDist | NotImplementedType:
        return self._arith(other, operator.truediv, dist=False)

    def __neg__(self) -> NormalDist:
        return _wrapped(-self._native)

    def __pos__(self) -> NormalDist:
        return _wrapped(+self._native)

    def negated(self) -> NormalDist:
        return self.__neg__()

    def positive(self) -> NormalDist:
        return self.__pos__()

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, NormalDist):
            return unequal(other)
        return to_boolean(self._native == other._native)

    def __hash__(self) -> int:
        return hash(self._native)

    def __str__(self) -> str:
        return f"{type(self).__name__}(mu={self._native.mean!r}, sigma={self._native.stdev!r})"
