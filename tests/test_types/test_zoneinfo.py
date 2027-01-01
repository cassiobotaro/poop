import datetime
import zoneinfo
from pathlib import Path as NativePath
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._bridge import to_poop, to_python
from poop.types._selectors import is_message
from poop.types.zoneinfo_ import ZoneInfo

if TYPE_CHECKING:
    from collections.abc import Iterator

_UTC_FILE = next(
    (p for p in (NativePath(d) / "UTC" for d in zoneinfo.TZPATH) if p.is_file()),
    None,
)
needs_tzdata = pytest.mark.skipif(
    _UTC_FILE is None, reason="no tz database on this machine"
)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


@pytest.fixture
def _tzpath_restored() -> Iterator[None]:
    saved = zoneinfo.TZPATH
    yield
    ZoneInfo.reset_tzpath(to_poop(list(saved)))
    assert saved == zoneinfo.TZPATH


def test_zoneinfo_answers_every_name_of_its_python_twin() -> None:
    answered = {
        name for cls in ZoneInfo.__mro__ for name in vars(cls) if is_message(name)
    }
    expected = {name for name in dir(zoneinfo.ZoneInfo) if is_message(name)}
    assert expected <= answered
    # And the module's own names, class-side.
    assert {"available_timezones", "reset_tzpath", "TZPATH"} <= answered
    assert {"ZoneInfoNotFoundError", "InvalidTZPathWarning"} <= answered


def test_invalid_tz_path_warning_is_a_runtime_warning(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "ZoneInfo.InvalidTZPathWarning.superclass().print()\n"
        "With(lambda: Warnings.catch_warnings(record=True)).do(lambda log: [\n"
        # Any other, such as a `ResourceWarning` of an earlier test's, is not recorded.
        '    Warnings.simplefilter("ignore"),\n'
        '    Warnings.simplefilter("always", ZoneInfo.InvalidTZPathWarning),\n'
        '    Warnings.warn("bad path", ZoneInfo.InvalidTZPathWarning),\n'
        "    log.at(0).category.print(),\n"
        "])\n"
    )
    assert _printed(source, capsys) == "RuntimeWarning\nInvalidTZPathWarning\n"


