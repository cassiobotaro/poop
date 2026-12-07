import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _caught(send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_(TypeError, lambda e: e.message().print()).run()",
        capsys,
    )


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Statistics.NormalDist()", "NormalDist(mu=0.0, sigma=1.0)"),
        ("Statistics.NormalDist(100, 15)", "NormalDist(mu=100.0, sigma=15.0)"),
        ("Statistics.NormalDist(100, 15).repr()", "NormalDist(mu=100.0, sigma=15.0)"),
        ("Statistics.NormalDist(1, 2).class_name()", "NormalDist"),
        ("Statistics.NormalDist(1, 2).mean()", "1.0"),
        ("Statistics.NormalDist(1, 2).median()", "1.0"),
        ("Statistics.NormalDist(1, 2).mode()", "1.0"),
        ("Statistics.NormalDist(1, 2).stdev()", "2.0"),
        ("Statistics.NormalDist(1, 2).variance()", "4.0"),
        ("Statistics.NormalDist(100, 15).cdf(115)", "0.8413447460685429"),
        ("Statistics.NormalDist().pdf(0)", "0.3989422804014327"),
        ("Statistics.NormalDist().inv_cdf(0.5)", "0.0"),
        ("Statistics.NormalDist(10, 2).zscore(14)", "2.0"),
        (
            "Statistics.NormalDist().overlap(Statistics.NormalDist())",
            "1.0",
        ),
        ("Statistics.NormalDist().quantiles().len()", "3"),
        ("Statistics.NormalDist().quantiles(10).len()", "9"),
        ("Statistics.NormalDist().samples(3, seed=1).len()", "3"),
        ("Statistics.NormalDist().samples(1).at(0).class_name()", "float"),
        (
            "Statistics.NormalDist.from_samples([1, 2, 3])",
            "NormalDist(mu=2.0, sigma=1.0)",
        ),
        ("Statistics.NormalDist(1, 2) * 2 + 1", "NormalDist(mu=3.0, sigma=4.0)"),
        ("3 * Statistics.NormalDist(1, 2)", "NormalDist(mu=3.0, sigma=6.0)"),
        ("1 + Statistics.NormalDist(1, 2)", "NormalDist(mu=2.0, sigma=2.0)"),
        ("10 - Statistics.NormalDist(1, 2)", "NormalDist(mu=9.0, sigma=2.0)"),
        ("Statistics.NormalDist(4, 2) - 1", "NormalDist(mu=3.0, sigma=2.0)"),
        ("Statistics.NormalDist(4, 2) / 2", "NormalDist(mu=2.0, sigma=1.0)"),
        (
            "Statistics.NormalDist(1, 3) + Statistics.NormalDist(1, 4)",
            "NormalDist(mu=2.0, sigma=5.0)",
        ),
        (
            "Statistics.NormalDist(1, 3) - Statistics.NormalDist(1, 4)",
            "NormalDist(mu=0.0, sigma=5.0)",
        ),
        ("Statistics.NormalDist(1, 2).negated()", "NormalDist(mu=-1.0, sigma=2.0)"),
        ("Statistics.NormalDist(1, 2) == Statistics.NormalDist(1, 2)", "True"),
        ("Statistics.NormalDist(1, 2) == 1", "False"),
        ("{Statistics.NormalDist(1, 2), Statistics.NormalDist(1, 2)}.len()", "1"),
    ],
)
def test_normal_dist_answers_what_python_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_samples_with_a_seed_repeat(capsys: pytest.CaptureFixture[str]) -> None:
    send = (
        "Statistics.NormalDist().samples(2, seed=3) "
        "== Statistics.NormalDist().samples(2, seed=3)"
    )
    assert _printed(f"({send}).print()", capsys) == "True\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Statistics.NormalDist("a")', "#NormalDist expects a real number, got a str"),
        (
            "Statistics.NormalDist(0, 1j)",
            "#NormalDist expects a real number, got a complex",
        ),
        ('Statistics.NormalDist().cdf("a")', "#cdf expects a real number, got a str"),
        (
            "Statistics.NormalDist().overlap(1)",
            "#overlap expects a NormalDist, got an int",
        ),
        (
            "Statistics.NormalDist().samples(1.5)",
            "#samples's n must be an int, got a float",
        ),
        (
            'Statistics.NormalDist.from_samples([1, "a"])',
            "#from_samples expects a real number, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(send, capsys) == f"{sentence}\n"


def test_an_unknown_operand_is_refused() -> None:
    with pytest.raises(ExecutionError):
        Interpreter().run_source('Statistics.NormalDist() + "a"')
    with pytest.raises(ExecutionError):
        Interpreter().run_source("Statistics.NormalDist() * Statistics.NormalDist()")


def test_a_wrong_value_raises_statistics_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Try(lambda: Statistics.NormalDist().inv_cdf(2))"
        ".except_(Statistics.StatisticsError, lambda e: e.message().print()).run()"
    )
    assert _printed(source, capsys) == "p must be in the range 0.0 < p < 1.0\n"
