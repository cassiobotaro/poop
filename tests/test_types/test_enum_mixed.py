"""An enum over a type of value, found by a tuple, and its hooks
(`doc/adr/0306-an-enum-mixes-in-a-type-of-value-and-is-found-by-a-tuple.md`)."""

import pytest

from poop.interpreter import Interpreter

_CLASSES = """
class S(str, Enum):
    R = "r"

class I(int, Enum):
    A = 1
    B = 2

class T(tuple, Enum):
    P = (1, 2)

class Bits(int, Flag):
    A = 1
    B = 2

class Planet(Enum):
    EARTH = (3, 4)
    MARS = (5, (6, 7))

    def __init__(self, mass, radius):
        self.mass = mass

class Labelled(Enum):
    X = auto(), "x"
    Y = auto(), "y"

class Numbered(Enum):
    def _generate_next_value_(name, start, count, last):
        return (name.lower(), start + count, last)

    X = auto()
    Y = auto()

class Static(Enum):
    @staticmethod
    def _generate_next_value_(name, start, count, last):
        return name.len()

    LONG = auto()

class Fallback(Enum):
    A = 1

    @classmethod
    def _missing_(cls, value):
        return (value.abs() == 1).if_true_if_false(lambda: cls.A, lambda: None)

class Angled(Enum):
    def __str__(self):
        return "<" + self.name + ">"

class AngledText(str, Angled):
    R = "r"

class Written(str, Enum):
    A = "a"

    def __str__(self):
        return "written"
"""


@pytest.mark.parametrize(
    ("expression", "answer"),
    [
        ('S.R == "r"', "True"),
        ('S.R + "x"', "rx"),
        ("S.R", "S.R"),
        ("S.R.repr()", "S.R"),
        ('S("r").name', "R"),
        ('{S.R: 1}.at("r")', "1"),
        ("I.A + 1", "2"),
        ("I.A < I.B", "True"),
        ("I.A", "I.A"),
        ("[10, 20].at(I.A)", "20"),
        ("T.P == (1, 2)", "True"),
        ("(Bits.A | Bits.B).value", "3"),
        ("AngledText.R", "<R>"),
        ("Written.A", "written"),
        ("Planet((3, 4)).name", "EARTH"),
        ("Planet(3, 4).name", "EARTH"),
        ("Planet((5, (6, 7))).mass", "5"),
        ("Planet.includes((3, 4))", "True"),
        ("Planet.includes((3, 5))", "False"),
        ("Labelled.Y.value", "(2, 'y')"),
        ('Labelled((1, "x")).name', "X"),
        ("Numbered.X.value", "('x', 1, [])"),
        ("Numbered.Y.value", "('y', 2, [('x', 1, [])])"),
        ("Static.LONG.value", "4"),
        ("Fallback(-1).name", "A"),
    ],
)
def test_an_enum_answers_as_pythons(
    expression: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:

    Interpreter().run_source(f"{_CLASSES}\nprint_ = {expression}\n[print_].print()")
    assert capsys.readouterr().out == f"{answer}\n"


def test_an_enum_below_inherits_the_hook(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source("""
class Named(Enum):
    def _generate_next_value_(name, start, count, last):
        return name.lower()

class Color(Named):
    RED = auto()

Color.RED.value.print()
""")
    assert capsys.readouterr().out == "red\n"


@pytest.mark.parametrize(
    ("expression", "sentence"),
    [
        ("Planet(1, 2)", r"\(1, 2\) is not a valid Planet"),
        ("Planet(1, 2, 3)", r"\(1, 2, 3\) is not a valid Planet"),
        ("Fallback(5)", "5 is not a valid Fallback"),
    ],
)
def test_a_value_no_member_holds(expression: str, sentence: str) -> None:
    with pytest.raises(Exception, match=f"ValueError: {sentence}"):
        Interpreter().run_source(f"{_CLASSES}\n{expression}")


def test_a_hook_that_is_no_function_is_kept_as_written(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "class A(Enum):\n    _missing_ = 5\n    x = 1\nA(1).value.print()"
    )
    assert capsys.readouterr().out == "1\n"
