"""The fields `poop/types/_field.py` builds, read and written by a program."""

from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

if TYPE_CHECKING:
    import pathlib


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def test_an_optional_int_field_answers_an_int_once_set(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
info = Zipfile.ZipInfo("a.txt")
info.compress_level.print()
info.compress_level = 9
info.compress_level.print()
info.compress_level.class_name().print()
z = Zipfile.ZipFile("out.zip", "w", Zipfile.ZIP_DEFLATED)
z.writestr(info, "hello hello hello")
z.close()
Zipfile.ZipFile("out.zip").read("a.txt").print()
info.compress_level = None
info.compress_level.print()
"""
    assert _printed(source, capsys) == "None\n9\nint\nb'hello hello hello'\nNone\n"


def test_an_optional_int_field_refuses_another_kind() -> None:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(
            'info = Zipfile.ZipInfo("a.txt")\ninfo.compress_level = "x"\n'
        )
    assert "TypeError: #ZipInfo's compress_level must be an int, got a str" in str(
        exc_info.value
    )
