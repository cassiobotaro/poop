import datetime

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._bridge import to_poop, to_python
from poop.types._selectors import is_message
from poop.types.datetime_ import Date, DateTime, Time, TimeDelta, TimeZone


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


# What each type leaves out of its Python twin: `utcnow` and
# `utcfromtimestamp` are deprecated since 3.12. `timetuple` and
# `utctimetuple` answer `Time.struct_time` (ADR 141).
_UNMIRRORED = {
    "date": set(),
    "time": set(),
    "datetime": {"utcnow", "utcfromtimestamp"},
    "timedelta": set(),
    "timezone": set(),
}

_PAIRS = [
    (Date, datetime.date),
    (Time, datetime.time),
    (DateTime, datetime.datetime),
    (TimeDelta, datetime.timedelta),
    (TimeZone, datetime.timezone),
]


@pytest.mark.parametrize(("poop_type", "native"), _PAIRS)
def test_each_type_answers_every_name_of_its_python_twin(
    poop_type: type, native: type
) -> None:
    # A later Python's new method fails here rather than going unmirrored.
    answered = {
        name for cls in poop_type.__mro__ for name in vars(cls) if is_message(name)
    }
    expected = {name for name in dir(native) if is_message(name)}
    assert expected - _UNMIRRORED[native.__name__] <= answered
    assert not (_UNMIRRORED[native.__name__] & answered)


