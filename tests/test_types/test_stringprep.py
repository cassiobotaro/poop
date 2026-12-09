import stringprep

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.stringprep_ import Stringprep

_LOOKUPS = {
    name for name in vars(stringprep) if name.startswith(("in_table_", "map_table_"))
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_stringprep_mirrors_every_table_lookup() -> None:
    mirrored = {name for name in vars(Stringprep) if is_message(name)}
    assert mirrored == _LOOKUPS


def test_stringprep_is_named_stringprep(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Stringprep.name().print()", capsys) == "Stringprep\n"


def test_stringprep_has_no_instances() -> None:
    assert (
        "TypeError: Stringprep has no instances — send its functions to the "
        'class, as in Stringprep.in_table_c11(" ")'
    ) in _refusal("Stringprep()")


def test_stringprep_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Stringprep = 1")


@pytest.mark.parametrize("name", sorted(_LOOKUPS))
@pytest.mark.parametrize("char", [" ", "a", "ß", "­", "א", "\U000e0001"])
def test_each_lookup_answers_what_python_s_does(
    name: str, char: str, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = _printed(f"Stringprep.{name}({char!r}).print()", capsys)
    assert printed == f"{getattr(stringprep, name)(char)}\n"


def test_a_lookup_answers_poop_values(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Stringprep.in_table_c11(" ").class_name().print()
Stringprep.map_table_b3("ß").class_name().print()
Stringprep.map_table_b3("ß").len().print()
Stringprep.in_table_b1("\\u00ad").if_true(lambda: "mapped to nothing".print())
"""
    assert _printed(source, capsys) == "bool\nstr\n2\nmapped to nothing\n"


@pytest.mark.parametrize("name", ["in_table_a1", "map_table_b2", "in_table_d1"])
def test_more_than_one_character_is_refused(name: str) -> None:
    assert (
        f"TypeError: #{name} expects a str of one character, got a str of length 2"
        in _refusal(f'Stringprep.{name}("ab")')
    )


@pytest.mark.parametrize(("argument", "kind"), [("5", "an int"), ('b"a"', "a bytes")])
def test_a_code_that_is_not_a_str_is_refused(argument: str, kind: str) -> None:
    assert (
        f"TypeError: #in_table_c11 expects a str of one character, got {kind}"
        in _refusal(f"Stringprep.in_table_c11({argument})")
    )
