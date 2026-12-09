import calendar
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types.calendar_ import Calendar

if TYPE_CHECKING:
    from collections.abc import Iterator

# Locale-bound subclasses and the `datetime.date` answers ADR 121 leaves out.
_LEFT_OUT = frozenset({"LocaleTextCalendar", "LocaleHTMLCalendar"})
_DATE_METHODS = frozenset({"itermonthdates", "monthdatescalendar", "yeardatescalendar"})


@pytest.fixture(autouse=True)
def _monday_first() -> Iterator[None]:
    # `setfirstweekday` is module-wide, in Python as here.
    yield
    calendar.setfirstweekday(calendar.MONDAY)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(kind: str, send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_calendar_mirrors_every_name_of_the_calendar_module() -> None:
    mirrored = {name for name in vars(Calendar) if not name.startswith("_")}
    assert mirrored == set(calendar.__all__) - _LEFT_OUT


@pytest.mark.parametrize(
    ("name", "native"),
    [
        ("Calendar", calendar.Calendar),
        ("TextCalendar", calendar.TextCalendar),
        ("HTMLCalendar", calendar.HTMLCalendar),
    ],
)
def test_a_calendar_class_answers_every_method_of_python_s(
    name: str, native: type
) -> None:
    mine = getattr(Calendar, name)
    public = {n for n in dir(native) if not n.startswith("_")} - _DATE_METHODS
    answered = {n for cls in mine.__mro__ for n in vars(cls) if not n.startswith("_")}
    assert public <= answered


def test_calendar_is_named_calendar(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Calendar.name().print()", capsys) == "Calendar\n"


def test_calendar_has_no_instances() -> None:
    assert (
        "TypeError: Calendar has no instances — send its functions to the "
        "class, as in Calendar.isleap(2028), or make a Calendar.TextCalendar()"
    ) in _refusal("Calendar()")


def test_calendar_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Calendar = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Calendar.isleap(2028)", "True"),
        ("Calendar.isleap(2026)", "False"),
        ("Calendar.leapdays(2000, 2030)", "8"),
        ("Calendar.weekday(2026, 12, 8).repr()", "Day.TUESDAY"),
        ("Calendar.weekday(2026, 12, 8) + 1", "2"),
        ("Calendar.monthrange(2026, 2).repr()", "(Day.SUNDAY, 28)"),
        ("Calendar.monthcalendar(2026, 2).at(0).repr()", "[0, 0, 0, 0, 0, 0, 1]"),
        ("Calendar.firstweekday()", "0"),
        ("Calendar.weekheader(2)", "Mo Tu We Th Fr Sa Su"),
        ("Calendar.timegm((1970, 1, 2, 0, 0, 0))", "86400"),
        ("Calendar.timegm([1970, 1, 1, 1, 0, 0])", "3600"),
        ("Calendar.month_name.at(1)", "January"),
        ("Calendar.month_abbr.at(12)", "Dec"),
        ("Calendar.day_name.at(0)", "Monday"),
        ("Calendar.day_abbr.at(6)", "Sun"),
        ("Calendar.standalone_month_name.at(2)", "February"),
        ("Calendar.standalone_month_abbr.len()", "13"),
        ("Calendar.SUNDAY", "6"),
        ("Calendar.DECEMBER", "12"),
        ("Calendar.Day(2).repr()", "Day.WEDNESDAY"),
        ("Calendar.Month.MARCH.repr()", "Month.MARCH"),
        ("Calendar.prmonth(2026, 2, 2, 1)", None),
    ],
)
def test_a_function_answers_what_calendar_answers(
    send: str, printed: str | None, capsys: pytest.CaptureFixture[str]
) -> None:
    out = _printed(f"({send}).print()", capsys)
    if printed is not None:
        assert out == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "native"),
    [
        ("Calendar.month(2026, 2)", calendar.month(2026, 2)),
        ("Calendar.month(2026, 2, w=3, l=2)", calendar.month(2026, 2, w=3, l=2)),
        ("Calendar.calendar(2026)", calendar.calendar(2026)),
        ("Calendar.calendar(2026, 2, 1, 6, 2)", calendar.calendar(2026, 2, 1, 6, 2)),
    ],
)
def test_a_text_layout_is_calendar_s(
    send: str, native: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{native}\n"


def test_prmonth_and_prcal_print_calendar_s_layout(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed("Calendar.prmonth(2026, 2)\nCalendar.prcal(2026)", capsys)
    assert out == calendar.month(2026, 2) + calendar.calendar(2026, 0, 0)


def test_setfirstweekday_changes_the_module_s_layout(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Calendar.setfirstweekday(Calendar.SUNDAY)\n"
        "Calendar.firstweekday().print()\n"
        "Calendar.weekheader(2).print()\n"
        "Calendar.setfirstweekday(0).print()"
    )
    assert _printed(source, capsys) == "6\nSu Mo Tu We Th Fr Sa\nNone\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Calendar.Calendar().class_name()", "Calendar"),
        ("Calendar.TextCalendar().class_name()", "TextCalendar"),
        ("Calendar.HTMLCalendar().class_name()", "HTMLCalendar"),
        ("Calendar.Calendar(6).firstweekday", "6"),
        ("Calendar.Calendar(6).getfirstweekday()", "6"),
        ("list(Calendar.Calendar(6).iterweekdays())", "6 0 1 2 3 4 5"),
        ("Calendar.Calendar().iterweekdays()", "<iterweekdays>"),
        ("list(Calendar.Calendar().itermonthdays(2026, 2)).at(6)", "1"),
        ("list(Calendar.Calendar().itermonthdays2(2026, 2)).at(6).repr()", "(1, 6)"),
        (
            "list(Calendar.Calendar().itermonthdays3(2026, 2)).at(0).repr()",
            "(2026, 1, 26)",
        ),
        (
            "list(Calendar.Calendar().itermonthdays4(2026, 2)).at(0).repr()",
            "(2026, 1, 26, 0)",
        ),
        ("Calendar.Calendar().monthdayscalendar(2026, 2).len()", "5"),
        (
            "Calendar.Calendar().monthdays2calendar(2026, 2).at(0).at(6).repr()",
            "(1, 6)",
        ),
        ("Calendar.Calendar().yeardayscalendar(2026).len()", "4"),
        ("Calendar.Calendar().yeardays2calendar(2026, 6).len()", "2"),
    ],
)
def test_a_calendar_object_answers_what_python_s_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_firstweekday_is_an_attribute_a_program_assigns(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "c = Calendar.TextCalendar()\n"
        "c.firstweekday = 6\n"
        "c.formatweekheader(2).print()\n"
        "c.setfirstweekday(0)\n"
        "c.firstweekday.print()"
    )
    assert _printed(source, capsys) == "Su Mo Tu We Th Fr Sa\n0\n"


