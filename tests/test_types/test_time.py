import time

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types.datetime_ import Time


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


# What `Time` leaves out of the `time` module (ADR 141): `strptime` is
# `datetime.time`'s, which `Time` already answers; setting a clock and
# `tzset` change the process, not the program; `pthread_getcpuclockid` names
# a thread POOP cannot reach.
_LEFT_OUT = {
    "strptime",
    "clock_settime",
    "clock_settime_ns",
    "tzset",
    "pthread_getcpuclockid",
}


def test_every_time_name_is_answered_or_left_out() -> None:
    public = {name for name in dir(time) if not name.startswith("_")}
    missing = sorted(public - _LEFT_OUT - set(dir(Time)))
    assert missing == []
    # `Time.strptime` is there, and is `datetime.time`'s.
    assert _LEFT_OUT & set(dir(Time)) == {"strptime"}


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Time.time().is_instance(float).print()", "True"),
        ("Time.time_ns().is_instance(int).print()", "True"),
        ("(Time.monotonic() <= Time.monotonic()).print()", "True"),
        ("Time.perf_counter_ns().is_instance(int).print()", "True"),
        ("Time.process_time().is_instance(float).print()", "True"),
        ("Time.gmtime(0).tm_year.print()", "1970"),
        ("Time.gmtime(86400).tm_yday.print()", "2"),
        ("Time.gmtime(0).tm_zone.is_instance(str).print()", "True"),
        ("Time.gmtime(0).at(0).print()", "1970"),
        ("Time.gmtime(0).len().print()", "9"),
        ('Time.strftime("%Y-%m-%d", Time.gmtime(86400)).print()', "1970-01-02"),
        (
            'Time.strftime("%Y", [2026, 12, 8, 9, 30, 0, 1, 342, 0]).print()',
            "2026",
        ),
        ("Time.asctime(Time.gmtime(0)).print()", "Thu Jan  1 00:00:00 1970"),
        ("Time.mktime(Time.localtime(100)).print()", "100.0"),
        ('Time.get_clock_info("monotonic").monotonic.print()', "True"),
        ('Time.get_clock_info("time").adjustable.print()', "True"),
        ("Time.timezone.is_instance(int).print()", "True"),
        ("Time.daylight.is_instance(int).print()", "True"),
        ("Time.tzname.len().print()", "2"),
        (
            "Time.struct_time([2026, 12, 8, 9, 30, 0, 1, 342, 0]).tm_hour.print()",
            "9",
        ),
        ("Time.struct_time.n_sequence_fields.print()", "9"),
    ],
)
def test_time_answers_the_time_module(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(source, capsys) == f"{expected}\n"


def test_sleep_waits(capsys: pytest.CaptureFixture[str]) -> None:
    source = "t = Time.perf_counter()\nTime.sleep(0.02)\n(Time.perf_counter() - t >= 0.02).print()"
    assert _printed(source, capsys) == "True\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        # The class answers the module's; an instance answers datetime.time's.
        ('Time(9, 30).strftime("%H:%M").print()', "09:30"),
        ("Time(9, 30).tzname().print()", "None"),
        ('Time.strptime("09:30", "%H:%M").print()', "09:30:00"),
        ("Time.min.print()", "00:00:00"),
    ],
)
def test_an_instance_keeps_datetime_time(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(source, capsys) == f"{expected}\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("DateTime(2026, 12, 8, 9, 30).timetuple().tm_yday.print()", "342"),
        ("Date(2026, 12, 8).timetuple().tm_mon.print()", "12"),
        ("DateTime(2026, 12, 8, 9, 30).utctimetuple().tm_hour.print()", "9"),
        ("Date(2026, 12, 8).timetuple().is_instance(Time.struct_time).print()", "True"),
    ],
)
def test_timetuple_answers_a_struct_time(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(source, capsys) == f"{expected}\n"


def test_a_struct_time_field_is_read_only() -> None:
    assert "tm_year" in _refusal("Time.gmtime(0).tm_year = 1")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            'Time.sleep("1")',
            "TypeError: #sleep expects a number of seconds, got a str",
        ),
        ("Time.sleep(-1)", "ValueError: sleep length must be non-negative"),
        (
            "Time.asctime([1, 2])",
            "TypeError: #asctime expects a struct_time or a tuple of nine ints, "
            "got a list",
        ),
        (
            "Time.struct_time([1, 2])",
            "TypeError: struct_time expects nine to eleven fields, got 2",
        ),
        (
            'Time.get_clock_info("sundial")',
            "ValueError: unknown clock",
        ),
    ],
)
def test_time_refuses_in_poop_words(source: str, expected: str) -> None:
    assert expected in _refusal(source)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Time.monotonic_ns().is_instance(int).print()", "True"),
        ("Time.process_time_ns().is_instance(int).print()", "True"),
        ("Time.thread_time().is_instance(float).print()", "True"),
        ("Time.thread_time_ns().is_instance(int).print()", "True"),
        ("(Time.monotonic_ns() <= Time.monotonic_ns()).print()", "True"),
    ],
)
def test_the_ns_clocks_answer_ints(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(source, capsys) == f"{expected}\n"


def test_strftime_without_a_moment_formats_now(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `%%` is the one directive whose answer does not depend on the clock.
    assert _printed('Time.strftime("100%%").print()', capsys) == "100%\n"


def test_a_built_struct_time_has_no_zone(capsys: pytest.CaptureFixture[str]) -> None:
    # Nine fields leave the two named-only ones unset, as Python's does.
    source = (
        "t = Time.struct_time([2026, 12, 8, 9, 30, 0, 1, 342, 0])\n"
        "t.tm_zone.print()\n"
        "t.tm_gmtoff.print()\n"
    )
    assert _printed(source, capsys) == "None\nNone\n"


def test_a_struct_time_and_a_clock_info_answer_their_repr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Time.gmtime(0).repr().print()\n"
        'Time.get_clock_info("monotonic").repr().print()\n'
    )
    lines = _printed(source, capsys).splitlines()
    assert lines[0] == (
        "Time.struct_time(tm_year=1970, tm_mon=1, tm_mday=1, tm_hour=0, "
        "tm_min=0, tm_sec=0, tm_wday=3, tm_yday=1, tm_isdst=0)"
    )
    assert lines[1].startswith("ClockInfo(implementation=")
    assert "monotonic=True, adjustable=False" in lines[1]


def test_a_clock_info_has_no_constructor() -> None:
    assert (
        "TypeError: ClockInfo has no constructor — Time answers one, as in "
        'Time.get_clock_info("time")'
    ) in _refusal('Time.get_clock_info("time").class_()()')


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            "Time.gmtime(1e20)",
            "OverflowError: timestamp out of range for platform time_t",
            id="overflow",
        ),
        pytest.param(
            "Time.clock_gettime(-12345)",
            "OSError: [Errno 22] Invalid argument",
            id="unknown-clock-id",
        ),
    ],
)
def test_time_passes_its_overflow_and_os_errors_through(
    source: str, expected: str
) -> None:
    assert expected in _refusal(source)


def test_an_os_error_is_caught_as_os_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Try(lambda: Time.clock_getres(-12345))"
        ".except_(OSError, lambda e: e.print()).run()"
    )
    assert _printed(source, capsys) == "OSError: [Errno 22] Invalid argument\n"
