lazy import pathlib

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter


@pytest.fixture(autouse=True)
def _in_tmp(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "t.txt").write_text("text", encoding="utf-8")


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def test_a_closed_file_cannot_be_entered_under_with() -> None:
    source = (
        'f = Path("t.txt").open()\n'
        "f.close()\n"
        'With(lambda: f).do(lambda g: "never".print())\n'
    )
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    assert exc_info.value.message == "ValueError: I/O operation on closed file"


def test_entering_a_closed_file_is_caught_as_a_value_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'f = Path("t.txt").open()\n'
        "f.close()\n"
        "Try(lambda: With(lambda: f).do(lambda g: g.read().print()))"
        ".except_(ValueError, lambda e: e.print()).run()\n"
        '"after".print()\n'
    )
    assert _printed(source, capsys) == (
        "ValueError: I/O operation on closed file\nafter\n"
    )


def test_tell_answers_once_the_lines_end_after_readlines_with_a_hint(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'f = Path("t.txt").open("w+")\n'
        'f.write("a\\nb\\n")\n'
        "f.seek(0)\n"
        "f.readlines(1).repr().print()\n"
        "list(f).repr().print()\n"
        "f.tell().print()\n"
        "f.close()\n"
    )
    assert _printed(source, capsys) == "['a\\n']\n['b\\n']\n4\n"


def test_a_file_let_go_of_is_closed_at_once(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Path("t.txt").open("w").write("kept")\nPath("t.txt").read_text().print()\n'
    )
    assert _printed(source, capsys) == "kept\n"
