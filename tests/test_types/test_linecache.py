import linecache
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.linecache_ import Linecache

if TYPE_CHECKING:
    from pathlib import Path


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


@pytest.fixture
def notes(tmp_path: Path) -> Path:
    path = tmp_path / "notes.txt"
    path.write_text("one\ntwo\nthree\n")
    return path


def test_linecache_mirrors_linecache_s_all_but_lazycache() -> None:
    mirrored = {name for name in vars(Linecache) if is_message(name)}
    assert mirrored == set(linecache.__all__) - {"lazycache"}


def test_linecache_is_named_linecache(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Linecache.name().print()", capsys) == "Linecache\n"


def test_linecache_has_no_instances() -> None:
    assert (
        "TypeError: Linecache has no instances — send its functions to the "
        'class, as in Linecache.getline("notes.txt", 1)'
    ) in _refusal("Linecache()")


def test_linecache_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Linecache = 1")


def test_getline_answers_a_line_with_its_newline(
    notes: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
line = Linecache.getline({str(notes)!r}, 2)
line.class_name().print()
line.strip().print()
line.endswith("\\n").print()
Linecache.getline(Path({str(notes)!r}), 3).strip().print()
"""
    assert _printed(source, capsys) == "str\ntwo\nTrue\nthree\n"


@pytest.mark.parametrize("lineno", [0, 4, -1])
def test_a_line_that_is_not_there_is_an_empty_str(
    notes: Path, lineno: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"Linecache.getline({str(notes)!r}, {lineno}).len().print()"
    assert _printed(source, capsys) == "0\n"


def test_a_file_that_is_not_there_is_an_empty_str(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"Linecache.getline({str(tmp_path / 'none.txt')!r}, 1).len().print()"
    assert _printed(source, capsys) == "0\n"


def test_checkcache_reads_a_changed_file_again(
    notes: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
Linecache.getline({str(notes)!r}, 1).strip().print()
Path({str(notes)!r}).write_text("changed and longer\\n")
Linecache.getline({str(notes)!r}, 1).strip().print()
Linecache.checkcache({str(notes)!r})
Linecache.getline({str(notes)!r}, 1).strip().print()
"""
    assert _printed(source, capsys) == "one\none\nchanged and longer\n"


@pytest.mark.parametrize("call", ["Linecache.checkcache()", "Linecache.clearcache()"])
def test_the_whole_cache_is_checked_or_cleared(
    notes: Path, call: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
Linecache.getline({str(notes)!r}, 1).strip().print()
Path({str(notes)!r}).write_text("changed and longer\\n")
{call}.print()
Linecache.getline({str(notes)!r}, 1).strip().print()
"""
    assert _printed(source, capsys) == "one\nNone\nchanged and longer\n"


@pytest.mark.parametrize("selector", ["getline", "checkcache"])
def test_a_filename_that_is_not_a_path_is_refused(selector: str) -> None:
    arguments = "5, 1" if selector == "getline" else "5"
    assert f"TypeError: #{selector} expects a str or a path, got an int" in _refusal(
        f"Linecache.{selector}({arguments})"
    )


def test_a_lineno_that_is_not_an_int_is_refused() -> None:
    assert "TypeError: #getline's lineno must be an int, got a str" in _refusal(
        'Linecache.getline("notes.txt", "1")'
    )
