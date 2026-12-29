"""`Timeit`, the injected class that mirrors Python's `timeit` module.

Built as `Sched` is
(`doc/adr/0192-timeit-is-an-injected-class-mirroring-the-timeit-module.md`):
the module's functions and its `Timer` are attributes of the class. A `Timer`
wraps the native one, so the loop, the disabled garbage collector and the
arithmetic are CPython's. What it times is a block, never code in a string:
a string would be `exec`, which POOP bans.
"""

import timeit
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_block, an_int
from poop.types._hooked import begun, crossing, past
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.block import Block
from poop.types.float import Float
from poop.types.int import Int
from poop.types.list import List
from poop.types.object import Object
from poop.types.time_ import perf_counter
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable


def _code(value: object, selector: str, role: str) -> Callable[[], object] | str:
    # An absent statement is Python's own default, `"pass"`: the one string
    # that reaches the native, and no program wrote it.
    if _is_absent(value):
        return "pass"
    return a_block(value, selector, f"a block as its {role}", spelt="lambda: …")


def _no_globals(value: object, selector: str) -> None:
    # `globals` is the namespace a string statement runs in. A block already
    # sees the names around it, so there is nothing for it to hold.
    if not _is_absent(value):
        raise mirrors.TypeError(
            f"#{selector}'s globals must be none — a block already sees its names"
        )


def _number(value: object, selector: str, role: str) -> int | float:
    raw = _faithful(value)
    if isinstance(raw, int | float) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a number, got {article(type(value).__name__)}"
    )


# Python's defaults, `timeit.default_number` and `timeit.default_repeat`,
# which the type stubs do not list; `tests/test_types/test_timeit.py` holds
# them to the module's.
_NUMBER = 1_000_000
_REPEAT = 5


# `repeat` and `autorange` time by what `timeit` answers.
_HOOKS = {"timeit": crossing("timeit")}


@final
class Timer(Object, name="Timer"):
    """A block and the clock that times it: `Timeit.Timer(lambda: …)`.

    The clock is `Timeit.default_timer`, `Time.perf_counter`, unless the
    program passes a block of its own that answers a number.
    """

    __slots__ = ("__weakref__", "_native", "_timer")

    # `timeit` names the message in this class.
    _native: Any

    def __init__(
        self,
        stmt: object = None,
        setup: object = None,
        timer: object = None,
        globals: object = None,  # noqa: A002 — Python's parameter name
    ) -> None:
        self._build(stmt, setup, timer, globals, "Timer")

    @classmethod
    def _for(
        cls,
        stmt: object,
        setup: object,
        timer: object,
        globals: object,  # noqa: A002 — Python's parameter name
        selector: str,
    ) -> Timer:
        # `Timeit.timeit` and `Timeit.repeat` build a timer too; a refusal
        # names the message the program sent, not `Timer`.
        built = object.__new__(cls)
        built._build(stmt, setup, timer, globals, selector)
        return built

    def _build(
        self,
        stmt: object,
        setup: object,
        timer: object,
        globals: object,  # noqa: A002 — Python's parameter name
        selector: str,
    ) -> None:
        _no_globals(globals, selector)
        self._timer: Callable[..., object] = (
            Block(perf_counter)
            if _is_absent(timer)
            else a_block(timer, selector, "a clock as its timer", spelt="lambda: …")
        )
        begun(self, timeit.Timer, _HOOKS)(
            _code(stmt, selector, "stmt"), _code(setup, selector, "setup"), self._now
        )

    def _now(self) -> int | float:
        value = self._timer()
        answer = _faithful(value)
        if isinstance(answer, int | float) and not isinstance(answer, bool):
            return answer
        raise mirrors.TypeError(
            f"the timer must answer a number, got {article(type(value).__name__)}"
        )

    def timeit(self, number: object = _NUMBER) -> Float:
        count = an_int(number, "timeit", "number")
        return Float(float(past(self._native).timeit(count)))

    def repeat(
        self,
        repeat: object = _REPEAT,
        number: object = _NUMBER,
    ) -> List:
        times = past(self._native).repeat(
            an_int(repeat, "repeat", "repeat"), an_int(number, "repeat", "number")
        )
        return List(*(Float(float(t)) for t in times))

    def autorange(self, callback: object = None, target_time: object = 0.2) -> Tuple:
        # Python calls the callback after each try with the count and the
        # time it took; a block here, given POOP numbers.
        report = (
            None
            if _is_absent(callback)
            else a_block(callback, "autorange", spelt="lambda number, time_taken: …")
        )

        def _callback(count: int, taken: float) -> None:
            if report is not None:
                report(Int(count), Float(float(taken)))

        count, taken = past(self._native).autorange(
            _callback, _number(target_time, "autorange", "target_time")
        )
        return Tuple(Int(count), Float(float(taken)))


@final
class Timeit(Object, name="Timeit"):
    """Python's `timeit`, as a class: `Timeit.timeit(lambda: …, number=1000)`.

    `Timer`, `timeit`, `repeat` and `default_timer`, the four names in Python
    3.15's `timeit.__all__`, as attributes. `tests/test_types/test_timeit.py`
    holds the class to them, so a name a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    Timer = Timer

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Timeit has no instances — send its names to the class, "
            "as in Timeit.timeit(lambda: 2 ** 10, number=1000)"
        )

    @staticmethod
    def default_timer() -> Float:
        return perf_counter()

    @staticmethod
    def timeit(
        stmt: object = None,
        setup: object = None,
        timer: object = None,
        number: object = _NUMBER,
        globals: object = None,  # noqa: A002 — Python's parameter name
    ) -> Float:
        return Timer._for(stmt, setup, timer, globals, "timeit").timeit(number)

    @staticmethod
    def repeat(  # noqa: PLR0913, PLR0917 — Python's own six parameters
        stmt: object = None,
        setup: object = None,
        timer: object = None,
        repeat: object = _REPEAT,
        number: object = _NUMBER,
        globals: object = None,  # noqa: A002 — Python's parameter name
    ) -> List:
        return Timer._for(stmt, setup, timer, globals, "repeat").repeat(repeat, number)
