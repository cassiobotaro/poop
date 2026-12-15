import statistics

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.statistics_ import Statistics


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


def test_statistics_mirrors_every_name_of_the_statistics_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Statistics) if is_message(name)}
    assert mirrored == set(statistics.__all__)


def test_statistics_is_named_statistics(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Statistics.name().print()", capsys) == "Statistics\n"


def test_statistics_has_no_instances() -> None:
    assert (
        "TypeError: Statistics has no instances — send its functions to the "
        "class, as in Statistics.mean([1, 2, 3])"
    ) in _refusal("Statistics()")


def test_statistics_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Statistics = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Statistics.mean([1, 2, 3])", "2"),
        ("Statistics.mean([1, 2, 3]).class_name()", "int"),
        ("Statistics.mean([1, 2])", "1.5"),
        ("Statistics.mean((0.5, 1.5))", "1.0"),
        ("Statistics.mean(range(1, 4))", "2"),
        ("Statistics.mean([True, False])", "0.5"),
        ("Statistics.fmean([1, 2, 3])", "2.0"),
        ("Statistics.fmean([1, 2], weights=[1, 3])", "1.75"),
        ("Statistics.geometric_mean([1, 4])", "2.0"),
        ("Statistics.harmonic_mean([1, 4, 4])", "2.0"),
        ("Statistics.harmonic_mean([1, 4], weights=[1, 1]).repr()", "1.6"),
        ("Statistics.median([1, 3, 2])", "2"),
        ("Statistics.median([1, 3])", "2.0"),
        ("Statistics.median_low([1, 3])", "1"),
        ("Statistics.median_high([1, 3])", "3"),
        ('Statistics.median_low(["b", "a", "c", "d"])', "b"),
        ("Statistics.median_grouped([1, 2, 2, 3])", "2.0"),
        ("Statistics.median_grouped([1, 2, 2, 3], 2)", "2.0"),
        ('Statistics.mode(["red", "blue", "red"])', "red"),
        ("Statistics.mode([1, 1, 2])", "1"),
        ('Statistics.multimode("aabbc").repr()', "['a', 'b']"),
        ("Statistics.quantiles([1, 2, 3, 4, 5, 6, 7, 8]).repr()", "[2.25, 4.5, 6.75]"),
        ("Statistics.quantiles([1, 2, 3, 4], n=2).repr()", "[2.5]"),
        (
            'Statistics.quantiles([1, 2, 3, 4], n=2, method="inclusive").repr()',
            "[2.5]",
        ),
        ("Statistics.pvariance([1, 2, 3, 4])", "1.25"),
        ("Statistics.pvariance([1, 2, 3, 4], 2.5)", "1.25"),
        ("Statistics.pstdev([2, 4, 4, 4, 5, 5, 7, 9])", "2.0"),
        ("Statistics.pstdev([2, 4, 4, 4, 5, 5, 7, 9], mu=5)", "2.0"),
        ("Statistics.variance([1, 2, 3, 4]).repr()", "1.6666666666666667"),
        ("Statistics.variance([1, 2, 3, 4], xbar=2.5).repr()", "1.6666666666666667"),
        ("Statistics.stdev([1, 3])", "1.4142135623730951"),
        ("Statistics.stdev([1, 3], 2)", "1.4142135623730951"),
        ("Statistics.covariance([1, 2, 3], [1, 2, 3])", "1.0"),
        ("Statistics.correlation([1, 2, 3], [1, 2, 4])", "0.9819805060619656"),
        ('Statistics.correlation([1, 2, 3], [1, 2, 4], method="ranked")', "1.0"),
    ],
)
def test_a_function_answers_what_statistics_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_linear_regression_answers_a_named_pair(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
fit = Statistics.linear_regression([1, 2, 3], [3, 5, 7])
fit.repr().print()
fit.slope.print()
fit.intercept.print()
fit.class_name().print()
slope, intercept = fit
(slope * 4 + intercept).print()
Statistics.linear_regression([1, 2], [2, 4], proportional=True).repr().print()
"""
    assert _printed(source, capsys) == (
        "LinearRegression(slope=2.0, intercept=1.0)\n"
        "2.0\n1.0\nLinearRegression\n9.0\n"
        "LinearRegression(slope=2.0, intercept=0.0)\n"
    )


def test_kde_answers_a_block(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
density = Statistics.kde([1, 2, 3], h=1)
density.class_name().print()
density(2).print()
Statistics.kde([1, 2, 3], 1, cumulative=True)(2).print()
Statistics.kde([1, 2, 3], 1, "uniform")(2).print()
"""
    assert _printed(source, capsys) == ("block\n0.2942945764799065\n0.5\n0.5\n")


def test_kde_random_answers_a_block_of_samples(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
draw = Statistics.kde_random([1, 2, 3], h=1, seed=7)
draw().class_name().print()
again = Statistics.kde_random([1, 2, 3], h=1, seed=7)
(Statistics.kde_random([1, 2, 3], h=1, seed=7)() == again()).print()
Statistics.kde_random([1, 2, 3], 1, "uniform")().class_name().print()
"""
    assert _printed(source, capsys) == "float\nTrue\nfloat\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Statistics.mean(3)", "#mean expects a collection, got an int"),
        ('Statistics.mean([1, "2"])', "#mean expects a real number, got a str"),
        ("Statistics.mean([1j])", "#mean expects a real number, got a complex"),
        (
            'Statistics.fmean([1], weights=["a"])',
            "#fmean expects a real number, got a str",
        ),
        ('Statistics.stdev([1, 2], "a")', "#stdev expects a real number, got a str"),
        (
            'Statistics.median_low([1, "a"])',
            "#median_low expects elements that can be ordered among themselves",
        ),
        (
            'Statistics.median_high([1, "a"])',
            "#median_high expects elements that can be ordered among themselves",
        ),
        (
            "Statistics.quantiles([1, 2], n=1.5)",
            "#quantiles's n must be an int, got a float",
        ),
        (
            "Statistics.quantiles([1, 2], method=1)",
            "#quantiles expects a str, got an int",
        ),
        ("Statistics.kde([1], 1, 2)", "#kde expects a str, got an int"),
        ('Statistics.kde([1], 1)("a")', "#kde expects a real number, got a str"),
        (
            "Statistics.correlation([1], 2)",
            "#correlation expects a collection, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Statistics.mean([])", "mean requires at least one data point"),
        ("Statistics.stdev([1])", "stdev requires at least two data points"),
        ("Statistics.mode([])", "no mode for empty data"),
        ("Statistics.quantiles([1, 2], n=0)", "n must be at least 1"),
        (
            "Statistics.harmonic_mean([-1, 1])",
            "harmonic mean does not support negative values",
        ),
        (
            "Statistics.correlation([1, 1], [1, 2])",
            "at least one of the inputs is constant",
        ),
        ('Statistics.kde([1], 1, "x")', "Unknown kernel name: 'x'"),
        ("Statistics.kde([1], h=0)", "Bandwidth h must be positive, not h=0"),
        ("Statistics.NormalDist(0, -1)", "sigma must be non-negative"),
    ],
)
def test_a_wrong_value_raises_statistics_error(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("Statistics.StatisticsError", send, capsys) == f"{sentence}\n"


def test_statistics_error_is_a_value_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Try(lambda: Statistics.mean([])).except_(
    ValueError, lambda e: e.kind().name().print()
).run()
Try(lambda: Statistics.mean([])).except_(ValueError, lambda e: e.print()).run()
Statistics.StatisticsError.raise_("mine")
"""
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    assert capsys.readouterr().out == (
        "StatisticsError\nStatisticsError: mean requires at least one data point\n"
    )
    assert "StatisticsError: mine" in str(exc_info.value)


def test_a_value_error_keeps_its_class(capsys: pytest.CaptureFixture[str]) -> None:
    send = 'Statistics.correlation([1, 2], [1, 2], method="x")'
    assert _caught("ValueError", send, capsys) == "Unknown method: 'x'\n"


def test_a_wrong_count_names_the_message() -> None:
    assert "missing 1 required positional argument" in _refusal("Statistics.mean()")


# Decimal and Fraction (ADR 247)


def test_the_averages_keep_a_decimal_s_or_a_fraction_s_kind(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Statistics.mean([Decimal("1.5"), Decimal("2.5")]).print()
Statistics.mean([Decimal("1.5"), Decimal("2.5")]).class_().name().print()
Statistics.median([Fraction(1, 2), Fraction(3, 2), Fraction(1, 3)]).print()
Statistics.variance([Decimal("1"), Decimal("2"), Decimal("4")]).print()
Statistics.harmonic_mean([Fraction(1, 2), Fraction(1, 3)]).print()
Statistics.mean([Fraction(1, 2), 1]).print()
"""
    assert _printed(source, capsys) == (
        "2\nDecimal\n1/2\n2.333333333333333333333333333\n2/5\n3/4\n"
    )


def test_the_float_answers_take_a_decimal_or_a_fraction(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Statistics.fmean([Decimal("1"), 2]).print()
Statistics.stdev([Fraction(1, 2), Fraction(3, 2)]).print()
Statistics.geometric_mean([Decimal("2"), Decimal("8")]).print()
"""
    assert _printed(source, capsys) == "1.5\n0.7071067811865476\n4.0\n"


def test_a_decimal_and_a_fraction_do_not_mix_as_in_python() -> None:
    refusal = _refusal('Statistics.mean([Decimal("1"), Fraction(1, 2)])')
    assert "TypeError: don't know how to coerce" in refusal
