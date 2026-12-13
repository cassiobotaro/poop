import collections

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.deque import Deque


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_deque_answers_every_method_of_python_s_deque() -> None:
    mirrored = {n for k in Deque.__mro__ for n in vars(k) if is_message(n)}
    expected = {name for name in dir(collections.deque) if is_message(name)}
    assert expected <= mirrored


def test_deque_keeps_python_s_lower_case_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed("deque.name().print()\ndeque().class_name().print()", capsys)
    assert out == "deque\ndeque\n"


def test_deque_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("deque = 1")


def test_both_ends(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "d = deque([1, 2, 3])\n"
        "d.append(4)\n"
        "d.appendleft(0)\n"
        "d.repr().print()\n"
        "d.pop().print()\n"
        "d.popleft().print()\n"
        "d.extend([7, 8])\n"
        "d.extendleft([5, 6])\n"
        "d.repr().print()\n"
        "d.rotate()\n"
        "d.repr().print()\n"
        "d.rotate(-2)\n"
        "d.repr().print()\n",
        capsys,
    )
    assert out == (
        "deque([0, 1, 2, 3, 4])\n4\n0\n"
        "deque([6, 5, 1, 2, 3, 7, 8])\n"
        "deque([8, 6, 5, 1, 2, 3, 7])\n"
        "deque([5, 1, 2, 3, 7, 8, 6])\n"
    )


def test_maxlen_is_an_attribute_and_bounds_the_deque(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "d = deque(range(5), maxlen=3)\n"
        "d.repr().print()\n"
        "d.maxlen.print()\n"
        "d.appendleft(9)\n"
        "d.repr().print()\n"
        "deque().maxlen.print()\n"
        "(d * 2).repr().print()\n"
        "d.copy().repr().print()\n",
        capsys,
    )
    assert out == (
        "deque([2, 3, 4], maxlen=3)\n3\ndeque([9, 2, 3], maxlen=3)\nNone\n"
        "deque([9, 2, 3], maxlen=3)\ndeque([9, 2, 3], maxlen=3)\n"
    )


def test_the_sequence_messages(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'd = deque("abcb")\n'
        "d.len().print()\n"
        "d.at(-1).print()\n"
        'd.at_put(0, "z").repr().print()\n'
        'd.count("b").print()\n'
        'd.index("b").print()\n'
        'd.index("b", 2).print()\n'
        'd.includes("c").print()\n'
        'd.insert(1, "y")\n'
        'd.remove("c")\n'
        "d.repr().print()\n"
        "d.reverse()\n"
        "d.repr().print()\n"
        "d.reversed().repr().print()\n"
        "d.print()\n"
        "d.clear()\n"
        "d.len().print()\n",
        capsys,
    )
    assert out == (
        "4\nb\ndeque(['z', 'b', 'c', 'b'])\n2\n1\n3\nTrue\n"
        "deque(['z', 'y', 'b', 'b'])\ndeque(['b', 'b', 'y', 'z'])\n"
        "deque(['z', 'y', 'b', 'b'])\nb b y z\n0\n"
    )


def test_a_deque_is_a_collection(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "d = deque([3, 1, 2])\n"
        "d.do(lambda x: x.print())\n"
        "d.map(lambda x: x * 10).sorted().print()\n"
        "d.filter(lambda x: x > 1).sorted().print()\n"
        "d.sum().print()\n"
        "d.iter().repr().print()\n"
        "list(d).print()\n",
        capsys,
    )
    assert out == "3\n1\n2\n10 20 30\n2 3\n6\n<deque_iterator>\n3 1 2\n"


def test_operators_and_comparisons(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "a = deque([1, 2])\n"
        "(a + deque([3])).repr().print()\n"
        "(a == deque([1, 2])).print()\n"
        "(a == [1, 2]).print()\n"
        "(a < deque([1, 3])).print()\n"
        "a += deque([5])\n"
        "a *= 2\n"
        "a.repr().print()\n",
        capsys,
    )
    assert out == ("deque([1, 2, 3])\nTrue\nFalse\nTrue\ndeque([1, 2, 5, 1, 2, 5])\n")


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("deque().pop()", "deque has no element to remove — it is empty"),
        ("deque().popleft()", "deque has no element to remove — it is empty"),
        ("deque([1]).at(3)", "deque has no element at 3 — it has 1 element"),
        ("deque([1]).remove(2)", "deque has no element equal to 2"),
        ("deque([1]).index(2)", "deque has no element equal to 2"),
        ("deque(5)", "#deque expects a collection, got an int"),
        ('deque([], "x")', "#deque's maxlen must be an int, got a str"),
        ("deque([], -1)", "deque's maxlen must not be negative"),
        ("deque([1], 1).insert(0, 2)", "deque is full — it holds its maxlen of 1"),
        ('deque().rotate("x")', "#rotate's n must be an int, got a str"),
        ("deque() + [1]", "deque does not understand #+ with a list"),
        ("d = deque()\nd += [1]", "deque does not understand #+= with a list"),
        ('d = deque()\nd *= "x"', "deque does not understand #*= with a str"),
    ],
)
def test_refusals(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_a_deque_cannot_be_hashed() -> None:
    assert "deque" in _refusal("deque().hash()")
