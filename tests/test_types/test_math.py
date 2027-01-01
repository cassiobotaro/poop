import math

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.math_ import Math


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


def test_math_mirrors_every_name_of_the_math_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    # `integer` is left out: its six are `math`'s own names too.
    mirrored = {name for name in vars(Math) if is_message(name)}
    expected = {name for name in dir(math) if is_message(name)} - {"integer"}
    assert mirrored == expected


def test_math_is_named_math(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Math.name().print()", capsys) == "Math\n"


def test_math_has_no_instances() -> None:
    assert (
        "TypeError: Math has no instances — send its functions to the class, "
        "as in Math.sqrt(2)"
    ) in _refusal("Math()")


def test_math_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Math = 1")


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("pi", "3.141592653589793"),
        ("e", "2.718281828459045"),
        ("tau", "6.283185307179586"),
        ("inf", "inf"),
        ("nan", "nan"),
    ],
)
def test_a_constant_is_an_attribute(
    name: str, value: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Math.{name}.print()", capsys) == f"{value}\n"


def test_a_constant_is_a_float(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Math.inf.class_name().print()", capsys) == "float\n"


def test_a_constant_cannot_be_reassigned() -> None:
    assert (
        "AttributeError: Math is a POOP builtin — its messages cannot be "
        "changed; only a class you defined can be"
    ) in _refusal("Math.pi = 3")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Math.sqrt(2)", "1.4142135623730951"),
        ("Math.log(8, 2)", "3.0"),
        ("Math.log(Math.e)", "1.0"),
        ("Math.factorial(5).class_name()", "int"),
        ("Math.isnan(Math.nan)", "True"),
        ("Math.modf(2.5).repr()", "(0.5, 2.0)"),
        ("Math.frexp(8).repr()", "(0.5, 4)"),
        ("Math.fsum([0.1, 0.2, 0.3])", "0.6"),
        ("Math.isclose(1.0, 1.05, abs_tol=0.1)", "True"),
        ("Math.isclose(1.0, 1.05, rel_tol=0.01)", "False"),
        ("Math.floor(2.7)", "2"),
        ("Math.ceil(2.1)", "3"),
        ("Math.trunc(-2.7)", "-2"),
        ("Math.prod([1, 2, 3, 4])", "24"),
        ("Math.prod([2, 3], start=0.5)", "3.0"),
        ("Math.sumprod([1, 2], [3, 4])", "11"),
        ("Math.hypot(3, 4)", "5.0"),
        ("Math.dist((0, 0), [3, 4])", "5.0"),
        ("Math.gcd(4, 6, 8)", "2"),
        ("Math.gcd(True, 2)", "1"),
        ("Math.lcm(4, 6)", "12"),
        ("Math.isqrt(17)", "4"),
        ("Math.comb(5, 2)", "10"),
        ("Math.perm(5)", "120"),
        ("Math.perm(5, 2)", "20"),
        ("Math.sqrt(True)", "1.0"),
        ("Math.nextafter(1.0, 2.0, steps=0)", "1.0"),
        ("Math.nextafter(0.0, 1.0, steps=None)", "5e-324"),
        ("Math.ldexp(0.5, 4)", "8.0"),
        ("Math.atan2(1, 1).repr()", "0.7853981633974483"),
        ("Math.degrees(Math.pi)", "180.0"),
        ("Math.copysign(1, -0.0)", "-1.0"),
        ("Math.signbit(-0.0)", "True"),
        ("Math.isnormal(0.0)", "False"),
        ("Math.issubnormal(5e-324)", "True"),
        ("Math.isinf(Math.inf)", "True"),
        ("Math.isfinite(1)", "True"),
        ("Math.fma(2, 3, 4)", "10.0"),
        ("Math.fmax(1, Math.nan)", "1.0"),
        ("Math.fmin(1, 2)", "1.0"),
        ("Math.fmod(7, 3)", "1.0"),
        ("Math.remainder(7, 4)", "-1.0"),
        ("Math.pow(2, 10)", "1024.0"),
        ("Math.fabs(-3)", "3.0"),
        ("Math.cbrt(27) > 2.99", "True"),
        ("Math.exp(0)", "1.0"),
        ("Math.exp2(3)", "8.0"),
        ("Math.expm1(0)", "0.0"),
        ("Math.log1p(0)", "0.0"),
        ("Math.log2(8)", "3.0"),
        ("Math.log10(1000)", "3.0"),
        ("Math.ulp(1.0)", "2.220446049250313e-16"),
        ("Math.radians(180) == Math.pi", "True"),
        ("Math.sin(0)", "0.0"),
        ("Math.cos(0)", "1.0"),
        ("Math.tan(0)", "0.0"),
        ("Math.asin(0)", "0.0"),
        ("Math.acos(1)", "0.0"),
        ("Math.atan(0)", "0.0"),
        ("Math.sinh(0)", "0.0"),
        ("Math.cosh(0)", "1.0"),
        ("Math.tanh(0)", "0.0"),
        ("Math.asinh(0)", "0.0"),
        ("Math.acosh(1)", "0.0"),
        ("Math.atanh(0)", "0.0"),
        ("Math.erf(0)", "0.0"),
        ("Math.erfc(0)", "1.0"),
        ("Math.gamma(5)", "24.0"),
        ("Math.lgamma(1)", "0.0"),
    ],
)
def test_a_function_answers_what_math_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Math.sqrt("2")', "#sqrt expects a real number, got a str"),
        ("Math.sqrt(1j)", "#sqrt expects a real number, got a complex"),
        ("Math.factorial(5.0)", "#factorial's n must be an int, got a float"),
        ("Math.gcd(4, 1.5)", "#gcd's operand must be an int, got a float"),
        ("Math.ldexp(1, 0.5)", "#ldexp's i must be an int, got a float"),
        (
            "Math.nextafter(1, 2, steps=0.5)",
            "#nextafter's steps must be an int, got a float",
        ),
        ("Math.fsum(3)", "#fsum expects a collection, got an int"),
        ('Math.fsum([1, "2"])', "#fsum expects a real number, got a str"),
        ('Math.prod(["a"])', "#prod expects a number, got a str"),
        ('Math.prod([1], start="a")', "#prod expects a number, got a str"),
        (
            'Math.isclose(1, 1, rel_tol="a")',
            "#isclose expects a real number, got a str",
        ),
        ('Math.log(8, "2")', "#log expects a real number, got a str"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        ("ValueError", "Math.sqrt(-1)", "expected a nonnegative input, got -1.0"),
        ("ValueError", "Math.log(0)", "expected a positive input"),
        ("ValueError", "Math.fmod(1, 0)", "math domain error"),
        ("OverflowError", "Math.exp(1000)", "math range error"),
        ("ZeroDivisionError", "Math.log(8, 1)", "division by zero"),
        (
            "ValueError",
            "Math.isqrt(-1)",
            "#isqrt needs a non-negative argument, got -1",
        ),
        (
            "ValueError",
            "Math.factorial(-1)",
            "#factorial needs a non-negative argument, got -1",
        ),
        (
            "ValueError",
            "Math.comb(-1, 2)",
            "#comb needs a non-negative argument, got -1",
        ),
        ("ValueError", "Math.comb(5, -1)", "#comb's k must be non-negative, got -1"),
        ("ValueError", "Math.perm(5, -1)", "#perm's k must be non-negative, got -1"),
    ],
)
def test_a_wrong_value_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


