"""`Date`, `Time`, `DateTime`, `TimeDelta` and `TimeZone`: Python's `datetime`.

The third stdlib module a program reaches
(`doc/adr/0101-datetime-types-are-injected-under-their-own-names.md`), and the
first that is mostly types: each of `datetime`'s five concrete classes is
injected under its PascalCase name, is the type of the values it builds and
holds the class-side constructors Python gives it. Every wrapper keeps the
native value in `_value`, hands natives to `datetime` and answers POOP values.

`datetime`'s three module constants are already attributes of its types:
`MINYEAR` is `Date.min.year`, `MAXYEAR` is `Date.max.year` and `UTC` is
`TimeZone.utc`, so no name holds them on their own.
"""

import datetime as dt
import enum
import operator
import re
import zoneinfo
from types import MethodType
from typing import TYPE_CHECKING, Any, ClassVar, Self, cast, final
from weakref import WeakValueDictionary

from poop.types import mirrors
from poop.types._conversion import seconds_of, whole_of
from poop.types._hooked import crossing, hooked, past, stands_for
from poop.types._message import answered, article
from poop.types._numeric_compare import _num_value
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import _faithful
from poop.types._reflected import answers_itself
from poop.types._sentinel import MISSING, NOT_NUMERIC
from poop.types._unequal import programs_own, unequal
from poop.types._unwrap import _is_absent
from poop.types._value_first import _ValueFirst
from poop.types.boolean import Boolean, to_boolean
from poop.types.exceptions import PoopExcMeta
from poop.types.float import Float
from poop.types.int import Int
from poop.types.named_tuple import named_tuple_class
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.time_ import FUNCTIONS as _TIME_FUNCTIONS
from poop.types.time_ import StructTime
from poop.types.time_ import constants as _time_constants
from poop.types.time_ import strftime as _module_strftime
from poop.types.time_ import tzname as _module_tzname
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import NotImplementedType

    from poop.types.none import NoneClass

    type _Op = Callable[[Any, Any], Any]


# How a refusal names who took the argument: `#replace's month` for a message,
# `Date's month` for a constructor, which is a class and not a selector.
def _whose(selector: str) -> str:
    return selector if selector[0].isupper() else f"#{selector}"


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _int(value: object, selector: str, role: str) -> int:
    raw = whole_of(value)
    if raw is not MISSING:
        return raw
    raise mirrors.TypeError(
        f"{_whose(selector)}'s {role} must be an int, got {_kind(value)}"
    )


def _real(value: object, selector: str, role: str) -> int | float:
    raw = _faithful(value)
    if isinstance(raw, (int, float)) and not isinstance(value, Boolean):
        return raw
    raise mirrors.TypeError(
        f"{_whose(selector)}'s {role} must be an int or a float, got {_kind(value)}"
    )


def _moment(value: object, selector: str, role: str) -> int | float:
    """Seconds since the epoch, which `fromtimestamp` takes in any real number.

    A `timedelta`'s `days` take an `int` or a `float` alone, as Python's do.
    """
    seconds = seconds_of(value)
    return _real(value if seconds is MISSING else seconds, selector, role)


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(value, Str) and isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"{_whose(selector)}'s {role} must be a str, got {_kind(value)}"
    )


def _one[W: _Temporal](
    value: object, kind: type[W], selector: str, role: str, spelt: str
) -> W:
    if isinstance(value, kind):
        return value
    raise mirrors.TypeError(
        f"{_whose(selector)}'s {role} must be {spelt}, got {_kind(value)}"
    )


def _zone(value: object, selector: str) -> dt.tzinfo | None:
    """The native `tzinfo` behind `none`, a `TimeZone` or a `ZoneInfo`, or POOP's refusal."""
    if _is_absent(value):
        return None
    zone = _one(value, _Zone, selector, "tzinfo", "a TimeZone, a ZoneInfo or none")
    return zone._value