def test_zoneinfo_is_named_as_injected(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("ZoneInfo.name().print()", capsys) == "ZoneInfo\n"


def test_zoneinfo_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("ZoneInfo = 1")


@needs_tzdata
@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('ZoneInfo("America/Sao_Paulo")', "America/Sao_Paulo"),
        (
            'ZoneInfo("America/Sao_Paulo").repr()',
            "ZoneInfo(key='America/Sao_Paulo')",
        ),
        ('ZoneInfo("America/Sao_Paulo").key', "America/Sao_Paulo"),
        ('ZoneInfo("UTC") == ZoneInfo("UTC")', "True"),
        ('ZoneInfo.no_cache("UTC") == ZoneInfo("UTC")', "False"),
        ('ZoneInfo.no_cache("UTC").key', "UTC"),
        ('ZoneInfo("UTC").utcoffset(None)', "0:00:00"),
        ('ZoneInfo("America/Sao_Paulo").utcoffset(None)', "None"),
        ('ZoneInfo("America/Sao_Paulo").tzname(None)', "None"),
        ('ZoneInfo("America/Sao_Paulo").dst(None)', "None"),
        # Daylight saving time, which a fixed TimeZone cannot express.
        (
            'DateTime(2018, 1, 15, 12, tzinfo=ZoneInfo("America/Sao_Paulo"))'
            ".utcoffset()",
            "-1 day, 22:00:00",
        ),
        (
            'DateTime(2018, 7, 15, 12, tzinfo=ZoneInfo("America/Sao_Paulo"))'
            ".utcoffset()",
            "-1 day, 21:00:00",
        ),
        (
            'DateTime(2018, 1, 15, 12, tzinfo=ZoneInfo("America/Sao_Paulo")).tzname()',
            "-02",
        ),
        (
            'DateTime(2018, 1, 15, 12, tzinfo=ZoneInfo("America/Sao_Paulo")).dst()',
            "1:00:00",
        ),
        (
            'ZoneInfo("America/Sao_Paulo").utcoffset(DateTime(2018, 7, 15))',
            "-1 day, 21:00:00",
        ),
        ('ZoneInfo("Europe/Lisbon").tzname(DateTime(2026, 7, 1))', "WEST"),
        ('ZoneInfo("Europe/Lisbon").dst(DateTime(2026, 7, 1))', "1:00:00"),
        (
            'DateTime(2026, 1, 15, 12, tzinfo=ZoneInfo("America/Sao_Paulo")).repr()',
            "DateTime(2026, 1, 15, 12, 0, tzinfo=ZoneInfo(key='America/Sao_Paulo'))",
        ),
        (
            'DateTime(2026, 1, 15, tzinfo=ZoneInfo("America/Sao_Paulo")).tzinfo.key',
            "America/Sao_Paulo",
        ),
        (
            'DateTime(2026, 1, 15, 12, tzinfo=TimeZone.utc).astimezone(ZoneInfo("Asia/Tokyo"))',
            "2026-01-15 21:00:00+09:00",
        ),
        ('DateTime.now(ZoneInfo("Asia/Tokyo")).tzinfo', "Asia/Tokyo"),
        (
            'DateTime.fromtimestamp(0, ZoneInfo("Asia/Tokyo"))',
            "1970-01-01 09:00:00+09:00",
        ),
        ('Time(9, tzinfo=ZoneInfo("UTC")).tzinfo.key', "UTC"),
        (
            'DateTime(2026, 1, 1).replace(tzinfo=ZoneInfo("UTC")).tzname()',
            "UTC",
        ),
        (
            'DateTime.combine(Date(2026, 1, 1), Time(9), ZoneInfo("UTC")).tzname()',
            "UTC",
        ),
        (
            'ZoneInfo("Asia/Tokyo").fromutc(DateTime(2026, 1, 1, tzinfo=ZoneInfo("Asia/Tokyo")))',
            "2026-01-01 09:00:00+09:00",
        ),
        ('ZoneInfo.available_timezones().includes("Europe/Lisbon")', "True"),
        ("ZoneInfo.available_timezones().class_name()", "set"),
        ("ZoneInfo.TZPATH.class_name()", "tuple"),
        ("ZoneInfo.clear_cache()", "None"),
        ('ZoneInfo.clear_cache(only_keys=["UTC"])', "None"),
    ],
)
def test_each_message_answers_what_python_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_tzpath_is_python_s() -> None:
    assert to_python(ZoneInfo.TZPATH) == zoneinfo.TZPATH


@needs_tzdata
def test_from_file_reads_a_binary_file(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        f'ZoneInfo.from_file(Path("{_UTC_FILE}").open("rb"), key="U").print()\n'
        f'z = ZoneInfo.from_file(Path("{_UTC_FILE}").open("rb"))\n'
        "z.key.print()\n"
        "z.print()\n"
        "DateTime(2026, 1, 1, tzinfo=z).tzname().print()\n"
    )
    assert _printed(source, capsys) == (
        f"U\nNone\nZoneInfo.from_file(<File name='{_UTC_FILE}' mode='rb'>)\nUTC\n"
    )


