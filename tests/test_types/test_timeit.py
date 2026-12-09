import timeit

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types import timeit_
from poop.types._selectors import is_message
from poop.types.timeit_ import Timeit, Timer

# A clock that moves one second each time it is read, so a test knows what a
# timing answers without waiting on the real one.
_TICKING = "clock = [0]\ntick = lambda: clock.append(1).if_none(lambda: clock.len())\n"


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_timeit_mirrors_every_name_of_the_timeit_module() -> None:
    # A later Python's new name fails here rather than going unmirrored.
    assert {name for name in vars(Timeit) if is_message(name)} == set(timeit.__all__)


def test_a_timer_answers_every_method_of_python_s_but_print_exc() -> None:
    # `print_exc` prints a Python traceback of the timing loop; an error in
    # the block reaches the program as itself instead (ADR 275).
    native = {n for n in vars(timeit.Timer) if not n.startswith("_")}
    assert {n for n in vars(Timer) if is_message(n)} == native - {"print_exc"}


def test_the_defaults_are_python_s() -> None:
    assert (
        vars(timeit)["default_number"],
        vars(timeit)["default_repeat"],
    ) == (timeit_._NUMBER, timeit_._REPEAT)


def test_timeit_is_named_timeit(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Timeit.name().print()", capsys) == "Timeit\n"


def test_timeit_has_no_instances() -> None:
    assert (
        "TypeError: Timeit has no instances — send its names to the class, "
        "as in Timeit.timeit(lambda: 2 ** 10, number=1000)"
    ) in _refusal("Timeit()")


def test_timeit_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Timeit = 1")


def test_timeit_runs_the_block_number_times(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "runs = []\n"
        "t = Timeit.timeit(lambda: runs.append(1), number=7)\n"
        "runs.len().print()\n"
        "(t >= 0).print()\n"
        "t.class_().name().print()"
    )
    assert _printed(source, capsys) == "7\nTrue\nfloat\n"


def test_timeit_answers_what_the_clock_measured(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The clock is read once before the loop and once after it.
    source = _TICKING + "Timeit.timeit(lambda: 0, timer=tick, number=3).print()"
    assert _printed(source, capsys) == "1.0\n"


def test_setup_runs_once_before_the_loop(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "log = []\n"
        'Timeit.timeit(lambda: log.append("stmt"), '
        'setup=lambda: log.append("setup"), number=2)\n'
        "log.repr().print()"
    )
    assert _printed(source, capsys) == "['setup', 'stmt', 'stmt']\n"


def test_with_nothing_to_time_it_times_nothing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _TICKING + "Timeit.timeit(timer=tick, number=5).print()"
    assert _printed(source, capsys) == "1.0\n"


def test_repeat_answers_a_list_of_timings(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "runs = []\n"
        "times = Timeit.repeat(lambda: runs.append(1), repeat=3, number=4)\n"
        "times.len().print()\n"
        "runs.len().print()\n"
        "times.class_().name().print()"
    )
    assert _printed(source, capsys) == "3\n12\nlist\n"


def test_a_timer_times_and_repeats(capsys: pytest.CaptureFixture[str]) -> None:
    source = _TICKING + (
        "t = Timeit.Timer(lambda: 0, timer=tick)\n"
        "t.timeit(10).print()\n"
        "t.repeat(2, 10).repr().print()"
    )
    assert _printed(source, capsys) == "1.0\n[1.0, 1.0]\n"


def test_autorange_grows_number_until_the_target(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Each try reads the ticking clock twice, so every try takes one second
    # and the first one already reaches a target of half a second.
    source = _TICKING + (
        "seen = []\n"
        "t = Timeit.Timer(lambda: 0, timer=tick)\n"
        "t.autorange(lambda number, taken: seen.append([number, taken]), 0.5)"
        ".repr().print()\n"
        "seen.repr().print()"
    )
    assert _printed(source, capsys) == "(1, 1.0)\n[[1, 1.0]]\n"


def test_autorange_needs_no_callback(capsys: pytest.CaptureFixture[str]) -> None:
    source = _TICKING + "Timeit.Timer(timer=tick).autorange().at(0).print()"
    assert _printed(source, capsys) == "1\n"


def test_default_timer_is_perf_counter(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "a = Timeit.default_timer()\n"
        "b = Time.perf_counter()\n"
        "(b >= a).print()\n"
        "a.class_().name().print()"
    )
    assert _printed(source, capsys) == "True\nfloat\n"


def test_an_error_in_the_block_reaches_the_program(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Try(lambda: Timeit.timeit(lambda: 1 / 0, number=1))"
        '.except_(ZeroDivisionError, lambda e: "caught".print()).run()'
    )
    assert _printed(source, capsys) == "caught\n"


@pytest.mark.parametrize(
    ("source", "message"),
    [
        (
            'Timeit.timeit("2 ** 10")',
            "#timeit expects a block as its stmt, got a str — write .timeit(lambda: …)",
        ),
        (
            'Timeit.repeat(lambda: 0, "x = 1")',
            "#repeat expects a block as its setup, got a str — "
            "write .repeat(lambda: …)",
        ),
        (
            'Timeit.Timer("pass")',
            "#Timer expects a block as its stmt, got a str — write .Timer(lambda: …)",
        ),
        (
            "Timeit.Timer(lambda: 0, timer=5)",
            "#Timer expects a clock as its timer, got an int — write .Timer(lambda: …)",
        ),
        (
            "Timeit.timeit(lambda: 0, globals={})",
            "#timeit's globals must be none — a block already sees its names",
        ),
        (
            'Timeit.timeit(lambda: 0, number="many")',
            "#timeit's number must be an int, got a str",
        ),
        (
            "Timeit.repeat(lambda: 0, repeat=1.5, number=1)",
            "#repeat's repeat must be an int, got a float",
        ),
        (
            'Timeit.Timer(lambda: 0).autorange(None, "soon")',
            "#autorange's target_time must be a number, got a str",
        ),
        (
            "Timeit.Timer(lambda: 0).autorange(5)",
            "#autorange expects a block, got an int — "
            "write .autorange(lambda number, time_taken: …)",
        ),
        (
            'Timeit.timeit(lambda: 0, timer=lambda: "now", number=1)',
            "the timer must answer a number, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, message: str) -> None:
    assert message in _refusal(source)
