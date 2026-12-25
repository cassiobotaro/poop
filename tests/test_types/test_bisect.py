import bisect

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.bisect_ import Bisect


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


def test_bisect_mirrors_every_name_of_the_bisect_module() -> None:
    # `bisect` has no `__all__`: its public names are the ones it exports.
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Bisect) if is_message(name)}
    assert mirrored == {name for name in vars(bisect) if is_message(name)}


def test_bisect_is_named_bisect(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Bisect.name().print()", capsys) == "Bisect\n"


def test_bisect_has_no_instances() -> None:
    assert (
        "TypeError: Bisect has no instances — send its functions to the "
        "class, as in Bisect.bisect([1, 3, 5], 4)"
    ) in _refusal("Bisect()")


def test_bisect_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Bisect = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Bisect.bisect_left([1, 3, 3, 5], 3)", "1"),
        ("Bisect.bisect_right([1, 3, 3, 5], 3)", "3"),
        ("Bisect.bisect([1, 3, 3, 5], 3)", "3"),
        ("Bisect.bisect([1, 3, 3, 5], 3).class_name()", "int"),
        ("Bisect.bisect_right((1, 2, 3), 2, 0, 2)", "2"),
        ("Bisect.bisect_left((1, 2, 3), 3, 1)", "2"),
        ("Bisect.bisect_left([1, 2], 2, hi=None)", "1"),
        ("Bisect.bisect_left([1, 2, 3], 3, hi=1)", "1"),
        ("Bisect.bisect([], 1)", "0"),
        ('Bisect.bisect(["a", "c"], "b")', "1"),
        (
            'Bisect.bisect([("ann", 20), ("bob", 31)], 30, key=lambda p: p.at(1))',
            "1",
        ),
        ("Bisect.bisect_left([1, 2], 2, key=None)", "1"),
        ("Bisect.insort_left([], 1)", "None"),
        ("Bisect.bisect(range(0, 100, 10), 35)", "4"),
        ('Bisect.bisect_left("abcd", "c")', "2"),
        ('Bisect.bisect(b"abc", 98)', "2"),
        ("Bisect.bisect(deque([1, 3]), 2)", "1"),
    ],
)
def test_a_search_answers_what_bisect_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Bisect.insort(xs, 4)", "[1, 3, 4, 5]"),
        ("Bisect.insort_right(xs, 3)", "[1, 3, 3, 5]"),
        ("Bisect.insort_left(xs, 0)", "[0, 1, 3, 5]"),
        ("Bisect.insort(xs, 9, 0, 1)", "[1, 9, 3, 5]"),
        ("Bisect.insort(xs, 2, key=lambda x: x.negated())", "[1, 3, 5, 2]"),
    ],
)
def test_insort_changes_the_list_in_place(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"xs = [1, 3, 5]\n{send}\nxs.repr().print()"
    assert _printed(source, capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Bisect.bisect({1}, 1)", "#bisect expects a sequence, got a set"),
        (
            "Bisect.bisect_left({1: 2}, 1)",
            "#bisect_left expects a sequence, got a dict",
        ),
        ("Bisect.bisect_right(5, 1)", "#bisect_right expects a sequence, got an int"),
        (
            "Bisect.insort((1,), 1)",
            "#insort expects a sequence that answers insert, got a tuple",
        ),
        (
            'Bisect.insort_left("a", "b")',
            "#insort_left expects a sequence that answers insert, got a str",
        ),
        (
            "Bisect.insort_right({1}, 1)",
            "#insort_right expects a sequence that answers insert, got a set",
        ),
        ("Bisect.bisect([1], 1, 1.5)", "#bisect's lo must be an int, got a float"),
        ('Bisect.bisect([1], 1, 0, "2")', "#bisect's hi must be an int, got a str"),
        (
            "Bisect.bisect([1], 1, key=2)",
            "#bisect's key must be a block, got an int — "
            "write .bisect(key=lambda item: …)",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    "send", ["Bisect.bisect([1], 1, -1)", "Bisect.insort([1], 1, -1)"]
)
def test_a_negative_lo_raises_value_error(
    send: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("ValueError", send, capsys) == "lo cannot be negative\n"


def test_elements_that_do_not_order_are_refused() -> None:
    assert "TypeError: str does not understand #< with an int" in _refusal(
        'Bisect.bisect([1, 2], "a")'
    )


def test_an_index_past_the_end_is_refused_in_the_sequence_s_words(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught("IndexError", "Bisect.bisect(range(3), 9, 0, 5)", capsys)
        == "range has no element at 4 — it has 3 elements\n"
    )


def test_the_length_is_asked_for_only_without_hi() -> None:
    squares = "class Squares(object):\n    def __getitem__(self, i): return i * i\n"
    Interpreter().run_source(f"{squares}Bisect.bisect(Squares(), 50, 0, 100)")
    assert "Squares does not understand #len" in _refusal(
        f"{squares}Bisect.bisect(Squares(), 50)"
    )
