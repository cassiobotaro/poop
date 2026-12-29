"""Python's `time` module, carried by `Time` (`datetime.time`).

`doc/adr/0141-time-carries-the-time-module.md`: `Time` is both
`datetime.time` and the holder of the `time` module, as `Decimal` is both the
type and the holder of `decimal` (ADR 97). The functions here become
class-side messages of `Time` (`Time.sleep(1)`, `Time.time()`), and the
module's constants and `struct_time` its class attributes. Two names are both
a method of `datetime.time` and a member of `time`: `strftime` and `tzname`
answer the module's on the class and the method on an instance.
`strptime` stays `datetime.time`'s.
"""

import time
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._conversion import seconds_of, whole_of
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.exceptions import PoopExcMeta
from poop.types.float import Float
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple
lazy from poop.types._os_bridge import replaced

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass


def _field(native: object) -> Object:
    """A field of a `struct_time`: an int, or the zone's name or offset."""
    if native is None:
        return none
    if isinstance(native, str):
        return Str(native)
    return Int(cast("int", native))


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _answer(fn: Any, *args: object) -> Any:  # noqa: ANN401 — the answer is the native's
    """`fn`'s answer, with `time`'s refusals raised as their mirrors.

    `time`'s sentences name the value, never a call (`sleep length must be
    non-negative`, `year 99999 is out of range`), so they pass through (ADR
    38).
    """
    try:
        return fn(*args)
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    except OSError as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise  # the program's own, from a signal handler
        raise mirrors.OSError(str(exc)) from None


def _seconds(value: object, selector: str) -> int | float:
    raw = seconds_of(value)
    if raw is not MISSING:
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a number of seconds, got {_kind(value)}"
    )


def _optional_seconds(value: object, selector: str) -> int | float | None:
    return None if _is_absent(value) else _seconds(value, selector)


def _int(value: object, selector: str, role: str) -> int:
    raw = whole_of(value)
    if raw is not MISSING:
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be an int, got {_kind(value)}")


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _fields(value: object, selector: str) -> tuple[int, ...]:
    """Nine ints, as `time` takes a moment: a `struct_time` or a tuple of them."""
    if isinstance(value, StructTime):
        return value._native
    if isinstance(value, Iterable) and not isinstance(value, Str):
        items = list(value)
        natives = [whole_of(item) for item in items]
        if (
            len(natives) == time.struct_time.n_sequence_fields
            and MISSING not in natives
        ):
            return tuple(natives)
    raise mirrors.TypeError(
        f"#{selector} expects a struct_time or a tuple of nine ints, got {_kind(value)}"
    )


@final
class StructTime(Tuple, name="struct_time"):
    """A moment split into fields: `Time.localtime().tm_year`.

    `time.struct_time` is a tuple of nine fields with two more reached only
    by name, so it is a `tuple` here too, and every field is an attribute.
    """

    __slots__ = ("_native",)

    _native: time.struct_time

    n_fields = Int(time.struct_time.n_fields)
    n_sequence_fields = Int(time.struct_time.n_sequence_fields)
    n_unnamed_fields = Int(time.struct_time.n_unnamed_fields)

    def __init__(self, *args: object) -> None:
        # One sequence, as Python's takes; any other count is refused in POOP's
        # words, since the class is reached as `Time.struct_time`.
        sequence = args[0] if len(args) == 1 else None
        if not isinstance(sequence, Iterable) or isinstance(sequence, Str):
            raise mirrors.TypeError(
                f"struct_time expects a tuple of nine fields, got {_kind(sequence)}"
            )
        natives = tuple(_faithful(item) for item in sequence)
        if not 9 <= len(natives) <= 11:
            raise mirrors.TypeError(
                f"struct_time expects nine to eleven fields, got {len(natives)}"
            )
        native = _answer(time.struct_time, natives)
        self._native = native
        Tuple.__init__(self, *(_field(field) for field in native))

    @classmethod
    def _of(cls, native: time.struct_time) -> StructTime:
        moment = object.__new__(cls)
        moment._native = native
        Tuple.__init__(moment, *(Int(field) for field in native))
        return moment

    def __replace__(self, /, **changes: object) -> StructTime:
        return self._of(replaced(self._native, changes))

    @property
    def tm_year(self) -> Int:
        return Int(self._native.tm_year)

    @property
    def tm_mon(self) -> Int:
        return Int(self._native.tm_mon)

    @property
    def tm_mday(self) -> Int:
        return Int(self._native.tm_mday)

    @property
    def tm_hour(self) -> Int:
        return Int(self._native.tm_hour)

    @property
    def tm_min(self) -> Int:
        return Int(self._native.tm_min)

    @property
    def tm_sec(self) -> Int:
        return Int(self._native.tm_sec)

    @property
    def tm_wday(self) -> Int:
        return Int(self._native.tm_wday)

    @property
    def tm_yday(self) -> Int:
        return Int(self._native.tm_yday)

    @property
    def tm_isdst(self) -> Int:
        return Int(self._native.tm_isdst)

    @property
    def tm_zone(self) -> object:
        return _field(self._native.tm_zone)

    @property
    def tm_gmtoff(self) -> object:
        return _field(self._native.tm_gmtoff)

    def __str__(self) -> str:
        return repr(self._native).replace("time.struct_time", "Time.struct_time", 1)

    def __repr__(self) -> str:
        return str(self)


