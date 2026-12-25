"""`Calendar`, the injected class that mirrors Python's `calendar` module.

Built as `Math` and `Textwrap` are
(`doc/adr/0117-calendar-is-an-injected-class-mirroring-the-calendar-module.md`):
its functions are messages of the class, under `calendar`'s names and with
`calendar`'s parameters, and its constants, enums, exceptions and classes are
attributes. `calendar.Calendar`, the base class, is `Calendar.Calendar`, as
`textwrap.TextWrapper` is `Textwrap.TextWrapper`.

A calendar object wraps a native one and answers its methods as messages.
`firstweekday` is an attribute a program reads and assigns, and so are
`HTMLCalendar`'s CSS classes, as in Python.
"""

# `calendar` names a line-spacing parameter `l`, and the mirror keeps its
# parameters' names so a program passes them by keyword as in Python.
# ruff: noqa: E741

import calendar
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._cloak import cloak
from poop.types._hooked import crossing, hooked, past
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unequal import programs_own
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.enum_ import IntEnum
from poop.types.exceptions import NATIVE_TO_POOP, PoopExcMeta
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator

    from poop.types.boolean import Boolean
    from poop.types.exceptions import Mirror
    from poop.types.none import NoneClass

    type Number = Int | int
    type Flag = Boolean | bool | None


# `calendar`'s two exceptions are built under the mirrors of their Python
# bases, as `Statistics.StatisticsError` is, so `except_(ValueError, …)`
# catches both and `except_(IndexError, …)` catches a bad month, as in Python.
# They are reached as `Calendar.IllegalMonthError` and
# `Calendar.IllegalWeekdayError`, never as bare names, so they stay out of
# `MIRRORS`.
def _error(name: str, bases: tuple[type, ...], native: type[Exception]) -> type[Mirror]:
    mirror = cast(
        "type[Mirror]",
        PoopExcMeta(
            name,
            (*bases, native),
            {"_native": native, "__module__": "builtins", "__slots__": ()},
        ),
    )
    NATIVE_TO_POOP[native] = mirror
    return mirror


