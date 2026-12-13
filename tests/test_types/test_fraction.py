import fractions

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.fraction import Fraction
from poop.types.int import Int
from poop.types.string import Str
from poop.types.tuple import Tuple


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_fraction_answers_every_method_of_python_s_fraction() -> None:
    mirrored = {name for name in vars(Fraction) if is_message(name)}
    expected = {name for name in dir(fractions.Fraction) if is_message(name)}
    assert expected <= mirrored


def test_fraction_is_the_whole_module() -> None:
    assert fractions.__all__ == ["Fraction"]


def test_fraction_is_named_fraction(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "Fraction.name().print()\nFraction(1, 2).class_name().print()", capsys
    )
    assert out == "Fraction\nFraction\n"


def test_fraction_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Fraction = 1")


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ("Fraction(3, 4)", "3/4"),
        ("Fraction(6, 8)", "3/4"),
        ("Fraction(-3, 4)", "-3/4"),
        ("Fraction()", "0"),
        ("Fraction(5)", "5"),
        ("Fraction(True)", "1"),
        ('Fraction("0.75")', "3/4"),
        ('Fraction("3/4")', "3/4"),
        ("Fraction(0.5)", "1/2"),
        ('Fraction(Decimal("1.25"))', "5/4"),
        ("Fraction(Fraction(1, 2), Fraction(1, 3))", "3/2"),
        ("Fraction.from_float(0.25)", "1/4"),
        ("Fraction.from_float(2)", "2"),
        ('Fraction.from_decimal(Decimal("0.5"))', "1/2"),
        ("Fraction.from_decimal(3)", "3"),
        ("Fraction.from_number(0.5)", "1/2"),
        ("Fraction.from_number(Fraction(1, 3))", "1/3"),
    ],
)
def test_a_fraction_is_built_as_python_builds_one(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ('Fraction("abc")', "ValueError: 'abc' is not a valid Fraction"),
        (
            'Fraction("1/0")',
            "ZeroDivisionError: a Fraction's denominator cannot be zero",
        ),
        (
            "Fraction(1, 0)",
            "ZeroDivisionError: a Fraction's denominator cannot be zero",
        ),
        (
            "Fraction(1.5, 2)",
            "TypeError: a Fraction's numerator and denominator must be ints or "
            "Fractions, got a float",
        ),
        ("Fraction([1])", "TypeError: cannot convert list to Fraction"),
        (
            'Fraction.from_float("x")',
            "#from_float expects a float or an int, got a str",
        ),
        (
            "Fraction.from_decimal(0.5)",
            "#from_decimal expects a Decimal or an int, got a float",
        ),
        ('Fraction.from_number("x")', "#from_number expects a number, got a str"),
        ('Fraction(float("nan"))', "ValueError: cannot convert NaN to integer ratio"),
        ("Fraction(1, 3).limit_denominator(0)", "max_denominator should be at least 1"),
        ("Fraction(1, 3) + Decimal(1)", "TypeError"),
        ("Decimal(1) + Fraction(1, 3)", "TypeError"),
        ("Fraction(1, 3) / 0", "ZeroDivisionError: division by zero"),
        ('Fraction(1, 3).divmod("x")', "TypeError"),
    ],
)
def test_wrong_arguments_are_refused(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ("Fraction(3, 4) + 1", "7/4"),
        ("1 + Fraction(3, 4)", "7/4"),
        ("Fraction(3, 4) + True", "7/4"),
        ("Fraction(3, 4) + 0.5", "1.25"),
        ("0.5 + Fraction(3, 4)", "1.25"),
        ("Fraction(1, 2) + complex(0, 1)", "(0.5+1j)"),
        ("complex(0, 1) + Fraction(1, 2)", "(0.5+1j)"),
        ('Fraction(3, 4) * Fraction("2/3")', "1/2"),
        ("2 * Fraction(3, 4)", "3/2"),
        ("True * Fraction(3, 4)", "3/4"),
        ("Fraction(3, 4) - 1", "-1/4"),
        ("1 - Fraction(3, 4)", "1/4"),
        ("Fraction(3, 4) / 3", "1/4"),
        ("3 / Fraction(3, 4)", "4"),
        ("Fraction(7, 2) // 1", "3"),
        ("7 // Fraction(2)", "3"),
        ("Fraction(7, 2) % 1", "1/2"),
        ("7 % Fraction(2)", "1"),
        ("Fraction(3, 4) ** 2", "9/16"),
        ("2 ** Fraction(2)", "4"),
        ("Fraction(3, 4).pow(2)", "9/16"),
        ("Fraction(7, 2).divmod(1)", "3 1/2"),
        ("(7).divmod(Fraction(2))", "3 1"),
        ("Fraction(3, 4).negated()", "-3/4"),
        ("Fraction(-3, 4).abs()", "3/4"),
    ],
)
def test_operators_follow_cpython(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ("Fraction(3, 4) == 0.75", "True"),
        ("0.75 == Fraction(3, 4)", "True"),
        ('Fraction(3, 4) == Decimal("0.75")', "True"),
        ("Fraction(2, 1) == 2", "True"),
        ("Fraction(1, 3) < 0.34", "True"),
        ("1 > Fraction(3, 4)", "True"),
        ('Fraction(1) == "1"', "False"),
        ("bool(Fraction(0))", "False"),
    ],
)
def test_comparison_spans_the_real_numbers(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        ("Fraction(3, 4).numerator", "3"),
        ("Fraction(3, 4).denominator", "4"),
        ("Fraction(3, 4).as_integer_ratio()", "3 4"),
        ("Fraction(3, 4).conjugate()", "3/4"),
        ("Fraction(3, 4).real", "3/4"),
        ("Fraction(3, 4).imag", "0"),
        ("Fraction(4, 2).is_integer()", "True"),
        ("Fraction.from_float(0.1).limit_denominator(100)", "1/10"),
        ("Fraction(355, 113).limit_denominator()", "355/113"),
        ("Fraction(7, 2).round()", "4"),
        ("Fraction(7, 3).round(2)", "233/100"),
        ("Fraction(7, 2).floor()", "3"),
        ("Fraction(7, 2).ceil()", "4"),
        ("Fraction(-7, 2).trunc()", "-3"),
        ("Fraction(3, 4).repr()", "Fraction(3, 4)"),
        ('"{:.3f}".format(Fraction(1, 3))', "0.333"),
        ("int(Fraction(7, 2))", "3"),
        ("float(Fraction(3, 4))", "0.75"),
        ("{Fraction(2, 1): 'two'}.at(2)", "two"),
    ],
)
def test_messages_answer_what_python_answers(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{printed}\n"


def test_rdivmod_answers_an_int_and_a_fraction() -> None:
    # No program reaches `__rdivmod__`: `Int.divmod` divides a Fraction itself
    # (and answers ints), so the reflected slot is driven directly here.
    answer = Fraction(Int(2), Int(3)).__rdivmod__(Int(1))
    assert isinstance(answer, Tuple)
    q, r = answer
    assert (type(q), str(q), type(r), str(r)) == (Int, "1", Fraction, "1/3")
    assert Fraction(Int(2), Int(3)).__rdivmod__(Str("1")) is NotImplemented
