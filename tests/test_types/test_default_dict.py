import collections

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.default_dict import DefaultDict


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_defaultdict_answers_every_method_of_python_s() -> None:
    mirrored = {n for k in DefaultDict.__mro__ for n in vars(k) if is_message(n)}
    expected = {n for n in dir(collections.defaultdict) if is_message(n)}
    assert expected <= mirrored


def test_defaultdict_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("defaultdict = 1")


def test_a_missing_key_is_filled_by_the_factory(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "groups = defaultdict(list)\n"
        '["apple", "avocado", "banana"].do(\n'
        "    lambda w: groups.at(w.at(0)).append(w)\n"
        ")\n"
        "groups.repr().print()\n"
        "counts = defaultdict(int)\n"
        'counts.at_put("a", counts.at("a") + 1)\n'
        "counts.repr().print()\n"
        "ticks = defaultdict(lambda: 7)\n"
        'ticks.at("x").print()\n'
        'ticks.get("y").print()\n'
        'ticks.includes("y").print()\n'
        "ticks.len().print()\n",
        capsys,
    )
    assert out == (
        "defaultdict(<class 'list'>, {'a': ['apple', 'avocado'], 'b': ['banana']})\n"
        "defaultdict(<class 'int'>, {'a': 1})\n"
        "7\nNone\nFalse\n1\n"
    )


def test_default_factory_is_an_attribute(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "defaultdict(list).default_factory.print()\n"
        "defaultdict().default_factory.print()\n",
        capsys,
    )
    assert out == "list\nNone\n"


def test_what_answers_a_defaultdict(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'd = defaultdict(list, {"a": [1]}, b=[2])\n'
        "d.repr().print()\n"
        "c = d.copy()\n"
        'c.at("z").repr().print()\n'
        "c.class_name().print()\n"
        '(d | {"q": 1}).default_factory.print()\n'
        '({"q": 1} | d).repr().print()\n'
        'defaultdict.fromkeys("a").repr().print()\n'
        "defaultdict().repr().print()\n",
        capsys,
    )
    assert out == (
        "defaultdict(<class 'list'>, {'a': [1], 'b': [2]})\n"
        "[]\ndefaultdict\nlist\n"
        "defaultdict(<class 'list'>, {'q': 1, 'a': [1], 'b': [2]})\n"
        "defaultdict(None, {'a': None})\ndefaultdict(None, {})\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ('defaultdict().at("a")', "defaultdict has no key 'a'"),
        (
            "defaultdict(5)",
            "defaultdict's default_factory must be a class, a block or none, "
            "got an int",
        ),
        ("defaultdict() | 1", "defaultdict does not understand #| with an int"),
        ("1 | defaultdict()", "int does not understand #| with a defaultdict"),
    ],
)
def test_refusals(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_a_default_dict_inside_itself_names_its_class(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'd = defaultdict(int)\nd.at_put("d", d)\nd.print()\n'
    assert _printed(source, capsys) == (
        "defaultdict(<class 'int'>, {'d': defaultdict(<class 'int'>, {...})})\n"
    )
