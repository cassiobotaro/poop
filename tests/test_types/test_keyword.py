import keyword

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.keyword_ import Keyword


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_keyword_mirrors_every_name_of_keyword_s_all() -> None:
    mirrored = {name for name in vars(Keyword) if is_message(name)}
    assert mirrored == set(keyword.__all__)


def test_keyword_is_named_keyword(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Keyword.name().print()", capsys) == "Keyword\n"


def test_keyword_has_no_instances() -> None:
    assert (
        "TypeError: Keyword has no instances — send its functions to the "
        'class, as in Keyword.iskeyword("class")'
    ) in _refusal("Keyword()")


def test_keyword_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Keyword = 1")


def test_a_word_is_told_apart(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Keyword.iskeyword("class").print()
Keyword.iskeyword("print").print()
Keyword.iskeyword("match").print()
Keyword.issoftkeyword("match").print()
Keyword.issoftkeyword("type").print()
Keyword.issoftkeyword("if").print()
"""
    assert _printed(source, capsys) == "True\nFalse\nFalse\nTrue\nTrue\nFalse\n"


def test_the_lists_are_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Keyword.kwlist.print()
Keyword.softkwlist.print()
Keyword.kwlist.class_name().print()
Keyword.kwlist.at(0).class_name().print()
"""
    assert _printed(source, capsys) == (
        f"{' '.join(keyword.kwlist)}\n{' '.join(keyword.softkwlist)}\nlist\nstr\n"
    )


def test_the_answer_is_a_poop_bool(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Keyword.iskeyword("for").if_true(lambda: "yes".print())'
    assert _printed(source, capsys) == "yes\n"


@pytest.mark.parametrize("selector", ["iskeyword", "issoftkeyword"])
@pytest.mark.parametrize(("argument", "kind"), [("5", "an int"), ('b"if"', "a bytes")])
def test_a_word_that_is_not_a_str_is_refused(
    selector: str, argument: str, kind: str
) -> None:
    assert f"TypeError: #{selector} expects a str, got {kind}" in _refusal(
        f"Keyword.{selector}({argument})"
    )
