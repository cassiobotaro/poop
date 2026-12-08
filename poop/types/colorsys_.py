"""`Colorsys`, the injected class that mirrors Python's `colorsys` module.

Built as `Math` is
(`doc/adr/0120-colorsys-is-an-injected-class-mirroring-the-colorsys-module.md`):
its conversions are messages of the class, under `colorsys`'s names and with
`colorsys`'s parameters. Each takes three real numbers and answers a POOP
`tuple` of the three `colorsys` answers.
"""

import colorsys
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import a_number
from poop.types._bridge import to_poop
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.float import Float
    from poop.types.int import Int
    from poop.types.tuple import Tuple

    type Real = Int | Float | Boolean


def _converted(
    fn: Callable[[float, float, float], tuple[float, float, float]],
    selector: str,
    *coordinates: object,
) -> Tuple:
    # `to_poop` keeps the kind of each coordinate `colorsys` answers: it hands
    # back an `int` it was given (`rgb_to_hsv(1, 0, 0)` answers `v` as `1`).
    a, b, c = (a_number(value, selector, real=True) for value in coordinates)
    return to_poop(fn(a, b, c))


@final
class Colorsys(Object, name="Colorsys"):
    """Python's `colorsys`, as a class: `Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)`.

    Every name in Python 3.15's `colorsys.__all__`.
    `tests/test_types/test_colorsys.py` holds the class to it, so a function a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Colorsys has no instances — send its functions to the class, "
            "as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)"
        )

    @staticmethod
    def rgb_to_yiq(r: Real, g: Real, b: Real) -> Tuple:
        return _converted(colorsys.rgb_to_yiq, "rgb_to_yiq", r, g, b)

    @staticmethod
    def yiq_to_rgb(y: Real, i: Real, q: Real) -> Tuple:
        return _converted(colorsys.yiq_to_rgb, "yiq_to_rgb", y, i, q)

    @staticmethod
    def rgb_to_hls(r: Real, g: Real, b: Real) -> Tuple:
        return _converted(colorsys.rgb_to_hls, "rgb_to_hls", r, g, b)

    @staticmethod
    def hls_to_rgb(h: Real, l: Real, s: Real) -> Tuple:  # noqa: E741 — colorsys's name
        return _converted(colorsys.hls_to_rgb, "hls_to_rgb", h, l, s)

    @staticmethod
    def rgb_to_hsv(r: Real, g: Real, b: Real) -> Tuple:
        return _converted(colorsys.rgb_to_hsv, "rgb_to_hsv", r, g, b)

    @staticmethod
    def hsv_to_rgb(h: Real, s: Real, v: Real) -> Tuple:
        return _converted(colorsys.hsv_to_rgb, "hsv_to_rgb", h, s, v)