@pytest.mark.usefixtures("_tzpath_restored")
def test_reset_tzpath_rebinds_tzpath(
    tmp_path: NativePath, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'ZoneInfo.reset_tzpath(["{tmp_path}"]).print()\n'
        "ZoneInfo.TZPATH.print()\n"
        f'ZoneInfo.reset_tzpath((Path("{tmp_path}"),))\n'
        "ZoneInfo.TZPATH.len().print()\n"
        "ZoneInfo.available_timezones().len().print()\n"
        'Try(lambda: ZoneInfo.no_cache("UTC")).except_('
        "ZoneInfo.ZoneInfoNotFoundError, lambda e: e.message().print()).run()\n"
        "ZoneInfo.reset_tzpath()\n"
    )
    assert _printed(source, capsys) == (
        f"None\n{tmp_path}\n1\n0\nNo time zone found with key UTC\n"
    )
    assert to_python(ZoneInfo.TZPATH) == zoneinfo.TZPATH


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        (
            'ZoneInfo("Nope/Zone")',
            "ZoneInfoNotFoundError: No time zone found with key Nope/Zone",
        ),
        ("ZoneInfo(5)", "TypeError: ZoneInfo's key must be a str, got an int"),
        (
            "ZoneInfo.no_cache(5)",
            "TypeError: #no_cache's key must be a str, got an int",
        ),
        (
            'ZoneInfo("../etc")',
            "ValueError: ZoneInfo keys must refer to subdirectories of TZPATH, got: ../etc",
        ),
        (
            'ZoneInfo.from_file("UTC")',
            "TypeError: #from_file's file_obj must be a file opened as bytes, "
            'as in Path("UTC").open("rb"), got a str',
        ),
        (
            f'ZoneInfo.from_file(Path("{__file__}").open())',
            "TypeError: #from_file's file_obj must be a file opened as bytes, "
            'as in Path("UTC").open("rb"), got a file opened as text',
        ),
        (
            f'ZoneInfo.from_file(Path("{__file__}").open("rb"))',
            "ValueError: Invalid TZif file: magic not found",
        ),
        (
            'ZoneInfo.reset_tzpath("/usr/share/zoneinfo")',
            "TypeError: #reset_tzpath's to must be a list or a tuple of directories, got a str",
        ),
        (
            'ZoneInfo.reset_tzpath(["relative"])',
            "ValueError: Paths should be absolute",
        ),
        (
            "ZoneInfo.reset_tzpath([1])",
            "TypeError: #reset_tzpath's to's entries must be a str, got an int",
        ),
        (
            'ZoneInfo.clear_cache(only_keys="UTC")',
            "TypeError: #clear_cache's only_keys must be a collection of keys, got a str",
        ),
        (
            "ZoneInfo.clear_cache(only_keys=1)",
            "TypeError: #clear_cache expects a collection, got an int",
        ),
        (
            'ZoneInfo("UTC") + 1',
            "TypeError: ZoneInfo does not understand #+ with an int",
        ),
        (
            'ZoneInfo("UTC") < ZoneInfo("UTC")',
            "TypeError: ZoneInfo does not understand #< with a ZoneInfo",
        ),
        (
            'ZoneInfo("UTC").fromutc(DateTime(2026, 1, 1))',
            "ValueError: #fromutc's dt must have this ZoneInfo as tzinfo",
        ),
        (
            'ZoneInfo("UTC").utcoffset(1)',
            "TypeError: #utcoffset's dt must be a DateTime or none, got an int",
        ),
        (
            'ZoneInfo("UTC").key = "x"',
            "ZoneInfo computes #key — it cannot be assigned",
        ),
    ],
)
def test_refusals(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)


@needs_tzdata
def test_a_missing_zone_is_caught_as_a_key_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Try(lambda: ZoneInfo("Nope/Zone")).except_('
        "KeyError, lambda e: e.kind().print()).run()"
    )
    assert _printed(source, capsys) == "ZoneInfoNotFoundError\n"


@needs_tzdata
def test_the_bridge_round_trips() -> None:
    native = zoneinfo.ZoneInfo("America/Sao_Paulo")
    wrapped = to_poop(native)
    assert type(wrapped) is ZoneInfo
    assert to_python(wrapped) is native
    moment = to_poop(datetime.datetime(2026, 1, 1, tzinfo=native))
    assert to_python(moment).tzinfo is native
