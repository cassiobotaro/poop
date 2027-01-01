import collections

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types import counter
from poop.types._bridge import to_python
from poop.types._selectors import is_message
from poop.types.counter import Counter
from poop.types.int import Int
from poop.types.list import List


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_counter_answers_every_method_of_python_s_counter() -> None:
    mirrored = {n for k in Counter.__mro__ for n in vars(k) if is_message(n)}
    expected = {name for name in dir(collections.Counter) if is_message(name)}
    assert expected <= mirrored


def test_counter_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Counter = 1")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('Counter("abracadabra")', "Counter({'a': 5, 'b': 2, 'r': 2, 'c': 1, 'd': 1})"),
        ('Counter(["x", "y", "x"])', "Counter({'x': 2, 'y': 1})"),
        ('Counter({"a": 2, "b": 5})', "Counter({'b': 5, 'a': 2})"),
        ("Counter(a=1, b=3)", "Counter({'b': 3, 'a': 1})"),
        ("Counter()", "Counter()"),
    ],
)
def test_a_counter_is_built_as_python_s(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.repr().print()", capsys) == expected + "\n"


def test_counting_messages(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'c = Counter("abracadabra")\n'
        "c.most_common(2).print()\n"
        'c.at("a").print()\n'
        'c.at("z").print()\n'
        'c.includes("z").print()\n'
        "c.total().print()\n"
        "c.elements().sorted().print()\n"
        'c.get("z").print()\n'
        "c.most_common().len().print()\n",
        capsys,
    )
    assert out == (
        "('a', 5) ('b', 2)\n5\n0\nFalse\n11\na a a a a b b c d r r\nNone\n5\n"
    )


def test_update_adds_and_subtract_takes_away(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        'c = Counter("aab")\n'
        'c.update("ac")\n'
        "c.repr().print()\n"
        'c.update({"b": 10}, a=1)\n'
        "c.repr().print()\n"
        "c.subtract(Counter(b=20))\n"
        "c.repr().print()\n"
        "c.update()\n"
        "c.subtract()\n"
        "c.len().print()\n",
        capsys,
    )
    assert out == (
        "Counter({'a': 3, 'b': 1, 'c': 1})\n"
        "Counter({'b': 11, 'a': 4, 'c': 1})\n"
        "Counter({'a': 4, 'c': 1, 'b': -9})\n"
        "3\n"
    )


def test_the_multiset_operators(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "a = Counter(x=3, y=1)\n"
        "b = Counter(x=1, y=2)\n"
        "(a + b).repr().print()\n"
        "(a - b).repr().print()\n"
        "(a | b).repr().print()\n"
        "(a & b).repr().print()\n"
        "a += b\n"
        "a.repr().print()\n"
        "a -= Counter(x=4)\n"
        "a.repr().print()\n"
        "a |= Counter(z=1)\n"
        "a &= Counter(y=1, z=5)\n"
        "a.repr().print()\n",
        capsys,
    )
    assert out == (
        "Counter({'x': 4, 'y': 3})\n"
        "Counter({'x': 2})\n"
        "Counter({'x': 3, 'y': 2})\n"
        "Counter({'x': 1, 'y': 1})\n"
        "Counter({'x': 4, 'y': 3})\n"
        "Counter({'y': 3})\n"
        "Counter({'y': 1, 'z': 1})\n"
    )


def test_equality_and_inclusion_treat_a_missing_count_as_zero(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "(Counter(a=1) == Counter(a=1, b=0)).print()\n"
        '(Counter(a=1) == {"a": 1}).print()\n'
        "(Counter(a=1) <= Counter(a=2)).print()\n"
        "(Counter(a=1) < Counter(a=1)).print()\n"
        "(Counter(a=2) >= Counter(a=1)).print()\n"
        "(Counter(a=2) > Counter(a=1)).print()\n",
        capsys,
    )
    assert out == "True\nTrue\nTrue\nFalse\nTrue\nTrue\n"


def test_copy_answers_a_counter(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'c = Counter("ab")\nd = c.copy()\nd.update("a")\n'
        "c.repr().print()\nd.class_name().print()\n",
        capsys,
    )
    assert out == "Counter({'a': 1, 'b': 1})\nCounter\n"


def test_a_counter_is_a_collection(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'Counter("aab").map(lambda k: k.upper()).sorted().print()\n'
        'Counter("aab").is_instance(dict).print()\n',
        capsys,
    )
    assert out == "A B\nTrue\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            'Counter.fromkeys("ab")',
            "Counter.fromkeys is undefined — use Counter(collection) instead",
        ),
        ("Counter(5)", "#update expects a collection, got an int"),
        ('Counter("a").most_common("x")', "#most_common's n must be an int, got a str"),
        ('Counter("a") + 1', "Counter does not understand #+ with an int"),
        ('Counter("a") < 1', "Counter does not understand #< with an int"),
        ('c = Counter("a")\nc += 1', "Counter does not understand #+= with an int"),
        ('c = Counter("a")\nc &= 1', "Counter does not understand #&= with an int"),
    ],
)
def test_refusals(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_threads_counting_into_one_counter_lose_no_count(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
c = Counter()
work = lambda: range(5000).do(lambda i: [c.update("a"), c.subtract({"b": 1})])
ts = list(range(4).map(lambda k: Threading.Thread(target=work)))
ts.do(lambda t: t.start())
ts.do(lambda t: t.join())
[c.at("a"), c.at("b")].print()
"""
    assert _printed(source, capsys) == "20000 -20000\n"


def test_the_symmetric_difference(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source(
        'c = Counter("aab") ^ Counter("abb")\nc.repr().print()\n'
        'c ^= Counter("c")\nc.repr().print()\n'
    )
    assert capsys.readouterr().out.splitlines() == [
        "Counter({'a': 1, 'b': 1})",
        "Counter({'a': 1, 'b': 1, 'c': 1})",
    ]


def test_counts_that_do_not_order_are_shown_as_they_were_added(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source('Counter({"a": 1, "b": "x"}).print()\n')
    expected = repr(collections.Counter({"a": 1, "b": "x"}))
    assert capsys.readouterr().out == f"{expected}\n"


def test_counting_one_more_reads_only_its_own_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    held = Counter()
    held.update(List(*(Int(n) for n in range(100))))
    crossed: list[object] = []

    def counted(value: object) -> object:
        crossed.append(value)
        return to_python(value)

    monkeypatch.setattr(counter, "to_python", counted)
    held.update(List(Int(1), Int(1), Int(200)))
    held.subtract(List(Int(2)))
    assert [str(n) for n in crossed] == ["1", "1"]
    after = [str(held.at(Int(n))) for n in (1, 2, 3, 200)]
    assert after == ["3", "0", "1", "1"]


@pytest.mark.parametrize("held", ["", "ab"])
def test_a_mapping_is_copied_into_an_empty_counter_and_added_to_any_other(
    held: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f'c = Counter("{held}")\nc.update({{"x": True}})\nc.update(y=2)\nc.print()'
    Interpreter().run_source(source)
    expected = collections.Counter(held)
    expected.update({"x": True})
    expected.update(y=2)
    assert capsys.readouterr().out == f"{expected!r}\n"


def test_keys_are_counted_as_an_iterator_answers_them(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
seen = Counter()
seen.update("abab".iter().filter(lambda key: seen.at(key) == 0))
seen.print()
class Words(Object):
    def __iter__(self):
        yield "x"
        1 / 0
Try(lambda: seen.update(Words())).except_(ZeroDivisionError, lambda e: None).run()
Try(lambda: seen.subtract(Words())).except_(ZeroDivisionError, lambda e: None).run()
seen.print()
"""
    assert (
        _printed(source, capsys)
        == "Counter({'a': 1, 'b': 1})\nCounter({'a': 1, 'b': 1, 'x': 0})\n"
    )


def test_an_empty_counter_keeps_the_keywords_as_they_are(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Counter(k=OrderedDict(a=1)).print()
counts = Counter()
counts.update("ab", a=2, c=1)
counts.print()
"""
    assert _printed(source, capsys) == (
        "Counter({'k': OrderedDict({'a': 1})})\nCounter({'a': 3, 'b': 1, 'c': 1})\n"
    )