def _kept[T](value: object, current: T, read: Callable[[object], T]) -> T:
    # `replace`'s absent argument keeps the field, as Python's does.
    return current if value is MISSING else read(value)


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with a refusal raised as its mirror.

    `datetime`'s value sentences name no construct POOP forbids — `month must
    be in 1..12`, `Invalid isoformat string: 'x'`, `can't compare offset-naive
    and offset-aware datetimes` — so they pass through unchanged (ADR 38).
    """
    try:
        return fn(*args, **kwargs)
    except ZeroDivisionError as exc:
        reraise_programs_own(exc)
        raise mirrors.ZeroDivisionError(str(exc)) from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None
    except OSError as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise  # the program's own, from a signal handler
        raise mirrors.OSError(str(exc)) from None


# Python spells a value as the call that builds it under `datetime`'s names:
# `datetime.date(2026, 12, 7)`, `zoneinfo.ZoneInfo(key='UTC')`. POOP's are the
# injected ones, and a zone read from a file names the `File` it was read from.
_NAMES = {
    "date": "Date",
    "time": "Time",
    "datetime": "DateTime",
    "timedelta": "TimeDelta",
    "timezone": "TimeZone",
    "ZoneInfo": "ZoneInfo",
    "_io.BufferedReader": "File",
}
_QUALIFIED = re.compile(
    r"(?:datetime|zoneinfo)\.(timezone\.utc|date|time|datetime|timedelta|timezone"
    r"|ZoneInfo)\b|<(_io\.BufferedReader) name=(.*?)>"
)


def _poop_repr(native: object) -> str:
    def name(found: re.Match[str]) -> str:
        if found[2]:
            return f"<File name={found[3]} mode='rb'>"
        word = found[1]
        return "TimeZone.utc" if word == "timezone.utc" else _NAMES[word]

    return _QUALIFIED.sub(name, repr(native))


def to_poop_temporal(native: object) -> _Temporal:
    """The POOP value for a native `date`, `time`, `datetime`, `timedelta` or zone."""
    if isinstance(native, zoneinfo.ZoneInfo):
        # circular: zoneinfo_ builds on this module's `_Zone`
        from poop.types.zoneinfo_ import ZoneInfo  # noqa: PLC0415

        return ZoneInfo._of(native)
    # `datetime` before `date`, as the natives nest.
    return next(w for raw, w in _WRAPPERS if isinstance(native, raw))._of(native)


def _fields(native: object) -> tuple[list[Any], dict[str, Any]]:
    """The arguments Python calls a subclass with to hold what `native` holds."""
    names: dict[type, tuple[str, ...]] = {
        dt.date: ("year", "month", "day"),
        dt.time: ("hour", "minute", "second", "microsecond"),
        dt.timedelta: ("days", "seconds", "microseconds"),
    }
    names[dt.datetime] = names[dt.date] + names[dt.time]
    arguments: list[Any] = [Int(getattr(native, n)) for n in names[type(native)]]
    if not isinstance(native, dt.datetime | dt.time):
        return arguments, {}
    zone = native.tzinfo
    arguments.append(none if zone is None else to_poop_temporal(zone))
    return arguments, {"fold": Int(1)} if native.fold else {}


# What Python's own `str` and `strftime` ask of a date, a time or a moment. A
# spec in a template asks for `strftime`.
_HOOKS = {name: crossing(name) for name in ("isoformat", "strftime", "timetuple")}


class _Temporal(_ValueFirst):
    """What the five share: a native payload, its text, and its hash.

    Mixins, as the shared bases of the other wrappers are: each concrete class
    declares the `_value` slot, and the cloak names the class that answers.
    """

    __slots__ = ()  # empty, as `_Mixin` says every mixin's must be

    # The native: a `date`, `time`, `datetime`, `timedelta` or `timezone`.
    _value: Any

    @classmethod
    def _of(cls, native: object) -> Self:
        """A `cls` over `native`, as Python's own constructors build one.

        Through the `__init__` a program's subclass writes, which Python calls
        with the fields: `D.today()` and `d + delta` set what it sets.
        """
        if programs_own(cls, "__init__"):
            arguments, keywords = _fields(native)
            return cls(*arguments, **keywords)
        if isinstance(cls, enum.EnumType):
            # Python calls the class with the fields, which an enum looks up as
            # one tuple.
            return cast("Any", cls)(Tuple(*_fields(native)[0]))
        value = object.__new__(cls)
        object.__setattr__(value, "_value", native)
        return value

    def _asking(self) -> Any:  # noqa: ANN401 — a native of `_native`'s class
        """The native, asking `self` for what Python's own asks of its object."""
        kind = hooked(self._native, self, _HOOKS)
        if kind is self._native:
            return self._value
        _, state = self._value.__reduce_ex__(4)
        return kind(*state)

    def __str__(self) -> str:
        return str(self._asking())

    def __repr__(self) -> str:
        shown = _poop_repr(self._value)
        if type(self).__module__ != "__main__":
            return shown
        # Python names a subclass by its own name: `D(2020, 1, 1)`.
        return type(self).__name__ + shown[shown.index("(") :]

    def __hash__(self) -> int:
        return hash(self._value)

    def __eq__(self, other: object) -> Boolean:
        # Two kinds are never equal, and an `__eq__` the program wrote for the
        # other one is asked, as Python asks it.
        if not isinstance(other, _Temporal) or not self._peers(other):
            return unequal(other)
        return to_boolean(_answer(operator.eq, self._value, other._value))

    # Python orders a `date` against a `date` and a `datetime` against a
    # `datetime`, never one against the other; `_peers` is that rule.
    def _peers(self, other: object) -> bool:
        return (
            isinstance(other, _Temporal) and type(other)._native is type(self)._native
        )

    def _order(self, other: object, op: _Op) -> Boolean | NotImplementedType:
        if not isinstance(other, _Temporal) or not self._peers(other):
            return NotImplemented
        return to_boolean(_answer(op, self._value, other._value))

    def __lt__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.lt)

    def __le__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.le)

    def __gt__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.gt)

    def __ge__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.ge)

    _native: ClassVar[Any]

    def _operand(self, other: object) -> object:
        """The native behind `other`, or `NOT_NUMERIC` when Python takes none."""
        if isinstance(other, _Temporal):
            return other._value
        if isinstance(other, (Int, Float, Boolean)):
            return _num_value(other)
        return NOT_NUMERIC

    def _arith(
        self,
        other: object,
        op: _Op,
        *,
        reflected: bool = False,
    ) -> object:
        """`self op other` as `datetime` answers it, or `NotImplemented`."""
        raw = self._operand(other)
        if raw is NOT_NUMERIC:
            return NotImplemented
        if (
            not reflected
            and isinstance(self, TimeDelta)
            and isinstance(other, Date)
            and answers_itself(other, op)
        ):
            # A `timedelta` does not know a date, whose own `__radd__` answers.
            return NotImplemented
        a, b = (raw, self._value) if reflected else (self._value, raw)
        try:
            native = op(a, b)
        except TypeError as exc:
            # Two `datetime`s refuse only a naive one against an aware one,
            # and CPython's sentence says so.
            reraise_programs_own(exc)
            if isinstance(self, DateTime) and isinstance(other, DateTime):
                raise mirrors.TypeError(str(exc)) from None
            return NotImplemented
        except ZeroDivisionError as exc:
            reraise_programs_own(exc)
            raise mirrors.ZeroDivisionError(str(exc)) from None
        except OverflowError as exc:
            reraise_programs_own(exc)
            raise mirrors.OverflowError(str(exc)) from None
        # A date moved by a delta is of the date's own class, as Python's is.
        for operand in (self, other):
            if isinstance(operand, Date) and type(native) is type(operand)._native:
                return type(operand)._of(native)
        return _poop_answer(native)

    def __add__(self, other: object) -> object:
        return self._arith(other, operator.add)

    def __radd__(self, other: object) -> object:
        return self._arith(other, operator.add, reflected=True)

    def __sub__(self, other: object) -> object:
        return self._arith(other, operator.sub)

    def __rsub__(self, other: object) -> object:
        return self._arith(other, operator.sub, reflected=True)


def _poop_answer(native: object) -> object:
    """A native answer as a POOP value: a temporal, a number or a tuple."""
    if isinstance(native, int):
        return Int(native)
    if isinstance(native, float):
        return Float(native)
    if isinstance(native, tuple):
        return Tuple(*(cast("Object", _poop_answer(item)) for item in native))
    return to_poop_temporal(native)


# What `isocalendar` answers: Python's class of this name, which its `datetime`
# does not offer either.
_IsoCalendarDate = named_tuple_class("IsoCalendarDate", ["year", "week", "weekday"], [])


class _Calendar(_Temporal):
    """The messages `date` and `datetime` share."""

    __slots__ = ()

    @property
    def year(self) -> Int:
        return Int(self._value.year)

    @property
    def month(self) -> Int:
        return Int(self._value.month)

    @property
    def day(self) -> Int:
        return Int(self._value.day)

    def toordinal(self) -> Int:
        return Int(self._value.toordinal())

    def timetuple(self) -> StructTime:
        return StructTime._of(self._value.timetuple())

    def weekday(self) -> Int:
        return Int(self._value.weekday())

    def isoweekday(self) -> Int:
        return Int(self._value.isoweekday())

    def isocalendar(self) -> Tuple:
        year, week, weekday = self._value.isocalendar()
        return _IsoCalendarDate(Int(year), Int(week), Int(weekday))

    def ctime(self) -> Str:
        return Str(self._value.ctime())

    def strftime(self, format: Str) -> Str:  # noqa: A002 — Python's parameter name
        return Str(
            _answer(past(self._asking()).strftime, _text(format, "strftime", "format"))
        )

    @classmethod
    def today(cls) -> Self:
        return cls._of(cls._native.today())

    @classmethod
    def _on(cls, native: object) -> Self:
        """A `cls` at a day alone, which Python builds with no clock."""
        if not programs_own(cls, "__init__"):
            return cls._of(native)
        return cls(*_fields(native)[0][:3])

    @classmethod
    def fromordinal(cls, ordinal: Int, /) -> Self:
        n = _int(ordinal, "fromordinal", "ordinal")
        return cls._on(_answer(cls._native.fromordinal, n))

    @classmethod
    def fromisoformat(cls, date_string: Str, /) -> Self:
        text = _text(date_string, "fromisoformat", "date_string")
        return cls._of(_answer(cls._native.fromisoformat, text))

    @classmethod
    def fromisocalendar(cls, year: Int, week: Int, day: Int) -> Self:
        return cls._on(
            _answer(
                cls._native.fromisocalendar,
                _int(year, "fromisocalendar", "year"),
                _int(week, "fromisocalendar", "week"),
                _int(day, "fromisocalendar", "day"),
            )
        )

    @classmethod
    def strptime(cls, date_string: Str, format: Str, /) -> Self:  # noqa: A002
        return cls._of(
            _answer(
                cls._native.strptime,
                _text(date_string, "strptime", "date_string"),
                _text(format, "strptime", "format"),
            )
        )


class _Clock(_Temporal):
    """The messages `time` and `datetime` share."""

    __slots__ = ()

    @property
    def hour(self) -> Int:
        return Int(self._value.hour)

    @property
    def minute(self) -> Int:
        return Int(self._value.minute)

    @property
    def second(self) -> Int:
        return Int(self._value.second)

    @property
    def microsecond(self) -> Int:
        return Int(self._value.microsecond)

    @property
    def fold(self) -> Int:
        return Int(self._value.fold)

    @property
    def tzinfo(self) -> _Zone | NoneClass:
        zone = self._value.tzinfo
        return none if zone is None else cast("_Zone", to_poop_temporal(zone))

    def utcoffset(self) -> TimeDelta | NoneClass:
        offset = self._value.utcoffset()
        return none if offset is None else TimeDelta._of(offset)

    def dst(self) -> TimeDelta | NoneClass:
        offset = self._value.dst()
        return none if offset is None else TimeDelta._of(offset)

    def tzname(self) -> Str | NoneClass:
        name = self._value.tzname()
        return none if name is None else Str(name)


def _timespec(value: object) -> str:
    return "auto" if value is MISSING else _text(value, "isoformat", "timespec")


class Date(_Calendar, Object, name="Date"):
    """Python's `datetime.date`: `Date(2026, 12, 7)`, `Date.today()`."""

    __slots__ = ("_value",)

    _native = dt.date

    def __init__(self, year: Int, month: Int, day: Int) -> None:
        self._value = _answer(
            dt.date,
            _int(year, "Date", "year"),
            _int(month, "Date", "month"),
            _int(day, "Date", "day"),
        )

    @classmethod
    def fromtimestamp(cls, timestamp: Int | Float, /) -> Self:
        ts = _moment(timestamp, "fromtimestamp", "timestamp")
        return cls._of(_answer(dt.date.fromtimestamp, ts))

    def replace(
        self,
        year: Int | MISSING = MISSING,
        month: Int | MISSING = MISSING,
        day: Int | MISSING = MISSING,
    ) -> Date:
        d = self._value

        def field(role: str) -> Callable[[object], int]:
            return lambda v: _int(v, "replace", role)

        return type(self)._of(
            _answer(
                d.replace,
                _kept(year, d.year, field("year")),
                _kept(month, d.month, field("month")),
                _kept(day, d.day, field("day")),
            )
        )

    def isoformat(self) -> Str:
        return Str(self._value.isoformat())


class _two_sided(staticmethod):  # noqa: N801 — read as a word, like `message`
    """A name `time` and `datetime.time` both define, one per side.

    Read off `Time`, it is the `time` module's function, a class-side message
    (ADR 141); read off a time of day, it is `datetime.time`'s method. A
    `staticmethod`, so `message` binds the class side as it binds every other
    one, and `PoopMeta` does not refuse it as an instance message.
    """

    def __new__(
        cls, module_fn: Callable[..., Any], _method: Callable[..., Any]
    ) -> Self:
        # typeshed gives `staticmethod` no `__new__` of its own.
        return cast("Any", staticmethod).__new__(cls, module_fn)

    def __init__(
        self, module_fn: Callable[..., Any], method: Callable[..., Any]
    ) -> None:
        super().__init__(module_fn)
        self._method = method

    def __get__(self, instance: object, owner: type | None = None) -> Any:  # noqa: ANN401 — a bound method of any shape
        if instance is None:
            return super().__get__(instance, owner)
        return MethodType(self._method, instance)


class _two_sided_value:  # noqa: N801 — read as a word, like `message`
    """`tzname`: the `time` module's attribute on `Time`, the method on a time."""

    __slots__ = ("__func__", "_value")

    def __init__(self, method: Callable[..., Any], value: Callable[[], object]) -> None:
        self.__func__ = method
        self._value = value

    def __get__(self, instance: object, owner: type | None = None) -> Any:  # noqa: ANN401 — a bound method or the attribute
        if instance is None:
            return self._value()
        return MethodType(self.__func__, instance)


@final
class Time(_Clock, Object, name="Time"):
    """Python's `datetime.time`: `Time(9, 30)`, `Time.fromisoformat("09:30")`."""

    __slots__ = ("_value",)

    _native = dt.time

    def __init__(  # noqa: PLR0913 — Python's own six parameters
        self,
        hour: Int | int = 0,
        minute: Int | int = 0,
        second: Int | int = 0,
        microsecond: Int | int = 0,
        tzinfo: _Zone | NoneClass | None = None,
        *,
        fold: Int | int = 0,
    ) -> None:
        self._value = _answer(
            dt.time,
            _int(hour, "Time", "hour"),
            _int(minute, "Time", "minute"),
            _int(second, "Time", "second"),
            _int(microsecond, "Time", "microsecond"),
            _zone(tzinfo, "Time"),
            fold=_int(fold, "Time", "fold"),
        )

    @classmethod
    def fromisoformat(cls, time_string: Str, /) -> Self:
        text = _text(time_string, "fromisoformat", "time_string")
        return cls._of(_answer(dt.time.fromisoformat, text))

    @classmethod
    def strptime(cls, date_string: Str, format: Str, /) -> Self:  # noqa: A002
        return cls._of(
            _answer(
                dt.time.strptime,
                _text(date_string, "strptime", "date_string"),
                _text(format, "strptime", "format"),
            )
        )

    def replace(  # noqa: PLR0913 — Python's own six parameters
        self,
        hour: Int | MISSING = MISSING,
        minute: Int | MISSING = MISSING,
        second: Int | MISSING = MISSING,
        microsecond: Int | MISSING = MISSING,
        tzinfo: _Zone | NoneClass | MISSING = MISSING,
        *,
        fold: Int | MISSING = MISSING,
    ) -> Time:
        t = self._value

        def field(role: str) -> Callable[[object], int]:
            return lambda v: _int(v, "replace", role)

        return type(self)._of(
            _answer(
                t.replace,
                _kept(hour, t.hour, field("hour")),
                _kept(minute, t.minute, field("minute")),
                _kept(second, t.second, field("second")),
                _kept(microsecond, t.microsecond, field("microsecond")),
                _kept(tzinfo, t.tzinfo, lambda v: _zone(v, "replace")),
                fold=_kept(fold, t.fold, field("fold")),
            )
        )

    def isoformat(self, timespec: Str | MISSING = MISSING) -> Str:
        return Str(_answer(self._value.isoformat, _timespec(timespec)))

    def _strftime(self, format: Str) -> Str:  # noqa: A002 — Python's parameter name
        return Str(
            _answer(past(self._asking()).strftime, _text(format, "strftime", "format"))
        )

    # The `time` module, carried on the class side (ADR 141).
    strftime = _two_sided(_module_strftime, _strftime)
    tzname = _two_sided_value(_Clock.__dict__["tzname"].__func__, _module_tzname)
    locals().update({name: staticmethod(fn) for name, fn in _TIME_FUNCTIONS.items()})
    locals().update(_time_constants())

    def __bool__(self) -> bool:
        # Every `time` is true since Python 3.5, midnight included.
        return True


@final
class DateTime(_Clock, Date, name="DateTime"):
    """Python's `datetime.datetime`: `DateTime(2026, 12, 7, 9, 30)`, `DateTime.now()`."""

    __slots__ = ()

    _native = dt.datetime

    def __init__(  # noqa: PLR0913, PLR0917 — Python's own eight parameters
        self,
        year: Int,
        month: Int,
        day: Int,
        hour: Int | int = 0,
        minute: Int | int = 0,
        second: Int | int = 0,
        microsecond: Int | int = 0,
        tzinfo: _Zone | NoneClass | None = None,
        *,
        fold: Int | int = 0,
    ) -> None:
        self._value = _answer(
            dt.datetime,
            _int(year, "DateTime", "year"),
            _int(month, "DateTime", "month"),
            _int(day, "DateTime", "day"),
            _int(hour, "DateTime", "hour"),
            _int(minute, "DateTime", "minute"),
            _int(second, "DateTime", "second"),
            _int(microsecond, "DateTime", "microsecond"),
            _zone(tzinfo, "DateTime"),
            fold=_int(fold, "DateTime", "fold"),
        )

    @classmethod
    def now(cls, tz: _Zone | NoneClass | None = None) -> Self:
        return cls._of(dt.datetime.now(_zone(tz, "now")))

    @classmethod
    def fromtimestamp(
        cls, timestamp: Int | Float, tz: _Zone | NoneClass | None = None
    ) -> Self:
        ts = _moment(timestamp, "fromtimestamp", "timestamp")
        return cls._of(
            _answer(dt.datetime.fromtimestamp, ts, _zone(tz, "fromtimestamp"))
        )

    @classmethod
    def combine(
        cls,
        date: Date,
        time: Time,
        tzinfo: _Zone | NoneClass | MISSING = MISSING,
    ) -> Self:
        day = _one(date, Date, "combine", "date", "a Date")._value
        clock = _one(time, Time, "combine", "time", "a Time")._value
        zone = _kept(tzinfo, clock.tzinfo, lambda v: _zone(v, "combine"))
        return cls._of(dt.datetime.combine(day, clock, zone))

    def date(self) -> Date:
        return Date._of(self._value.date())

    def time(self) -> Time:
        return Time._of(self._value.time())

    def timetz(self) -> Time:
        return Time._of(self._value.timetz())

    def timestamp(self) -> Float:
        return Float(_answer(self._value.timestamp))

    def utctimetuple(self) -> StructTime:
        return StructTime._of(self._value.utctimetuple())

    def astimezone(self, tz: _Zone | NoneClass | None = None) -> DateTime:
        return type(self)._of(_answer(self._value.astimezone, _zone(tz, "astimezone")))

    def replace(  # noqa: PLR0913, PLR0917 — Python's own eight parameters
        self,
        year: Int | MISSING = MISSING,
        month: Int | MISSING = MISSING,
        day: Int | MISSING = MISSING,
        hour: Int | MISSING = MISSING,
        minute: Int | MISSING = MISSING,
        second: Int | MISSING = MISSING,
        microsecond: Int | MISSING = MISSING,
        tzinfo: _Zone | NoneClass | MISSING = MISSING,
        *,
        fold: Int | MISSING = MISSING,
    ) -> DateTime:
        d = self._value

        def field(role: str) -> Callable[[object], int]:
            return lambda v: _int(v, "replace", role)

        return type(self)._of(
            _answer(
                d.replace,
                _kept(year, d.year, field("year")),
                _kept(month, d.month, field("month")),
                _kept(day, d.day, field("day")),
                _kept(hour, d.hour, field("hour")),
                _kept(minute, d.minute, field("minute")),
                _kept(second, d.second, field("second")),
                _kept(microsecond, d.microsecond, field("microsecond")),
                _kept(tzinfo, d.tzinfo, lambda v: _zone(v, "replace")),
                fold=_kept(fold, d.fold, field("fold")),
            )
        )

    def isoformat(
        self, sep: Str | MISSING = MISSING, timespec: Str | MISSING = MISSING
    ) -> Str:
        between = "T" if sep is MISSING else _text(sep, "isoformat", "sep")
        if len(between) != 1:
            # CPython: `isoformat() argument 1 must be a unicode character`.
            raise mirrors.TypeError(
                f"#isoformat's sep must be one character, got {between!r}"
            )
        return Str(_answer(self._value.isoformat, between, _timespec(timespec)))


@final
class TimeDelta(_Temporal, Object, name="TimeDelta"):
    """Python's `datetime.timedelta`: `TimeDelta(days=1, hours=2)`."""

    __slots__ = ("_value",)

    _native = dt.timedelta

    def __init__(  # noqa: PLR0913, PLR0917 — Python's own seven parameters
        self,
        days: Int | Float | int = 0,
        seconds: Int | Float | int = 0,
        microseconds: Int | Float | int = 0,
        milliseconds: Int | Float | int = 0,
        minutes: Int | Float | int = 0,
        hours: Int | Float | int = 0,
        weeks: Int | Float | int = 0,
    ) -> None:
        self._value = _answer(
            dt.timedelta,
            days=_real(days, "TimeDelta", "days"),
            seconds=_real(seconds, "TimeDelta", "seconds"),
            microseconds=_real(microseconds, "TimeDelta", "microseconds"),
            milliseconds=_real(milliseconds, "TimeDelta", "milliseconds"),
            minutes=_real(minutes, "TimeDelta", "minutes"),
            hours=_real(hours, "TimeDelta", "hours"),
            weeks=_real(weeks, "TimeDelta", "weeks"),
        )

    @property
    def days(self) -> Int:
        return Int(self._value.days)

    @property
    def seconds(self) -> Int:
        return Int(self._value.seconds)

    @property
    def microseconds(self) -> Int:
        return Int(self._value.microseconds)

    def total_seconds(self) -> Float:
        return Float(self._value.total_seconds())

    def _peers(self, other: object) -> bool:
        return isinstance(other, TimeDelta)

    def __mul__(self, other: object) -> object:
        return self._arith(other, operator.mul)

    def __rmul__(self, other: object) -> object:
        return self._arith(other, operator.mul, reflected=True)

    def __truediv__(self, other: object) -> object:
        return self._arith(other, operator.truediv)

    def __floordiv__(self, other: object) -> object:
        return self._arith(other, operator.floordiv)

    def __mod__(self, other: object) -> object:
        return self._arith(other, operator.mod)

    def __divmod__(self, other: object) -> object:
        return self._arith(other, divmod)

    def divmod(self, other: object) -> Tuple:
        # `divmod` is a builtin POOP spells as a message, as `Int` does.
        return cast(
            "Tuple", answered(self.__divmod__(other), "TimeDelta", "divmod", other)
        )

    def __neg__(self) -> TimeDelta:
        return self.negated()

    def negated(self) -> TimeDelta:
        return TimeDelta._of(_answer(operator.neg, self._value))

    def positive(self) -> TimeDelta:
        return TimeDelta._of(_answer(operator.pos, self._value))

    def __abs__(self) -> TimeDelta:
        return TimeDelta._of(abs(self._value))

    def abs(self) -> TimeDelta:
        return self.__abs__()

    def __bool__(self) -> bool:
        return bool(self._value)


# The object each native zone is held by, for as long as the program holds it.
# A moment keeps the native one alone, and `moment.tzinfo` answers the object it
# was given, as Python's does: `moment.tzinfo.is_identical(TimeZone.utc)`.
_HELD: WeakValueDictionary[int, _Zone] = WeakValueDictionary()


class _Zone(_Temporal):
    """The messages `timezone` and `ZoneInfo` share: Python's `tzinfo` protocol."""

    __slots__ = ()

    @classmethod
    def _of(cls, native: object) -> Self:
        own = stands_for(native)
        held = _HELD.get(id(native)) if own is None else own
        if held is None:
            held = super()._of(native)._held()
        return cast("Self", held)

    def _held(self) -> Self:
        """The object that stands for the native zone `self` holds."""
        return cast("Self", _HELD.setdefault(id(self._value), self))

    def _moment(self, value: object, selector: str) -> dt.datetime | None:
        if _is_absent(value):
            return None
        return _one(value, DateTime, selector, "dt", "a DateTime or none")._value

    def utcoffset(self, dt: DateTime | NoneClass) -> TimeDelta | NoneClass:
        offset = past(self._value).utcoffset(self._moment(dt, "utcoffset"))
        return none if offset is None else TimeDelta._of(offset)

    def dst(self, dt: DateTime | NoneClass) -> TimeDelta | NoneClass:
        offset = past(self._value).dst(self._moment(dt, "dst"))
        return none if offset is None else TimeDelta._of(offset)

    def tzname(self, dt: DateTime | NoneClass) -> Str | NoneClass:
        name = past(self._value).tzname(self._moment(dt, "tzname"))
        return none if name is None else Str(name)

    def fromutc(self, dt: DateTime) -> DateTime:
        moment = _one(dt, DateTime, "fromutc", "dt", "a DateTime")._value
        if moment.tzinfo is not self._value:
            # CPython: `fromutc: dt.tzinfo is not self`.
            raise mirrors.ValueError(
                f"#fromutc's dt must have this {type(self).__name__} as tzinfo"
            )
        return DateTime._of(past(self._value).fromutc(moment))

    def _order(
        self,
        other: object,  # noqa: ARG002 — the shared signature
        op: _Op,  # noqa: ARG002
    ) -> NotImplementedType:
        # A zone has no order in Python.
        return NotImplemented

    def _operand(self, other: object) -> object:  # noqa: ARG002 — the shared signature
        # Nothing adds to or subtracts from a zone in Python.
        return NOT_NUMERIC


@final
class TimeZone(_Zone, Object, name="TimeZone"):
    """Python's `datetime.timezone`: `TimeZone(TimeDelta(hours=-3), "BRT")`."""

    __slots__ = ("__weakref__", "_value")

    _native = dt.timezone

    def __new__(cls, offset: object = MISSING, name: object = MISSING) -> Self:
        if name is MISSING and isinstance(offset, TimeDelta) and not offset._value:
            # `timezone(timedelta(0)) is timezone.utc` in Python.
            return cls._of(dt.UTC)
        return object.__new__(cls)

    def __init__(self, offset: TimeDelta, name: Str | MISSING = MISSING) -> None:
        delta = _one(offset, TimeDelta, "TimeZone", "offset", "a TimeDelta")._value
        if not -dt.timedelta(hours=24) < delta < dt.timedelta(hours=24):
            # CPython spells the bounds as `timedelta(hours=24)`.
            raise mirrors.ValueError(
                "TimeZone's offset must be strictly between "
                f"-TimeDelta(hours=24) and TimeDelta(hours=24), got {_poop_repr(delta)}"
            )
        if name is MISSING:
            self._value = dt.timezone(delta)
        else:
            self._value = dt.timezone(delta, _text(name, "TimeZone", "name"))
        self._held()


_WRAPPERS: tuple[tuple[type, type[_Temporal]], ...] = (
    (dt.datetime, DateTime),
    (dt.date, Date),
    (dt.time, Time),
    (dt.timedelta, TimeDelta),
    (dt.timezone, TimeZone),
)


# Python's class attributes, which are constants: attributes, as `Math.pi` is
# (ADR 94). Set after the classes exist, since each is one of their values.
def _constants() -> None:
    table: dict[type[_Temporal], dict[str, object]] = {
        Date: {
            "min": dt.date.min,
            "max": dt.date.max,
            "resolution": dt.date.resolution,
        },
        Time: {
            "min": dt.time.min,
            "max": dt.time.max,
            "resolution": dt.time.resolution,
        },
        DateTime: {
            "min": dt.datetime.min,
            "max": dt.datetime.max,
            "resolution": dt.datetime.resolution,
        },
        TimeDelta: {
            "min": dt.timedelta.min,
            "max": dt.timedelta.max,
            "resolution": dt.timedelta.resolution,
        },
        TimeZone: {"utc": dt.UTC, "min": dt.timezone.min, "max": dt.timezone.max},
    }
    for cls, constants in table.items():
        for name, native in constants.items():
            type.__setattr__(cls, name, to_poop_temporal(native))


_constants()
