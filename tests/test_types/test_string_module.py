import string

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.string_ import String


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_string_mirrors_every_name_of_the_string_module() -> None:
    # A later Python's new name fails here rather than going unmirrored.
    mirrored = {name for name in vars(String) if is_message(name)}
    assert mirrored == set(string.__all__)


def test_string_is_named_string(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("String.name().print()", capsys) == "String\n"


def test_string_is_not_the_type_of_a_string(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed('"a".class_name().print()', capsys) == "str\n"


def test_string_has_no_instances() -> None:
    assert (
        "TypeError: String has no instances — send its functions to the "
        'class, as in String.capwords("hello world")'
    ) in _refusal("String()")


def test_string_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("String = 1")


@pytest.mark.parametrize(
    "name",
    [
        "ascii_letters",
        "ascii_lowercase",
        "ascii_uppercase",
        "digits",
        "hexdigits",
        "octdigits",
        "punctuation",
        "printable",
        "whitespace",
    ],
)
def test_each_constant_is_an_attribute_holding_pythons_str(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = _printed(f"String.{name}.repr().print()", capsys)
    assert printed == f"{getattr(string, name)!r}\n"


def test_a_constant_is_a_str(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("String.digits.class_name().print()", capsys) == "str\n"


def test_a_constant_answers_str_messages(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed('String.digits.startswith("01").print()', capsys) == "True\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('String.capwords("hello   wORLD  ")', "Hello World"),
        ('String.capwords("a-b-c", "-")', "A-B-C"),
        ('String.capwords("a b", None)', "A B"),
        ('String.capwords("a b", sep="-")', "A b"),
    ],
)
def test_capwords(send: str, printed: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("String.capwords(1)", "TypeError: #capwords expects a str, got an int"),
        ('String.capwords("a", 1)', "TypeError: #capwords expects a str, got an int"),
        (
            'String.capwords("a", "")',
            "ValueError: #capwords expects a non-empty separator",
        ),
    ],
)
def test_capwords_refusals(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)


def test_the_two_classes_are_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _printed(
            "String.Template.name().print()\nString.Formatter.name().print()", capsys
        )
        == "Template\nFormatter\n"
    )
