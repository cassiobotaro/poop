import collections

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.chain_map import ChainMap


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_chain_map_answers_every_method_of_python_s() -> None:
    mirrored = {n for k in ChainMap.__mro__ for n in vars(k) if is_message(n)}
    expected = {n for n in dir(collections.ChainMap) if is_message(n)}
    assert expected <= mirrored


def test_chain_map_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("ChainMap = 1")


def test_reads_search_every_mapping_in_order(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        'defaults = {"color": "red", "user": "guest"}\n'
        'given = {"user": "ana"}\n'
        "cm = ChainMap(given, defaults)\n"
        'cm.at("user").print()\n'
        'cm.at("color").print()\n'
        'cm.get("size", 0).print()\n'
        'cm.includes("color").print()\n'
        "cm.len().print()\n"
        "list(cm).sorted().print()\n"
        "cm.items().len().print()\n"
        'defaults.at_put("size", 9)\n'
        'cm.at("size").print()\n'
        "cm.repr().print()\n",
        capsys,
    )
    assert out == (
        "ana\nred\n0\nTrue\n2\ncolor user\n2\n9\n"
        "ChainMap({'user': 'ana'}, {'color': 'red', 'user': 'guest', 'size': 9})\n"
    )


def test_writes_reach_the_first_mapping(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'first = {"a": 1}\n'
        'second = {"a": 2, "b": 3}\n'
        "cm = ChainMap(first, second)\n"
        'cm.at_put("b", 9)\n'
        'cm.setdefault("c", 4).print()\n'
        'cm.setdefault("b", 0).print()\n'
        "cm.update(d=5)\n"
        "first.print()\n"
        "second.print()\n"
        'cm.pop("a").print()\n'
        'cm.pop("a", "gone").print()\n'
        "cm.popitem().print()\n"
        "cm.clear()\n"
        "first.print()\n"
        'cm.at("a").print()\n',
        capsys,
    )
    assert out == (
        "4\n9\n{'a': 1, 'b': 9, 'c': 4, 'd': 5}\n{'a': 2, 'b': 3}\n"
        "1\ngone\nd 5\n{}\n2\n"
    )


def test_maps_and_parents_are_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'cm = ChainMap({"a": 1}, {"b": 2})\n'
        "cm.maps.print()\n"
        'cm.maps.append({"c": 3})\n'
        'cm.at("c").print()\n'
        "cm.parents.repr().print()\n"
        "ChainMap().repr().print()\n",
        capsys,
    )
    assert out == ("{'a': 1} {'b': 2}\n3\nChainMap({'b': 2}, {'c': 3})\nChainMap({})\n")


def test_what_answers_a_chain_map(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'base = {"a": 1}\n'
        "cm = ChainMap(base)\n"
        'child = cm.new_child({"a": 2})\n'
        'child.at("a").print()\n'
        "cm.new_child(b=3).repr().print()\n"
        "cm.new_child().repr().print()\n"
        'c = cm.copy()\nc.at_put("a", 7)\nbase.print()\n'
        '(cm | {"z": 0}).repr().print()\n'
        '({"z": 0} | cm).repr().print()\n'
        'cm |= {"y": 5}\nbase.print()\n'
        'ChainMap.fromkeys("ab").repr().print()\n'
        '(cm == {"a": 1, "y": 5}).print()\n',
        capsys,
    )
    assert out == (
        "2\nChainMap({'b': 3}, {'a': 1})\nChainMap({}, {'a': 1})\n{'a': 1}\n"
        "ChainMap({'a': 1, 'z': 0})\nChainMap({'z': 0, 'a': 1})\n{'a': 1, 'y': 5}\n"
        "ChainMap({'a': None, 'b': None})\nTrue\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("ChainMap(5)", "ChainMap expects mappings, got an int"),
        ('ChainMap({}).at("a")', "ChainMap has no key 'a'"),
        ('ChainMap({}).pop("a")', "ChainMap has no key 'a'"),
        (
            "ChainMap({}).popitem()",
            "ChainMap has no element to remove — its first mapping is empty",
        ),
        (
            'ChainMap(frozendict({"a": 1})).at_put("b", 2)',
            "ChainMap's first mapping is a frozendict, which cannot change",
        ),
        (
            'ChainMap(frozendict({"a": 1})).update(b=2)',
            "ChainMap's first mapping is a frozendict, which cannot change",
        ),
        (
            "ChainMap().new_child(frozendict(), b=1)",
            "#new_child cannot add keywords to a frozendict, which cannot change",
        ),
        ("ChainMap() | 1", "ChainMap does not understand #| with an int"),
        ("1 | ChainMap()", "int does not understand #| with a ChainMap"),
        ("cm = ChainMap()\ncm |= 1", "ChainMap does not understand #|= with an int"),
        (
            'cm = ChainMap({"a": 1})\ncm.maps.clear()\ncm.at_put("a", 2)',
            "KeyError: ChainMap has no mapping to write to",
        ),
    ],
)
def test_refusals(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


@pytest.mark.parametrize(
    "left",
    [
        '{"a": 1}',
        'OrderedDict([("a", 1)])',
        'defaultdict(int, {"a": 1})',
        'Counter({"a": 1})',
        'frozendict({"a": 1})',
    ],
)
def test_a_dict_of_any_kind_merged_with_a_chain_map_is_a_chain_map(
    left: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f'({left} | ChainMap({{"a": 2}}, {{"b": 3}})).print()\n'
    assert _printed(source, capsys) == "ChainMap({'a': 2, 'b': 3})\n"