IllegalMonthError = _error(
    "IllegalMonthError",
    (mirrors.ValueError, mirrors.IndexError),
    calendar.IllegalMonthError,
)
IllegalWeekdayError = _error(
    "IllegalWeekdayError", (mirrors.ValueError,), calendar.IllegalWeekdayError
)


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with `calendar`'s refusal raised as its mirror.

    `calendar`'s sentences name the value, never a call (`bad month number
    13; must be 1-12`, `year 0 is out of range`), so they pass through
    unchanged (ADR 38); only the class becomes the one `except_` catches.
    """
    try:
        return fn(*args, **kwargs)
    except calendar.IllegalMonthError as exc:
        reraise_programs_own(exc)
        raise IllegalMonthError(str(exc)) from None
    except calendar.IllegalWeekdayError as exc:
        reraise_programs_own(exc)
        raise IllegalWeekdayError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None


class Day(IntEnum):
    """`calendar.Day`: the weekdays, Monday first, as POOP `int`s.

    Each value is an `Int`, as a POOP program's own enum's is, so
    `Calendar.Day(2)` finds its member.
    """

    __slots__ = ()

    MONDAY = Int(0)
    TUESDAY = Int(1)
    WEDNESDAY = Int(2)
    THURSDAY = Int(3)
    FRIDAY = Int(4)
    SATURDAY = Int(5)
    SUNDAY = Int(6)


class Month(IntEnum):
    """`calendar.Month`: the months, January as `1`, as POOP `int`s."""

    __slots__ = ()

    JANUARY = Int(1)
    FEBRUARY = Int(2)
    MARCH = Int(3)
    APRIL = Int(4)
    MAY = Int(5)
    JUNE = Int(6)
    JULY = Int(7)
    AUGUST = Int(8)
    SEPTEMBER = Int(9)
    OCTOBER = Int(10)
    NOVEMBER = Int(11)
    DECEMBER = Int(12)


def _day(native: int) -> Day:
    # `calendar` answers its own `Day` member; POOP's has the same value.
    return Day(Int(int(native)))


def _names(names: Iterable[str]) -> Tuple:
    # `calendar`'s name sequences read the C locale's names, the only locale
    # a POOP program runs in, so they are fixed once.
    return Tuple(*(Str(name) for name in names))


def _week(value: object, selector: str) -> list[tuple[int, int]]:
    """The native `(day, weekday)` pairs behind a POOP week."""
    refusal = mirrors.TypeError(
        f"#{selector} expects a list of (day, weekday) pairs, "
        f"got {article(type(value).__name__)}"
    )
    if not isinstance(value, (List, Tuple)):
        raise refusal
    week: list[tuple[int, int]] = []
    for pair in value._items:
        if not isinstance(pair, (List, Tuple)) or len(pair._items) != 2:
            raise refusal
        day, weekday = pair._items
        week.append(
            (an_int(day, selector, "day"), an_int(weekday, selector, "weekday"))
        )
    return week


def _time_tuple(value: object, selector: str) -> tuple[int, ...]:
    if isinstance(value, (List, Tuple)):
        return tuple(an_int(item, selector, "tuple element") for item in value._items)
    raise mirrors.TypeError(
        f"#{selector} expects a tuple, got {article(type(value).__name__)}"
    )


def _texts(value: object, selector: str) -> list[str]:
    if isinstance(value, (List, Tuple)):
        return [a_text(item, selector, "class", "") for item in value._items]
    raise mirrors.TypeError(
        f"#{selector} expects a list of strs, got {article(type(value).__name__)}"
    )


class _CalendarIterator(_IteratorBase[Object], name="object"):
    """Base of the iterators a calendar answers.

    Python answers a generator, a word POOP does not use (`no_yield`), so each
    iterator is named after the message that made it, as `map` and `filter`
    are.
    """

    __slots__ = ()

    def __init_subclass__(cls, *, name: str | None = None, **kwargs: object) -> None:
        super().__init_subclass__(name=name, iterating="the calendar", **kwargs)

    def __init__(self, natives: Iterable[object]) -> None:
        super().__init__(cast("Object", to_poop(native)) for native in natives)


@final
class IterWeekdays(_CalendarIterator, name="iterweekdays"):
    __slots__ = ()


@final
class IterMonthDays(_CalendarIterator, name="itermonthdays"):
    __slots__ = ()


@final
class IterMonthDays2(_CalendarIterator, name="itermonthdays2"):
    __slots__ = ()


@final
class IterMonthDays3(_CalendarIterator, name="itermonthdays3"):
    __slots__ = ()


@final
class IterMonthDays4(_CalendarIterator, name="itermonthdays4"):
    __slots__ = ()


def _hook(name: str) -> Callable[..., object]:
    """What a calendar asks itself, sent to the program's as POOP values."""
    if name.startswith("iter"):

        def walk(poop: object, *args: int) -> Iterator[object]:
            return map(to_python, getattr(poop, name)(*map(Int, args)))

        return walk
    return crossing(name)


def _native_calendar[T: calendar.Calendar](poop: Object, native: type[T]) -> type[T]:
    """`calendar`'s class, asking `poop` for what its class writes itself.

    The CSS settings in the class's body are the ones the native lays out by.
    """
    asked = {
        name: _hook(name)
        for name in dir(native)
        if name.startswith(("format", "iter", "month", "year"))
    }
    css = {
        name: to_python(getattr(poop, name))
        for name in dir(native)
        if name.startswith("cssclass") and programs_own(type(poop), name)
    }
    # Under the hooks, which `past` looks beyond, so `super()` lays out by them.
    styled: Any = type(native.__name__, (native,), css) if css else native
    return hooked(styled, poop, asked)


class BaseCalendar(Object, name="Calendar"):
    """`calendar.Calendar`, reached as `Calendar.Calendar(firstweekday=0)`.

    The methods that answer `datetime.date`s, `itermonthdates`,
    `monthdatescalendar` and `yeardatescalendar`, are left out: POOP has no
    date type for them to answer.
    """

    __slots__ = ("_native",)

    # A `calendar.Calendar`, `TextCalendar` or `HTMLCalendar`, by subclass.
    _native: Any

    def __init__(self, firstweekday: Number = 0) -> None:
        self._native = _native_calendar(self, calendar.Calendar)(
            an_int(firstweekday, "Calendar", "firstweekday")
        )

    @property
    def firstweekday(self) -> Int:
        return Int(self._native.firstweekday)

    @firstweekday.setter
    def firstweekday(self, value: Number) -> None:
        self._native.firstweekday = an_int(value, "firstweekday", "value")

    def getfirstweekday(self) -> Int:
        return Int(past(self._native).getfirstweekday())

    def setfirstweekday(self, firstweekday: Number) -> NoneClass:
        past(self._native).setfirstweekday(
            an_int(firstweekday, "setfirstweekday", "firstweekday")
        )
        return none

    def iterweekdays(self) -> IterWeekdays:
        return IterWeekdays(past(self._native).iterweekdays())

    def itermonthdays(self, year: Number, month: Number) -> IterMonthDays:
        return IterMonthDays(
            self._month_walk(
                past(self._native).itermonthdays, "itermonthdays", year, month
            )
        )

    def itermonthdays2(self, year: Number, month: Number) -> IterMonthDays2:
        return IterMonthDays2(
            self._month_walk(
                past(self._native).itermonthdays2, "itermonthdays2", year, month
            )
        )

    def itermonthdays3(self, year: Number, month: Number) -> IterMonthDays3:
        return IterMonthDays3(
            self._month_walk(
                past(self._native).itermonthdays3, "itermonthdays3", year, month
            )
        )

    def itermonthdays4(self, year: Number, month: Number) -> IterMonthDays4:
        return IterMonthDays4(
            self._month_walk(
                past(self._native).itermonthdays4, "itermonthdays4", year, month
            )
        )

    def monthdayscalendar(self, year: Number, month: Number) -> List:
        return self._month_list(
            past(self._native).monthdayscalendar, "monthdayscalendar", year, month
        )

    def monthdays2calendar(self, year: Number, month: Number) -> List:
        return self._month_list(
            past(self._native).monthdays2calendar, "monthdays2calendar", year, month
        )

    def yeardayscalendar(self, year: Number, width: Number = 3) -> List:
        return self._year_list(
            past(self._native).yeardayscalendar, "yeardayscalendar", year, width
        )

    def yeardays2calendar(self, year: Number, width: Number = 3) -> List:
        return self._year_list(
            past(self._native).yeardays2calendar, "yeardays2calendar", year, width
        )

    @staticmethod
    def _month_walk(
        fn: Callable[[int, int], Iterable[object]],
        selector: str,
        year: object,
        month: object,
    ) -> list[object]:
        # Walked at once, as `calendar`'s generators check the month only when
        # first advanced: a bad month is refused where the message is sent.
        return list(
            _answer(
                fn, an_int(year, selector, "year"), an_int(month, selector, "month")
            )
        )

    @staticmethod
    def _month_list(
        fn: Callable[[int, int], list[Any]], selector: str, year: object, month: object
    ) -> List:
        return to_poop(
            _answer(
                fn, an_int(year, selector, "year"), an_int(month, selector, "month")
            )
        )

    @staticmethod
    def _year_list(
        fn: Callable[[int, int], list[Any]], selector: str, year: object, width: object
    ) -> List:
        return to_poop(
            _answer(
                fn, an_int(year, selector, "year"), an_int(width, selector, "width")
            )
        )


@final
class TextCalendar(BaseCalendar, name="TextCalendar"):
    """`calendar.TextCalendar`: a calendar laid out as plain text."""

    __slots__ = ()

    def __init__(self, firstweekday: Number = 0) -> None:
        self._native = _native_calendar(self, calendar.TextCalendar)(
            an_int(firstweekday, "TextCalendar", "firstweekday")
        )

    def formatday(self, day: Number, weekday: Number, width: Number) -> Str:
        return Str(
            _answer(
                past(self._native).formatday,
                an_int(day, "formatday", "day"),
                an_int(weekday, "formatday", "weekday"),
                an_int(width, "formatday", "width"),
            )
        )

    def formatweek(self, theweek: List, width: Number) -> Str:
        return Str(
            _answer(
                past(self._native).formatweek,
                _week(theweek, "formatweek"),
                an_int(width, "formatweek", "width"),
            )
        )

    def prweek(self, theweek: List, width: Number) -> NoneClass:
        _answer(
            past(self._native).prweek,
            _week(theweek, "prweek"),
            an_int(width, "prweek", "width"),
        )
        return none

    def formatweekday(self, day: Number, width: Number) -> Str:
        return Str(
            _answer(
                past(self._native).formatweekday,
                an_int(day, "formatweekday", "day"),
                an_int(width, "formatweekday", "width"),
            )
        )

    def formatweekheader(self, width: Number) -> Str:
        return Str(
            _answer(
                past(self._native).formatweekheader,
                an_int(width, "formatweekheader", "width"),
            )
        )

    def formatmonthname(
        self, theyear: Number, themonth: Number, width: Number, withyear: Flag = None
    ) -> Str:
        return Str(
            _answer(
                past(self._native).formatmonthname,
                an_int(theyear, "formatmonthname", "theyear"),
                an_int(themonth, "formatmonthname", "themonth"),
                an_int(width, "formatmonthname", "width"),
                withyear=_unwrap_bool(withyear, True),
            )
        )

    def formatmonth(
        self, theyear: Number, themonth: Number, w: Number = 0, l: Number = 0
    ) -> Str:
        return Str(
            _answer(
                past(self._native).formatmonth,
                *_month_args("formatmonth", theyear, themonth, w, l),
            )
        )

    def prmonth(
        self, theyear: Number, themonth: Number, w: Number = 0, l: Number = 0
    ) -> NoneClass:
        _answer(
            past(self._native).prmonth, *_month_args("prmonth", theyear, themonth, w, l)
        )
        return none

    def formatyear(
        self,
        theyear: Number,
        w: Number = 2,
        l: Number = 1,
        c: Number = 6,
        m: Number = 3,
    ) -> Str:
        return Str(
            _answer(
                past(self._native).formatyear,
                *_year_args("formatyear", theyear, w, l, c, m),
            )
        )

    def pryear(
        self,
        theyear: Number,
        w: Number = 0,
        l: Number = 0,
        c: Number = 6,
        m: Number = 3,
    ) -> NoneClass:
        _answer(past(self._native).pryear, *_year_args("pryear", theyear, w, l, c, m))
        return none


def _month_args(
    selector: str, theyear: object, themonth: object, w: object, l: object
) -> tuple[int, ...]:
    return (
        an_int(theyear, selector, "theyear"),
        an_int(themonth, selector, "themonth"),
        an_int(w, selector, "w"),
        an_int(l, selector, "l"),
    )


def _year_args(  # noqa: PLR0913, PLR0917 — calendar's signature
    selector: str,
    theyear: object,
    w: object,
    l: object,
    c: object,
    m: object,
) -> tuple[int, ...]:
    return (
        an_int(theyear, selector, "theyear"),
        an_int(w, selector, "w"),
        an_int(l, selector, "l"),
        an_int(c, selector, "c"),
        an_int(m, selector, "m"),
    )


def _css(name: str) -> property:
    """One of `HTMLCalendar`'s CSS settings, read and assigned as in Python.

    Python keeps them as class attributes an instance overrides by
    assignment. A list setting answers a fresh `list`, so a program changes
    one by assigning a whole list, as `calendar`'s documentation does.
    """

    def get(self: HTMLCalendar) -> object:
        return to_poop(getattr(self._native, name))

    def put(self: HTMLCalendar, value: object) -> None:
        if isinstance(getattr(calendar.HTMLCalendar, name), list):
            setattr(self._native, name, _texts(value, name))
        else:
            setattr(self._native, name, a_text(value, name, "value", ""))

    return property(get, put)


@final
class HTMLCalendar(BaseCalendar, name="HTMLCalendar"):
    """`calendar.HTMLCalendar`: a calendar laid out as HTML tables."""

    __slots__ = ()

    def __init__(self, firstweekday: Number = 0) -> None:
        self._native = _native_calendar(self, calendar.HTMLCalendar)(
            an_int(firstweekday, "HTMLCalendar", "firstweekday")
        )

    cssclasses = _css("cssclasses")
    cssclasses_weekday_head = _css("cssclasses_weekday_head")
    cssclass_noday = _css("cssclass_noday")
    cssclass_month_head = _css("cssclass_month_head")
    cssclass_month = _css("cssclass_month")
    cssclass_year_head = _css("cssclass_year_head")
    cssclass_year = _css("cssclass_year")

    def formatday(self, day: Number, weekday: Number) -> Str:
        return Str(
            _answer(
                past(self._native).formatday,
                an_int(day, "formatday", "day"),
                an_int(weekday, "formatday", "weekday"),
            )
        )

    def formatweek(self, theweek: List) -> Str:
        return Str(_answer(past(self._native).formatweek, _week(theweek, "formatweek")))

    def formatweekday(self, day: Number) -> Str:
        return Str(
            _answer(
                past(self._native).formatweekday, an_int(day, "formatweekday", "day")
            )
        )

    def formatweekheader(self) -> Str:
        return Str(past(self._native).formatweekheader())

    def formatmonthname(
        self, theyear: Number, themonth: Number, withyear: Flag = None
    ) -> Str:
        return Str(
            _answer(
                past(self._native).formatmonthname,
                an_int(theyear, "formatmonthname", "theyear"),
                an_int(themonth, "formatmonthname", "themonth"),
                withyear=_unwrap_bool(withyear, True),
            )
        )

    def formatmonth(
        self, theyear: Number, themonth: Number, withyear: Flag = None
    ) -> Str:
        return Str(
            _answer(
                past(self._native).formatmonth,
                an_int(theyear, "formatmonth", "theyear"),
                an_int(themonth, "formatmonth", "themonth"),
                withyear=_unwrap_bool(withyear, True),
            )
        )

    def formatyear(self, theyear: Number, width: Number = 3) -> Str:
        return Str(
            _answer(
                past(self._native).formatyear,
                an_int(theyear, "formatyear", "theyear"),
                an_int(width, "formatyear", "width"),
            )
        )

    def formatyearpage(
        self,
        theyear: Number,
        width: Number = 3,
        css: Str | NoneClass | None = None,
        encoding: Str | NoneClass | None = None,
    ) -> Bytes:
        # Python answers the page encoded, as bytes, so it can be written to a
        # file as it is; `css=None` leaves the stylesheet link out.
        return Bytes(
            _answer(
                past(self._native).formatyearpage,
                an_int(theyear, "formatyearpage", "theyear"),
                an_int(width, "formatyearpage", "width"),
                css=_css_link(css, "formatyearpage"),
                encoding=_encoding(encoding, "formatyearpage"),
            )
        )

    def formatmonthpage(
        self,
        theyear: Number,
        themonth: Number,
        *,
        css: Str | NoneClass | None = None,
        encoding: Str | NoneClass | None = None,
    ) -> Bytes:
        return Bytes(
            _answer(
                past(self._native).formatmonthpage,
                an_int(theyear, "formatmonthpage", "theyear"),
                an_int(themonth, "formatmonthpage", "themonth"),
                css=_css_link(css, "formatmonthpage"),
                encoding=_encoding(encoding, "formatmonthpage"),
            )
        )


_DEFAULT_CSS = "calendar.css"


def _css_link(value: object, selector: str) -> str | None:
    # An omitted `css` is `calendar.css`, Python's default; `None` written out
    # leaves the link out, as in Python.
    if value is None:
        return _DEFAULT_CSS
    if _is_absent(value):
        return None
    return a_text(value, selector, "css", _DEFAULT_CSS)


def _encoding(value: object, selector: str) -> str | None:
    return None if _is_absent(value) else a_text(value, selector, "encoding", "")


@final
class Calendar(Object, name="Calendar"):
    """Python's `calendar`, as a class: `Calendar.isleap(2028)`.

    Every name in Python 3.15's `calendar.__all__` but the ones the ADR leaves
    out. `tests/test_types/test_calendar.py` holds the class to it, so a name
    a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    Calendar = BaseCalendar
    TextCalendar = TextCalendar
    HTMLCalendar = HTMLCalendar
    IllegalMonthError = IllegalMonthError
    IllegalWeekdayError = IllegalWeekdayError
    Day = Day
    Month = Month

    MONDAY = Day.MONDAY
    TUESDAY = Day.TUESDAY
    WEDNESDAY = Day.WEDNESDAY
    THURSDAY = Day.THURSDAY
    FRIDAY = Day.FRIDAY
    SATURDAY = Day.SATURDAY
    SUNDAY = Day.SUNDAY

    JANUARY = Month.JANUARY
    FEBRUARY = Month.FEBRUARY
    MARCH = Month.MARCH
    APRIL = Month.APRIL
    MAY = Month.MAY
    JUNE = Month.JUNE
    JULY = Month.JULY
    AUGUST = Month.AUGUST
    SEPTEMBER = Month.SEPTEMBER
    OCTOBER = Month.OCTOBER
    NOVEMBER = Month.NOVEMBER
    DECEMBER = Month.DECEMBER

    day_name = _names(calendar.day_name)
    day_abbr = _names(calendar.day_abbr)
    month_name = _names(calendar.month_name)
    month_abbr = _names(calendar.month_abbr)
    standalone_month_name = _names(calendar.standalone_month_name)
    standalone_month_abbr = _names(calendar.standalone_month_abbr)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Calendar has no instances — send its functions to the class, "
            "as in Calendar.isleap(2028), or make a Calendar.TextCalendar()"
        )

    # The module-wide first weekday is `calendar`'s own, as in Python:
    # `setfirstweekday` changes what `month`, `monthcalendar` and the rest lay
    # out for the rest of the run.

    @staticmethod
    def setfirstweekday(firstweekday: Number) -> NoneClass:
        _answer(
            calendar.setfirstweekday,
            an_int(firstweekday, "setfirstweekday", "firstweekday"),
        )
        return none

    @staticmethod
    def firstweekday() -> Int:
        return Int(calendar.firstweekday())

    @staticmethod
    def isleap(year: Number) -> Boolean:
        return to_boolean(calendar.isleap(an_int(year, "isleap", "year")))

    @staticmethod
    def leapdays(y1: Number, y2: Number) -> Int:
        return Int(
            calendar.leapdays(
                an_int(y1, "leapdays", "y1"), an_int(y2, "leapdays", "y2")
            )
        )

    @staticmethod
    def weekday(year: Number, month: Number, day: Number) -> Day:
        return _day(
            _answer(
                calendar.weekday,
                an_int(year, "weekday", "year"),
                an_int(month, "weekday", "month"),
                an_int(day, "weekday", "day"),
            )
        )

    @staticmethod
    def monthrange(year: Number, month: Number) -> Tuple:
        first, days = _answer(
            calendar.monthrange,
            an_int(year, "monthrange", "year"),
            an_int(month, "monthrange", "month"),
        )
        return Tuple(_day(first), Int(days))

    @staticmethod
    def monthcalendar(year: Number, month: Number) -> List:
        return to_poop(
            _answer(
                calendar.monthcalendar,
                an_int(year, "monthcalendar", "year"),
                an_int(month, "monthcalendar", "month"),
            )
        )

    @staticmethod
    def prmonth(
        theyear: Number, themonth: Number, w: Number = 0, l: Number = 0
    ) -> NoneClass:
        _answer(calendar.prmonth, *_month_args("prmonth", theyear, themonth, w, l))
        return none

    @staticmethod
    def month(theyear: Number, themonth: Number, w: Number = 0, l: Number = 0) -> Str:
        return Str(
            _answer(calendar.month, *_month_args("month", theyear, themonth, w, l))
        )

    @staticmethod
    def prcal(
        theyear: Number,
        w: Number = 0,
        l: Number = 0,
        c: Number = 6,
        m: Number = 3,
    ) -> NoneClass:
        _answer(calendar.prcal, *_year_args("prcal", theyear, w, l, c, m))
        return none

    @staticmethod
    def calendar(
        theyear: Number,
        w: Number = 2,
        l: Number = 1,
        c: Number = 6,
        m: Number = 3,
    ) -> Str:
        return Str(
            _answer(calendar.calendar, *_year_args("calendar", theyear, w, l, c, m))
        )

    @staticmethod
    def timegm(tuple: List | Tuple) -> Int:  # noqa: A002 — calendar's name
        return Int(_answer(calendar.timegm, _time_tuple(tuple, "timegm")))

    @staticmethod
    def weekheader(width: Number) -> Str:
        return Str(calendar.weekheader(an_int(width, "weekheader", "width")))


for _cls, _name in (
    (IllegalMonthError, "IllegalMonthError"),
    (IllegalWeekdayError, "IllegalWeekdayError"),
):
    cloak(_cls, _name)