@final
class ClockInfo(Object, name="ClockInfo"):
    """What `Time.get_clock_info` answers: a clock's four facts, as attributes."""

    __slots__ = ("_native",)

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            'ClockInfo has no constructor — Time answers one, as in Time.get_clock_info("time")'
        )

    @classmethod
    def _of(cls, native: object) -> ClockInfo:
        info = object.__new__(cls)
        info._native = native
        return info

    @property
    def implementation(self) -> Str:
        return Str(self._native.implementation)

    @property
    def monotonic(self) -> Boolean:
        return to_boolean(self._native.monotonic)

    @property
    def adjustable(self) -> Boolean:
        return to_boolean(self._native.adjustable)

    @property
    def resolution(self) -> Float:
        return Float(self._native.resolution)

    def __str__(self) -> str:
        n = self._native
        return (
            f"ClockInfo(implementation={n.implementation!r}, monotonic={n.monotonic}, "
            f"adjustable={n.adjustable}, resolution={n.resolution})"
        )

    def __repr__(self) -> str:
        return str(self)


# --- the functions, which `Time` carries as class-side messages ----------------


def time_() -> Float:
    return Float(time.time())


def time_ns() -> Int:
    return Int(time.time_ns())


def sleep(secs: object) -> NoneClass:
    # Blocks the program, as Python's does. Inside an async method, it blocks
    # the event loop too; `Async.sleep` is the one that lets others run.
    _answer(time.sleep, _seconds(secs, "sleep"))
    return none


def monotonic() -> Float:
    return Float(time.monotonic())


def monotonic_ns() -> Int:
    return Int(time.monotonic_ns())


def perf_counter() -> Float:
    return Float(time.perf_counter())


def perf_counter_ns() -> Int:
    return Int(time.perf_counter_ns())


def process_time() -> Float:
    return Float(time.process_time())


def process_time_ns() -> Int:
    return Int(time.process_time_ns())


def thread_time() -> Float:
    return Float(time.thread_time())


def thread_time_ns() -> Int:
    return Int(time.thread_time_ns())


def localtime(secs: object = None) -> StructTime:
    return StructTime._of(_answer(time.localtime, _optional_seconds(secs, "localtime")))


def gmtime(secs: object = None) -> StructTime:
    return StructTime._of(_answer(time.gmtime, _optional_seconds(secs, "gmtime")))


def mktime(t: object) -> Float:
    return Float(_answer(time.mktime, _fields(t, "mktime")))


def asctime(t: object = None) -> Str:
    if _is_absent(t):
        return Str(time.asctime())
    return Str(_answer(time.asctime, _fields(t, "asctime")))


def ctime(secs: object = None) -> Str:
    return Str(_answer(time.ctime, _optional_seconds(secs, "ctime")))


def strftime(format: Str, t: object = None) -> Str:  # noqa: A002 — Python's parameter name
    text = _text(format, "strftime", "format")
    if _is_absent(t):
        return Str(_answer(time.strftime, text))
    return Str(_answer(time.strftime, text, _fields(t, "strftime")))


def get_clock_info(name: Str) -> ClockInfo:
    return ClockInfo._of(
        _answer(time.get_clock_info, _text(name, "get_clock_info", "name"))
    )


def clock_gettime(clk_id: Int) -> Float:
    return Float(_answer(time.clock_gettime, _int(clk_id, "clock_gettime", "clk_id")))


def clock_gettime_ns(clk_id: Int) -> Int:
    return Int(
        _answer(time.clock_gettime_ns, _int(clk_id, "clock_gettime_ns", "clk_id"))
    )


def clock_getres(clk_id: Int) -> Float:
    return Float(_answer(time.clock_getres, _int(clk_id, "clock_getres", "clk_id")))


time_.__name__ = time_.__qualname__ = "time"

# The functions `Time` answers on its class side, by `time`'s names.
FUNCTIONS: dict[str, Any] = {
    "time": time_,
    "time_ns": time_ns,
    "sleep": sleep,
    "monotonic": monotonic,
    "monotonic_ns": monotonic_ns,
    "perf_counter": perf_counter,
    "perf_counter_ns": perf_counter_ns,
    "process_time": process_time,
    "process_time_ns": process_time_ns,
    "thread_time": thread_time,
    "thread_time_ns": thread_time_ns,
    "localtime": localtime,
    "gmtime": gmtime,
    "mktime": mktime,
    "asctime": asctime,
    "ctime": ctime,
    "get_clock_info": get_clock_info,
    "clock_gettime": clock_gettime,
    "clock_gettime_ns": clock_gettime_ns,
    "clock_getres": clock_getres,
}
# Missing on some platforms, as they are in Python.
for _name in (
    "clock_gettime",
    "clock_gettime_ns",
    "clock_getres",
    "thread_time",
    "thread_time_ns",
):
    if not hasattr(
        time, _name
    ):  # pragma: no cover — every platform CI runs on has them
        del FUNCTIONS[_name]


def constants() -> dict[str, object]:
    """The module's constants, as POOP values, for `Time`'s class side."""
    found: dict[str, object] = {
        "timezone": Int(time.timezone),
        "altzone": Int(time.altzone),
        "daylight": Int(time.daylight),
        "struct_time": StructTime,
    }
    for name in dir(time):
        if name.startswith("CLOCK_"):
            found[name] = Int(getattr(time, name))
    return found


def tzname() -> Tuple:
    return Tuple(*(Str(name) for name in time.tzname))
