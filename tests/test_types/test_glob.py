import glob
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.glob_ import Glob

if TYPE_CHECKING:
    import pathlib


@pytest.fixture(autouse=True)
def _in_tmp(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # a.py, b.txt, .hidden.py, x[1].py, src/c.py and src/pkg/d.py.
    for name in ("a.py", "b.txt", ".hidden.py", "x[1].py"):
        (tmp_path / name).touch()
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    (tmp_path / "src" / "c.py").touch()
    (tmp_path / "src" / "pkg" / "d.py").touch()
    monkeypatch.chdir(tmp_path)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_(TypeError, lambda e: e.message().print()).run()",
        capsys,
    )


def test_glob_mirrors_every_name_of_the_glob_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Glob) if is_message(name)}
    assert mirrored == set(glob.__all__)


def test_glob_is_named_glob(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Glob.name().print()", capsys) == "Glob\n"


def test_glob_has_no_instances() -> None:
    assert (
        "TypeError: Glob has no instances — send its functions to the "
        'class, as in Glob.glob("*.txt")'
    ) in _refusal("Glob()")


def test_glob_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Glob = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Glob.glob("*.py").sorted().repr()', "['a.py', 'x[1].py']"),
        ('Glob.glob("*.py").class_name()', "list"),
        (
            'Glob.glob("*.py", include_hidden=True).sorted().repr()',
            "['.hidden.py', 'a.py', 'x[1].py']",
        ),
        (
            'Glob.glob("**/*.py", recursive=True).sorted().repr()',
            "['a.py', 'src/c.py', 'src/pkg/d.py', 'x[1].py']",
        ),
        ('Glob.glob("**/*.py").sorted().repr()', "['src/c.py']"),
        ('Glob.glob("*.py", root_dir="src").repr()', "['c.py']"),
        ('Glob.glob("*.py", root_dir=Path("src")).repr()', "['c.py']"),
        ('Glob.glob(b"*.py", root_dir=b"src").repr()', "[b'c.py']"),
        ('Glob.glob(b"src/*.py").repr()', "[b'src/c.py']"),
        ('Glob.glob("*", root_dir="missing").repr()', "[]"),
        (
            'Glob.glob("*.py", root_dir=None, recursive=None).sorted().repr()',
            "['a.py', 'x[1].py']",
        ),
        ('Glob.iglob("*.txt")', "<glob_iterator>"),
        ('Glob.iglob("*.txt").next()', "b.txt"),
        ('Glob.iglob("*.py", root_dir="src").sorted().repr()', "['c.py']"),
        ('Glob.escape("x[1].py")', "x[[]1].py"),
        ('Glob.escape(b"a*")', "b'a[*]'"),
        ('Glob.glob(Glob.escape("x[1].py")).repr()', "['x[1].py']"),
        ('Glob.translate("*.py")', "(?s:(?!\\.)[^/]*\\.py)\\z"),
        ('Glob.translate("*.py", include_hidden=True, seps="/")', "(?s:[^/]*\\.py)\\z"),
        ('Glob.translate("*.py", seps=["/", "\\\\"])', "(?s:(?!\\.)[^/\\\\]*\\.py)\\z"),
        (
            'Glob.translate("**/*.py", recursive=True, seps="/")',
            "(?s:(?:[^/.][^/]*/)*(?!\\.)[^/]*\\.py)\\z",
        ),
        ('Re.match(Glob.translate("src/*.py"), "src/c.py").is_none()', "False"),
    ],
)
def test_a_function_answers_what_glob_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Glob.glob(Path("*.py"))',
            "#glob's pattern must be a str or a bytes, got a Path",
        ),
        ("Glob.iglob(1)", "#iglob's pattern must be a str or a bytes, got an int"),
        (
            'Glob.glob("*", root_dir=1)',
            "#glob's root_dir must be a str, a bytes or a path, got an int",
        ),
        ('Glob.glob("*", dir_fd="src")', "#glob's dir_fd must be an int, got a str"),
        (
            'Glob.iglob("*", root_dir=1.5)',
            "#iglob's root_dir must be a str, a bytes or a path, got a float",
        ),
        (
            'Glob.glob("*.py", root_dir=b"src")',
            "cannot use a string pattern on a bytes-like object",
        ),
        ("Glob.escape(1)", "#escape's pattern must be a str or a bytes, got an int"),
        ('Glob.translate(b"*")', "#translate's pattern must be a str, got a bytes"),
        (
            'Glob.translate("*", seps=1)',
            "#translate's seps must be a str or a collection of str, got an int",
        ),
        (
            'Glob.translate("*", seps=[1])',
            "#translate's seps must be a str or a collection of str, got a list",
        ),
    ],
)
def test_a_wrong_kind_raises_type_error(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(send, capsys) == f"{sentence}\n"


def test_escape_takes_a_path(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Glob.escape(Path("/a*")).print()\nGlob.escape("b?").print()'
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "/a[*]\nb[?]\n"