@pytest.mark.parametrize("name", ["Date", "Time", "DateTime", "TimeDelta", "TimeZone"])
def test_each_type_is_named_as_injected(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{name}.name().print()", capsys) == f"{name}\n"


@pytest.mark.parametrize("name", ["Date", "Time", "DateTime", "TimeDelta", "TimeZone"])
def test_each_type_cannot_be_shadowed(name: str) -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source(f"{name} = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Date(2026, 12, 7)", "2026-12-07"),
        ("Date(2026, 12, 7).repr()", "Date(2026, 12, 7)"),
        ("Date(2026, 12, 7).year", "2026"),
        ("Date(2026, 12, 7).month", "12"),
        ("Date(2026, 12, 7).day", "7"),
        ("Date(2026, 12, 7).weekday()", "0"),
        ("Date(2026, 12, 7).isoweekday()", "1"),
        ("Date(2026, 12, 7).toordinal()", "739957"),
        (
            "Date(2026, 12, 7).isocalendar().repr()",
            "IsoCalendarDate(year=2026, week=50, weekday=1)",
        ),
        ("Date(2026, 12, 7).isocalendar().week", "50"),
        ("Date(2026, 12, 7).isoformat()", "2026-12-07"),
        ("Date(2026, 12, 7).ctime()", "Mon Dec  7 00:00:00 2026"),
        ('Date(2026, 12, 7).strftime("%d/%m/%Y")', "07/12/2026"),
        ('Date(2026, 12, 7).format("%A")', "Monday"),
        ("Date(2026, 12, 7).replace(day=25)", "2026-12-25"),
        ("Date(2026, 12, 7).replace(2027)", "2027-12-07"),
        ("Date.fromordinal(739957)", "2026-12-07"),
        ('Date.fromisoformat("2026-12-07")', "2026-12-07"),
        ("Date.fromisocalendar(2026, 50, 1)", "2026-12-07"),
        ('Date.strptime("07/12/2026", "%d/%m/%Y")', "2026-12-07"),
        ("Date.fromtimestamp(0).year", "1970"),
        ("Date.today().class_name()", "Date"),
        ("Date.min", "0001-01-01"),
        ("Date.max.year", "9999"),
        ("Date.resolution", "1 day, 0:00:00"),
        ("Time(9, 30)", "09:30:00"),
        ("Time()", "00:00:00"),
        ("Time(9, 30).repr()", "Time(9, 30)"),
        ("Time(9, 30, 15, 5).microsecond", "5"),
        ("Time(9, 30).hour", "9"),
        ("Time(9, 30).minute", "30"),
        ("Time(9, 30).second", "0"),
        ("Time(9, 30).fold", "0"),
        ("Time(9, 30).tzinfo", "None"),
        ("Time(9, 30).utcoffset()", "None"),
        ("Time(9, 30).dst()", "None"),
        ("Time(9, 30).tzname()", "None"),
        ("Time(9, tzinfo=TimeZone.utc).tzname()", "UTC"),
        ("Time(9, tzinfo=TimeZone.utc).utcoffset()", "0:00:00"),
        ("Time(9, tzinfo=TimeZone.utc).tzinfo.repr()", "TimeZone.utc"),
        ('Time(9, 30).isoformat("minutes")', "09:30"),
        ('Time(9, 30).strftime("%H:%M")', "09:30"),
        ("Time(9, 30).replace(minute=0)", "09:00:00"),
        ("Time(9, 30).replace(tzinfo=TimeZone.utc)", "09:30:00+00:00"),
        ('Time.fromisoformat("09:30")', "09:30:00"),
        ('Time.strptime("9h30", "%Hh%M")', "09:30:00"),
        ("Time.min", "00:00:00"),
        ("Time.max", "23:59:59.999999"),
        ("Time(0).not_()", "False"),
        ("DateTime(2026, 12, 7, 9, 30)", "2026-12-07 09:30:00"),
        ("DateTime(2026, 12, 7, 9, 30).repr()", "DateTime(2026, 12, 7, 9, 30)"),
        ("DateTime(2026, 12, 7, 9, 30).date()", "2026-12-07"),
        ("DateTime(2026, 12, 7, 9, 30).time()", "09:30:00"),
        (
            "DateTime(2026, 12, 7, 9, tzinfo=TimeZone.utc).timetz()",
            "09:00:00+00:00",
        ),
        ("DateTime(2026, 12, 7, 9, 30).year", "2026"),
        ("DateTime(2026, 12, 7, 9, 30).hour", "9"),
        ("DateTime(2026, 12, 7, 9, 30).weekday()", "0"),
        ("DateTime(2026, 12, 7, 9, 30).is_instance(Date)", "True"),
        ("Date(2026, 12, 7).is_instance(DateTime)", "False"),
        ("DateTime(2026, 12, 7, 9, 30).isoformat()", "2026-12-07T09:30:00"),
        (
            'DateTime(2026, 12, 7, 9, 30).isoformat(" ", "minutes")',
            "2026-12-07 09:30",
        ),
        ("DateTime(2026, 12, 7, 9, 30).replace(hour=10)", "2026-12-07 10:30:00"),
        ("DateTime(2026, 12, 7, 9, 30).replace(2027, fold=1).fold", "1"),
        ("DateTime(1970, 1, 1, tzinfo=TimeZone.utc).timestamp()", "0.0"),
        (
            "DateTime(2026, 12, 7, 12, tzinfo=TimeZone.utc)"
            ".astimezone(TimeZone(TimeDelta(hours=-3)))",
            "2026-12-07 09:00:00-03:00",
        ),
        ("DateTime.now().class_name()", "DateTime"),
        ("DateTime.now(TimeZone.utc).tzname()", "UTC"),
        ("DateTime.today().class_name()", "DateTime"),
        ("DateTime.fromtimestamp(0, TimeZone.utc)", "1970-01-01 00:00:00+00:00"),
        ('DateTime.fromisoformat("2026-12-07T09:30")', "2026-12-07 09:30:00"),
        ("DateTime.fromordinal(739957)", "2026-12-07 00:00:00"),
        ("DateTime.fromisocalendar(2026, 50, 1)", "2026-12-07 00:00:00"),
        (
            'DateTime.strptime("07/12/2026 09:30", "%d/%m/%Y %H:%M")',
            "2026-12-07 09:30:00",
        ),
        ("DateTime.combine(Date(2026, 12, 7), Time(9, 30))", "2026-12-07 09:30:00"),
        (
            "DateTime.combine(Date(2026, 12, 7), Time(9), TimeZone.utc)",
            "2026-12-07 09:00:00+00:00",
        ),
        ("DateTime.min", "0001-01-01 00:00:00"),
        ("TimeDelta(days=1, hours=2)", "1 day, 2:00:00"),
        ("TimeDelta(1.5)", "1 day, 12:00:00"),
        ("TimeDelta(weeks=1).days", "7"),
        ("TimeDelta(hours=2).seconds", "7200"),
        ("TimeDelta(milliseconds=1).microseconds", "1000"),
        ("TimeDelta(minutes=1).total_seconds()", "60.0"),
        ("TimeDelta(hours=-1).repr()", "TimeDelta(days=-1, seconds=82800)"),
        ("TimeDelta(hours=-1).abs()", "1:00:00"),
        ("TimeDelta(hours=1).negated()", "-1 day, 23:00:00"),
        ("TimeDelta().not_()", "True"),
        ("TimeDelta.max.days", "999999999"),
        ("TimeDelta.resolution", "0:00:00.000001"),
        ("TimeZone.utc", "UTC"),
        ("TimeZone.utc.repr()", "TimeZone.utc"),
        ('TimeZone(TimeDelta(hours=-3), "BRT")', "BRT"),
        ("TimeZone(TimeDelta(hours=-3))", "UTC-03:00"),
        ("TimeZone(TimeDelta(hours=-3)).utcoffset(None)", "-1 day, 21:00:00"),
        ('TimeZone(TimeDelta(hours=-3), "BRT").tzname(None)', "BRT"),
        ("TimeZone.utc.dst(None)", "None"),
        ("TimeZone.utc.utcoffset(DateTime.now())", "0:00:00"),
        (
            "TimeZone.utc.fromutc(DateTime(2026, 1, 1, tzinfo=TimeZone.utc))",
            "2026-01-01 00:00:00+00:00",
        ),
        ("TimeZone.min", "UTC-23:59"),
        ("TimeZone.max", "UTC+23:59"),
    ],
)
def test_each_message_answers_what_python_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("expression", "printed"),
    [
        ("Date(2026, 12, 7) + TimeDelta(days=30)", "2027-01-06"),
        ("TimeDelta(days=30) + Date(2026, 12, 7)", "2027-01-06"),
        ("Date(2026, 12, 7) - TimeDelta(days=7)", "2026-11-30"),
        ("Date(2027, 1, 1) - Date(2026, 12, 7)", "25 days, 0:00:00"),
        ("DateTime(2026, 12, 7, 9) + TimeDelta(hours=1)", "2026-12-07 10:00:00"),
        ("DateTime(2026, 12, 7, 9) - DateTime(2026, 12, 7)", "9:00:00"),
        ("TimeDelta(hours=1) + TimeDelta(minutes=30)", "1:30:00"),
        ("TimeDelta(hours=1) - TimeDelta(minutes=30)", "0:30:00"),
        ("TimeDelta(hours=1) * 2", "2:00:00"),
        ("TimeDelta(hours=1) * 2.5", "2:30:00"),
        ("3 * TimeDelta(hours=1)", "3:00:00"),
        ("TimeDelta(hours=1) / TimeDelta(minutes=15)", "4.0"),
        ("TimeDelta(hours=1) / 4", "0:15:00"),
        ("TimeDelta(hours=1) // TimeDelta(minutes=25)", "2"),
        ("TimeDelta(hours=1) // 7", "0:08:34.285714"),
        ("TimeDelta(hours=1) % TimeDelta(minutes=25)", "0:10:00"),
        (
            "TimeDelta(days=1).divmod(TimeDelta(hours=5)).repr()",
            ("(4, TimeDelta(seconds=14400))"),
        ),
        ("Date(2026, 12, 7) < Date(2027, 1, 1)", "True"),
        ("Date(2026, 12, 7) >= Date(2027, 1, 1)", "False"),
        ("Time(9) <= Time(10)", "True"),
        ("DateTime(2026, 1, 1) > DateTime(2025, 1, 1)", "True"),
        ("TimeDelta(1) > TimeDelta(0)", "True"),
        ("Date(2026, 12, 7) == Date(2026, 12, 7)", "True"),
        ("Date(2026, 12, 7) != Date(2026, 12, 8)", "True"),
        ("Date(2026, 12, 7) == DateTime(2026, 12, 7)", "False"),
        ("Date(2026, 12, 7) == 5", "False"),
        ("TimeZone.utc == TimeZone(TimeDelta(0))", "True"),
        ("Date(2026, 12, 7).hash() == Date(2026, 12, 7).hash()", "True"),
        ("{Date(2026, 12, 7): 1}.at(Date(2026, 12, 7))", "1"),
        (
            "[Date(2027, 1, 1), Date(2026, 12, 7)].sorted().repr()",
            ("[Date(2026, 12, 7), Date(2027, 1, 1)]"),
        ),
    ],
)
def test_operators_follow_python(
    expression: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({expression}).print()", capsys) == f"{printed}\n"


def test_a_constant_is_an_attribute(capsys: pytest.CaptureFixture[str]) -> None:
    source = "Date.min.year.print()\nTimeZone.utc.tzname(None).print()"
    assert _printed(source, capsys) == "1\nUTC\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("Date(2026, 13, 1)", "ValueError: month must be in 1..12, not 13"),
        ('Date("2026", 1, 1)', "TypeError: Date's year must be an int, got a str"),
        ("Date(True, 1, 1)", "TypeError: Date's year must be an int, got a bool"),
        (
            "Time(9, tzinfo=5)",
            "TypeError: Time's tzinfo must be a TimeZone, a ZoneInfo or none, got an int",
        ),
        ("DateTime(2026, 1, 1, 25)", "ValueError: hour must be in 0..23, not 25"),
        ("Time(fold=2)", "ValueError: fold must be either 0 or 1"),
        (
            'TimeDelta(days="x")',
            "TypeError: TimeDelta's days must be an int or a float, got a str",
        ),
        (
            "TimeDelta(days=10 ** 9)",
            "OverflowError: days=1000000000; must have magnitude <= 999999999",
        ),
        (
            "TimeZone(TimeDelta(hours=30))",
            "ValueError: TimeZone's offset must be strictly between "
            "-TimeDelta(hours=24) and TimeDelta(hours=24), "
            "got TimeDelta(days=1, seconds=21600)",
        ),
        ("TimeZone(5)", "TypeError: TimeZone's offset must be a TimeDelta, got an int"),
        (
            "TimeZone(TimeDelta(0), 5)",
            "TypeError: TimeZone's name must be a str, got an int",
        ),
        (
            "Date(2026, 1, 1) < DateTime(2026, 1, 1)",
            "TypeError: Date does not understand #< with a DateTime",
        ),
        ("Date(2026, 1, 1) + 1", "TypeError: Date does not understand #+ with an int"),
        (
            "TimeZone.utc + TimeDelta(1)",
            "TypeError: TimeZone does not understand #+ with a TimeDelta",
        ),
        (
            "TimeZone.utc < TimeZone.utc",
            "TypeError: TimeZone does not understand #< with a TimeZone",
        ),
        (
            "DateTime.now() - DateTime.now(TimeZone.utc)",
            "TypeError: can't subtract offset-naive and offset-aware datetimes",
        ),
        (
            "DateTime.now() < DateTime.now(TimeZone.utc)",
            "TypeError: can't compare offset-naive and offset-aware datetimes",
        ),
        ("5 - TimeDelta(1)", "TypeError: int does not understand #- with a TimeDelta"),
        (
            'Date(2026, 1, 1).set_attr("year", 5)',
            "AttributeError: Date computes #year — it cannot be assigned",
        ),
        ("TimeDelta(1) / 0", "ZeroDivisionError: division by zero"),
        ("Date.max + TimeDelta(1)", "OverflowError: date value out of range"),
        ('Date.fromisoformat("x")', "ValueError: Invalid isoformat string: 'x'"),
        (
            "Date.fromisoformat(5)",
            "TypeError: #fromisoformat's date_string must be a str, got an int",
        ),
        (
            "Time.fromisoformat(5)",
            "TypeError: #fromisoformat's time_string must be a str, got an int",
        ),
        ("Date.fromordinal(0)", "ValueError: ordinal must be >= 1"),
        (
            "Date.fromtimestamp('x')",
            "TypeError: #fromtimestamp's timestamp must be an int or a float, got a str",
        ),
        (
            'Date.strptime("x", "%Y")',
            "ValueError: time data 'x' does not match format '%Y'",
        ),
        (
            "Date(2026, 1, 1).strftime(5)",
            "TypeError: #strftime's format must be a str, got an int",
        ),
        (
            "Date(2026, 1, 1).replace(month='x')",
            "TypeError: #replace's month must be an int, got a str",
        ),
        (
            'DateTime(2026, 1, 1).isoformat("ab")',
            "TypeError: #isoformat's sep must be one character, got 'ab'",
        ),
        ('Time().isoformat("x")', "ValueError: Unknown timespec value"),
        (
            "DateTime.combine(1, Time())",
            "TypeError: #combine's date must be a Date, got an int",
        ),
        (
            "DateTime.combine(Date(2026, 1, 1), 1)",
            "TypeError: #combine's time must be a Time, got an int",
        ),
        (
            "DateTime.now(5)",
            "TypeError: #now's tzinfo must be a TimeZone, a ZoneInfo or none, got an int",
        ),
        (
            "TimeZone.utc.utcoffset(5)",
            "TypeError: #utcoffset's dt must be a DateTime or none, got an int",
        ),
        (
            "TimeZone.utc.fromutc(5)",
            "TypeError: #fromutc's dt must be a DateTime, got an int",
        ),
        (
            "TimeZone.utc.fromutc(DateTime(2026, 1, 1))",
            "ValueError: #fromutc's dt must have this TimeZone as tzinfo",
        ),
        (
            "TimeDelta(1).divmod(Date(2026, 1, 1))",
            "TypeError: TimeDelta does not understand #divmod with a Date",
        ),
    ],
)
def test_refusals(send: str, refusal: str) -> None:
    assert refusal in _refusal(f"({send}).print()")


def test_a_refusal_is_caught_as_its_mirror(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Try(lambda: Date(2026, 13, 1))"
        ".except_(ValueError, lambda e: e.message().print()).run()"
    )
    assert _printed(source, capsys) == "month must be in 1..12, not 13\n"


@pytest.mark.parametrize(
    "native",
    [
        datetime.date(2026, 12, 7),
        datetime.time(9, 30),
        datetime.datetime(2026, 12, 7, 9, 30),
        datetime.timedelta(hours=1),
        datetime.UTC,
    ],
)
def test_the_bridge_round_trips(native: object) -> None:
    wrapped = to_poop(native)
    assert (
        type(wrapped).__name__
        == {
            "date": "Date",
            "time": "Time",
            "datetime": "DateTime",
            "timedelta": "TimeDelta",
            "timezone": "TimeZone",
        }[type(native).__name__]
    )
    assert to_python(wrapped) == native


def test_python_negation_is_negated() -> None:
    # A program spells it `.negated()`; Python's `-` reaches the same answer.
    assert str(-TimeDelta._of(datetime.timedelta(hours=1))) == "-1 day, 23:00:00"
