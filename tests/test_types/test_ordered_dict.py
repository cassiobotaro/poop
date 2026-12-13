import collections

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.ordered_dict import OrderedDict


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_ordered_dict_answers_every_method_of_python_s() -> None:
    mirrored = {n for k in OrderedDict.__mro__ for n in vars(k) if is_message(n)}
    expected = {n for n in dir(collections.OrderedDict) if is_message(n)}
    assert expected <= mirrored


def test_ordered_dict_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("OrderedDict = 1")


def test_order_messages(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'od = OrderedDict([("a", 1), ("b", 2)], c=3)\n'
        "od.repr().print()\n"
        'od.move_to_end("a")\n'
        "list(od.keys()).print()\n"
        'od.move_to_end("a", last=False)\n'
        "list(od.keys()).print()\n"
        "od.popitem().print()\n"
        "od.popitem(last=False).print()\n"
        "od.repr().print()\n"
        "OrderedDict().repr().print()\n",
        capsys,
    )
    assert out == (
        "OrderedDict({'a': 1, 'b': 2, 'c': 3})\n"
        "b c a\na b c\nc 3\na 1\nOrderedDict({'b': 2})\nOrderedDict()\n"
    )


def test_equality_is_ordered_only_between_two(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "a = OrderedDict(x=1, y=2)\n"
        "b = OrderedDict(y=2, x=1)\n"
        "(a == b).print()\n"
        '(a == {"y": 2, "x": 1}).print()\n'
        '({"y": 2, "x": 1} == a).print()\n',
        capsys,
    )
    assert out == "False\nTrue\nTrue\n"


def test_what_answers_an_ordered_dict(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "a = OrderedDict(x=1)\n"
        "a.copy().class_name().print()\n"
        '(a | {"y": 2}).repr().print()\n'
        '({"y": 2} | a).repr().print()\n'
        'OrderedDict.fromkeys("ab", 0).repr().print()\n'
        "list(a.reversed()).print()\n"
        'a |= {"z": 3}\n'
        "a.repr().print()\n",
        capsys,
    )
    assert out == (
        "OrderedDict\nOrderedDict({'x': 1, 'y': 2})\nOrderedDict({'y': 2, 'x': 1})\n"
        "OrderedDict({'a': 0, 'b': 0})\nx\nOrderedDict({'x': 1, 'z': 3})\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ('OrderedDict().move_to_end("a")', "OrderedDict has no key 'a'"),
        (
            "OrderedDict().popitem()",
            "OrderedDict has no element to remove — it is empty",
        ),
        ("OrderedDict() | 1", "OrderedDict does not understand #| with an int"),
        ("1 | OrderedDict()", "int does not understand #| with an OrderedDict"),
    ],
)
def test_refusals(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)