@pytest.mark.parametrize(
    ("send", "native"),
    [
        ("c.formatmonth(2026, 2)", calendar.TextCalendar().formatmonth(2026, 2)),
        (
            "c.formatyear(2026, 2, 1, 6, 2)",
            calendar.TextCalendar().formatyear(2026, 2, 1, 6, 2),
        ),
        ("c.formatday(5, 0, 3)", "  5"),
        ("c.formatweekday(0, 9)", calendar.TextCalendar().formatweekday(0, 9)),
        ("c.formatweekheader(3)", "Mon Tue Wed Thu Fri Sat Sun"),
        (
            "c.formatmonthname(2026, 2, 20)",
            calendar.TextCalendar().formatmonthname(2026, 2, 20),
        ),
        ("c.formatmonthname(2026, 2, 10, withyear=False)", " February "),
        ("c.formatweek([(1, 0), (2, 1), (0, 2)], 2)", " 1  2   "),
    ],
)
def test_a_text_calendar_lays_out_as_python_s(
    send: str, native: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"c = Calendar.TextCalendar()\n({send}).print()"
    assert _printed(source, capsys) == f"{native}\n"


def test_a_text_calendar_prints_as_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "c = Calendar.TextCalendar()\n"
        "c.prmonth(2026, 2)\n"
        "c.pryear(2026)\n"
        "c.prweek([(1, 0), (2, 1)], 2)"
    )
    native = calendar.TextCalendar()
    expected = native.formatmonth(2026, 2) + native.formatyear(2026, 0, 0) + " 1  2"
    assert _printed(source, capsys) == expected


