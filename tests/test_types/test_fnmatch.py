import fnmatch

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.fnmatch_ import Fnmatch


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


def test_fnmatch_mirrors_every_name_of_the_fnmatch_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Fnmatch) if is_message(name)}
    assert mirrored == set(fnmatch.__all__)


def test_fnmatch_is_named_fnmatch(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Fnmatch.name().print()", capsys) == "Fnmatch\n"


def test_fnmatch_has_no_instances() -> None:
    assert (
        "TypeError: Fnmatch has no instances — send its functions to the "
        'class, as in Fnmatch.fnmatch("poop.py", "*.py")'
    ) in _refusal("Fnmatch()")


def test_fnmatch_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Fnmatch = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Fnmatch.fnmatch("poop.py", "*.py")', "True"),
        ('Fnmatch.fnmatch("poop.py", "*.txt")', "False"),
        ('Fnmatch.fnmatch("poop.py", "p??p.[pq]y")', "True"),
        ('Fnmatch.fnmatch("a1", "a[!0-9]")', "False"),
        ('Fnmatch.fnmatch(b"poop.py", b"*.py")', "True"),
        ('Fnmatch.fnmatch("x", "*").class_name()', "bool"),
        ('Fnmatch.fnmatchcase("POOP.PY", "*.py")', "False"),
        ('Fnmatch.fnmatchcase("poop.py", "*.py")', "True"),
        (
            'Fnmatch.filter(["a.py", "b.txt", "c.py"], "*.py").repr()',
            "['a.py', 'c.py']",
        ),
        ('Fnmatch.filter(("a.py", "b.txt"), "*.py").class_name()', "list"),
        ('Fnmatch.filter({"a.py"}, "*.txt").repr()', "[]"),
        ('Fnmatch.filter([b"a.py", b"b"], b"*.py").repr()', "[b'a.py']"),
        ('Fnmatch.filterfalse(["a.py", "b.txt"], "*.py").repr()', "['b.txt']"),
        ('Fnmatch.translate("*.py")', "(?s:.*\\.py)\\z"),
        ('Re.match(Fnmatch.translate("*.py"), "x.py").is_none()', "False"),
    ],
)
def test_a_function_answers_what_fnmatch_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Fnmatch.fnmatch(1, "*")',
            "#fnmatch's name must be a str or a bytes, got an int",
        ),
        (
            'Fnmatch.fnmatch("a", None)',
            "#fnmatch's pattern must be a str or a bytes, got a NoneType",
        ),
        (
            'Fnmatch.fnmatchcase(1.5, "*")',
            "#fnmatchcase's name must be a str or a bytes, got a float",
        ),
        (
            'Fnmatch.fnmatchcase("a", 1)',
            "#fnmatchcase's pattern must be a str or a bytes, got an int",
        ),
        ('Fnmatch.filter(1, "*")', "#filter expects a collection, got an int"),
        (
            'Fnmatch.filter(["a", 1], "*")',
            "#filter's names must be a str or a bytes, got an int",
        ),
        (
            'Fnmatch.filter(["a"], 1)',
            "#filter's pattern must be a str or a bytes, got an int",
        ),
        (
            'Fnmatch.filterfalse(1, "*")',
            "#filterfalse expects a collection, got an int",
        ),
        (
            'Fnmatch.filterfalse(["a"], 1)',
            "#filterfalse's pattern must be a str or a bytes, got an int",
        ),
        ('Fnmatch.translate(b"*")', "#translate's pattern must be a str, got a bytes"),
        (
            'Fnmatch.fnmatch("a", b"*")',
            "cannot use a bytes pattern on a string-like object",
        ),
        (
            'Fnmatch.filter(["a"], b"*")',
            "cannot use a bytes pattern on a string-like object",
        ),
    ],
)
def test_a_wrong_kind_raises_type_error(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(send, capsys) == f"{sentence}\n"
