import cmath

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.cmath_ import Cmath


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(kind: str, send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_cmath_mirrors_every_name_of_the_cmath_module() -> None:
    mirrored = {name for name in vars(Cmath) if is_message(name)}
    assert mirrored == {name for name in dir(cmath) if is_message(name)}


def test_cmath_is_named_cmath(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Cmath.name().print()", capsys) == "Cmath\n"


def test_cmath_has_no_instances() -> None:
    assert (
        "TypeError: Cmath has no instances — send its functions to the class, "
        "as in Cmath.sqrt(-1)"
    ) in _refusal("Cmath()")


def test_cmath_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Cmath = 1")


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("pi", "float"),
        ("e", "float"),
        ("tau", "float"),
        ("inf", "float"),
        ("nan", "float"),
        ("infj", "complex"),
        ("nanj", "complex"),
    ],
)
def test_a_constant_is_what_cmath_holds(
    name: str, kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = _printed(
        f"Cmath.{name}.print()\nCmath.{name}.class_name().print()", capsys
    )
    assert printed == f"{getattr(cmath, name)}\n{kind}\n"


@pytest.mark.parametrize(
    "name",
    [
        "exp",
        "log",
        "log10",
        "sqrt",
        "acos",
        "asin",
        "atan",
        "cos",
        "sin",
        "tan",
        "acosh",
        "asinh",
        "atanh",
        "cosh",
        "sinh",
        "tanh",
    ],
)
@pytest.mark.parametrize("z", ["0.5", "2", "1+1j", "-0.25j"])
def test_a_complex_function_answers_what_cmath_answers(
    name: str, z: str, capsys: pytest.CaptureFixture[str]
) -> None:
    expected = getattr(cmath, name)(eval(z))  # noqa: S307 — a literal of the test's own
    printed = _printed(
        f"Cmath.{name}({z}).print()\nCmath.{name}({z}).class_name().print()", capsys
    )
    assert printed == f"{expected}\ncomplex\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Cmath.phase(1j)", "1.5707963267948966"),
        ("Cmath.phase(-1)", "3.141592653589793"),
        ("Cmath.polar(1j).repr()", "(1.0, 1.5707963267948966)"),
        ("Cmath.rect(2, 0)", "(2+0j)"),
        ("Cmath.log(8, 2)", "(3+0j)"),
        ("Cmath.log(-1)", "3.141592653589793j"),
        ("Cmath.sqrt(-4)", "2j"),
        ("Cmath.isfinite(1+1j)", "True"),
        ("Cmath.isinf(Cmath.infj)", "True"),
        ("Cmath.isnan(Cmath.nanj)", "True"),
        ("Cmath.isnan(1)", "False"),
        ("Cmath.isclose(1+1j, 1+1.0000000001j)", "True"),
        ("Cmath.isclose(1j, 1.1j)", "False"),
        ("Cmath.isclose(1j, 1.1j, rel_tol=0.2)", "True"),
        ("Cmath.isclose(0j, 0.01, abs_tol=0.1)", "True"),
    ],
)
def test_a_function_answers_what_cmath_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_domain_error_is_a_value_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert _caught("ValueError", "Cmath.log(0)", capsys) == "math domain error\n"


def test_a_range_error_is_an_overflow_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught("OverflowError", "Cmath.exp(1000)", capsys) == "math range error\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ('Cmath.sqrt("x")', "#sqrt expects a number, got a str"),
        ("Cmath.phase(None)", "#phase expects a number, got a NoneType"),
        ("Cmath.polar([1])", "#polar expects a number, got a list"),
        ("Cmath.rect(1j, 0)", "#rect expects a real number, got a complex"),
        ('Cmath.log(2, "e")', "#log expects a number, got a str"),
        ('Cmath.isfinite("x")', "#isfinite expects a number, got a str"),
        ('Cmath.isinf("x")', "#isinf expects a number, got a str"),
        ('Cmath.isnan("x")', "#isnan expects a number, got a str"),
        (
            "Cmath.isclose(1, 1, rel_tol=1j)",
            "#isclose expects a real number, got a complex",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)


def test_importing_cmath_names_cmath() -> None:
    with pytest.raises(ValidationError, match="cmath is already in scope as Cmath"):
        Interpreter().run_source("import cmath")


@pytest.mark.parametrize(
    ("send", "answer"),
    [
        ("Cmath.sqrt(Fraction(1, 4))", "(0.5+0j)"),
        ('Cmath.sqrt(Decimal("0.25"))', "(0.5+0j)"),
        ("Cmath.rect(Fraction(1, 2), Decimal(0))", "(0.5+0j)"),
        ("Cmath.isclose(Fraction(1, 2), 0.5, abs_tol=Fraction(1, 2))", "True"),
    ],
)
def test_a_decimal_and_a_fraction_are_numbers(
    send: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"{send}.print()")
    assert capsys.readouterr().out == f"{answer}\n"