@pytest.mark.parametrize(
    ("send", "native"),
    [
        ("h.formatmonth(2026, 2)", calendar.HTMLCalendar().formatmonth(2026, 2)),
        (
            "h.formatmonth(2026, 2, withyear=False)",
            calendar.HTMLCalendar().formatmonth(2026, 2, withyear=False),
        ),
        ("h.formatyear(2026, 4)", calendar.HTMLCalendar().formatyear(2026, 4)),
        ("h.formatday(0, 3)", '<td class="noday">&nbsp;</td>'),
        ("h.formatday(5, 0)", '<td class="mon">5</td>'),
        ("h.formatweekday(6)", '<th class="sun">Sun</th>'),
        ("h.formatweekheader()", calendar.HTMLCalendar().formatweekheader()),
        (
            "h.formatmonthname(2026, 2)",
            calendar.HTMLCalendar().formatmonthname(2026, 2),
        ),
        ("h.formatweek([(1, 0)])", '<tr><td class="mon">1</td></tr>'),
    ],
)
def test_an_html_calendar_lays_out_as_python_s(
    send: str, native: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"h = Calendar.HTMLCalendar()\n({send}).print()"
    assert _printed(source, capsys) == f"{native}\n"


@pytest.mark.parametrize(
    ("send", "native"),
    [
        ("h.formatyearpage(2026)", calendar.HTMLCalendar().formatyearpage(2026)),
        (
            'h.formatyearpage(2026, 3, "x.css", "ascii")',
            calendar.HTMLCalendar().formatyearpage(2026, 3, "x.css", "ascii"),
        ),
        (
            "h.formatyearpage(2026, css=None)",
            calendar.HTMLCalendar().formatyearpage(2026, css=None),
        ),
        (
            "h.formatmonthpage(2026, 2)",
            calendar.HTMLCalendar().formatmonthpage(2026, 2),
        ),
    ],
)
def test_an_html_page_is_calendar_s_bytes(
    send: str, native: bytes, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"h = Calendar.HTMLCalendar()\n({send} == {native!r}).print()"
    assert _printed(source, capsys) == "True\n"


def test_an_html_calendar_s_css_classes_are_attributes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "h = Calendar.HTMLCalendar()\n"
        "h.cssclass_noday.print()\n"
        'h.cssclass_noday = "empty"\n'
        'h.cssclasses = ["a", "b", "c", "d", "e", "f", "g"]\n'
        "h.formatday(0, 0).print()\n"
        "h.formatday(3, 1).print()\n"
        "h.cssclasses.at(6).print()\n"
        "(h.cssclass_month, h.cssclass_month_head, h.cssclass_year,"
        " h.cssclass_year_head, h.cssclasses_weekday_head.at(0)).print()"
    )
    assert _printed(source, capsys) == (
        "noday\n"
        '<td class="empty">&nbsp;</td>\n'
        '<td class="b">3</td>\n'
        "g\n"
        "month month year year mon\n"
    )


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        (
            "IndexError",
            "Calendar.monthrange(2026, 13)",
            "bad month number 13; must be 1-12",
        ),
        (
            "ValueError",
            "Calendar.monthcalendar(2026, 0)",
            "bad month number 0; must be 1-12",
        ),
        (
            "Calendar.IllegalMonthError",
            "list(Calendar.Calendar().itermonthdays(2026, 13))",
            "bad month number 13; must be 1-12",
        ),
        (
            "Calendar.IllegalWeekdayError",
            "Calendar.setfirstweekday(9)",
            "bad weekday number 9; must be 0 (Monday) to 6 (Sunday)",
        ),
        (
            "ValueError",
            "Calendar.weekday(2026, 1, 40)",
            "day 40 must be in range 1..31 for month 1 in year 2026",
        ),
    ],
)
def test_a_wrong_value_raises_calendar_s_exception(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Calendar.isleap("2028")', "#isleap's year must be an int, got a str"),
        ("Calendar.timegm(5)", "#timegm expects a tuple, got an int"),
        (
            'Calendar.timegm((1970, "1"))',
            "#timegm's tuple element must be an int, got a str",
        ),
        (
            "Calendar.TextCalendar().formatweek(5, 2)",
            "#formatweek expects a list of (day, weekday) pairs, got an int",
        ),
        (
            "Calendar.HTMLCalendar().cssclasses = 5",
            "#cssclasses expects a list of strs, got an int",
        ),
        (
            "Calendar.TextCalendar(1.5)",
            "#TextCalendar's firstweekday must be an int, got a float",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    if " = " in send:
        receiver, value = send.split(" = ")
        holder, attribute = receiver.rsplit(".", 1)
        source = (
            f"h = {holder}\n"
            f"Try(lambda: h.set_attr({attribute!r}, {value}))"
            ".except_(TypeError, lambda e: e.message().print()).run()"
        )
        assert _printed(source, capsys) == f"{sentence}\n"
    else:
        assert _caught("TypeError", send, capsys) == f"{sentence}\n"