def test_a_wrong_count_names_the_message() -> None:
    assert "Math.sqrt() missing 1 required positional argument: 'x'" in _refusal(
        "Math.sqrt()"
    )


# Decimal and Fraction (ADR 247)


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Math.sqrt(Decimal("2"))', str(math.sqrt(2))),
        ("Math.floor(Fraction(7, 2))", "3"),
        ('Math.ceil(Decimal("2.1"))', "3"),
        ('Math.trunc(Decimal("-2.7"))', "-2"),
        ("Math.isclose(Fraction(1, 3), 0.3333333333)", "True"),
        ('Math.fsum([Decimal("0.1"), Fraction(1, 10)])', "0.2"),
        ("Math.modf(Fraction(7, 2))", "0.5 3.0"),
        ('Math.frexp(Decimal("8"))', "0.5 4"),
        ('Math.isfinite(Decimal("Infinity"))', "False"),
    ],
)
def test_a_decimal_or_a_fraction_is_a_real_number(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == printed + "\n"


def test_prod_and_sumprod_keep_a_fraction_s_kind(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Math.prod([Fraction(1, 2), Fraction(2, 3)]).print()
Math.prod([Decimal("1.5"), 2]).print()
Math.sumprod([Fraction(1, 2)], [Fraction(1, 3)]).print()
Math.prod([Fraction(1, 2)]).class_().name().print()
"""
    assert _printed(source, capsys) == "1/3\n3.0\n1/6\nFraction\n"


def test_a_str_is_still_no_real_number() -> None:
    assert "#sqrt expects a real number, got a str" in _refusal('Math.sqrt("2")')


def test_sumprod_ends_with_the_shorter_of_its_collections() -> None:
    assert "ValueError: Inputs are not the same length" in _refusal(
        "Math.sumprod([1, 2], Itertools.count())"
    )
