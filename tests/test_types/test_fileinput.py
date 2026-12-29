"""What `test_python_parity.py`'s program of `Fileinput` does not show."""

import fileinput
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.fileinput_ import FileInput, Fileinput

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def _files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a").write_text("one\ntwo\n")
    (tmp_path / "b").write_text("three\n")


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_fileinput_mirrors_every_name_of_python_s_module() -> None:
    assert {n for n in vars(Fileinput) if is_message(n)} == set(fileinput.__all__)
    theirs = {n for n in vars(fileinput.FileInput) if is_message(n)}
    assert theirs <= set(vars(FileInput))


def test_the_words_after_the_program_are_its_files(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.argv", ["poop", "b", "a"])
    source = "Fileinput.FileInput().map(lambda line: line.strip()).do(print)"
    source = source.replace("do(print)", "do(lambda word: word.print())")
    assert _printed(source, capsys) == "three\none\ntwo\n"


def test_nextfile_drops_the_line_has_next_read_ahead(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
f = Fileinput.FileInput(["a", "b"])
f.has_next().print()
f.nextfile()
f.next().print(end="")
"""
    assert _printed(source, capsys) == "True\nthree\n"


def test_readline_answers_the_line_has_next_read_ahead(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
f = Fileinput.FileInput(["a", "b"])
f.has_next()
(f.readline(), f.readline()).repr().print()
"""
    assert _printed(source, capsys) == "('one\\n', 'two\\n')\n"


def test_an_openhook_may_answer_a_file_of_the_program_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Counted:
    def __init__(self, name): self.left = [name, "last", ""]
    def readline(self): return self.left.pop(0)
    def close(self): "closed".print()
f = Fileinput.FileInput(["x"], openhook=lambda name, mode: Counted(name))
f.do(lambda line: line.print())
f.close()
"""
    assert _printed(source, capsys) == "x\nlast\nclosed\n"


def test_a_descriptor_names_a_file(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
f = Fileinput.FileInput([Os.open("b", Os.O_RDONLY)])
f.next().print(end="")
(f.filename() == f.fileno()).print()
"""
    assert _printed(source, capsys) == "three\nTrue\n"


@pytest.mark.parametrize(
    ("source", "said"),
    [
        ("Fileinput()", 'Fileinput has no instances — send its functions to the class, as in Fileinput.input("notes.txt")'),
        ("Fileinput.FileInput(5)", "#input's files must be a str, a path or a collection of them, got an int"),
        ("Fileinput.FileInput([[]]).next()", "#input expects a str or a path, got a list"),
        ('Fileinput.FileInput([b"a"], inplace=True).next()', "#input expects a str or a path, got a bytes"),
        ('Fileinput.FileInput("a", backup=1)', "#input's backup must be a str, got an int"),
        ('Fileinput.FileInput("a", openhook=lambda n, m: 3).next()', "#input's openhook must answer a file, got an int"),
        ('Fileinput.FileInput("no").next()', "No such file or directory: 'no'"),
        ("Fileinput.nextfile()", "no input is active — start one with Fileinput.input"),
    ],
)  # fmt: skip
def test_a_refusal_is_poop_s(source: str, said: str) -> None:
    Fileinput.close()
    assert said in _refusal(source)
