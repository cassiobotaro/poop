"""A `list` or a `dict` over a native one answers every message a plain one does.

What an object answers for a collection it holds is a POOP collection whose
storage is Python's own (`poop/types/_live.py`, ADR 338), so nothing a program
sends may tell the two apart, but for the native one seeing each change.
"""

import copy
from typing import TYPE_CHECKING, Any

import pytest

from poop.interpreter import Interpreter
from poop.types._bridge import to_poop, to_python
from poop.types._live import LentWalk, LiveEntries, LiveItems, lent, live

if TYPE_CHECKING:
    from collections.abc import Callable

_LIST = [
    "x.append(5)",
    "x.extend([5, 6])",
    "x.extend(x)",
    "x.insert(1, 5)",
    "x.insert(-9, 5)",
    "x.pop()",
    "x.pop(0)",
    "x.remove(1)",
    "x.reverse()",
    "x.reversed()",
    "x.sort()",
    "x.sort(reverse=True)",
    "x.sort(key=lambda each: 0 - each)",
    "x.sorted()",
    "x.clear()",
    "x.copy()",
    "x.count(1)",
    "x.index(2)",
    "x.includes(2)",
    "x.at(1)",
    "x.at(-1)",
    "x.at_put(0, 9)",
    "x.slice(1, 3)",
    "x.at(2)",
    "x.slice(0, 3, 2)",
    "x.at(-1) + 1",
    "x + [5]",
    "[5] + x",
    "x + x",
    "x * 2",
    "x == [3, 1, 2]",
    "[3, 1, 2] == x",
    "x != [1]",
    "x < [4]",
    "x <= [3, 1, 2]",
    "x > [4]",
    "x >= [3]",
    "[4] > x",
    "x.len()",
    "x.max()",
    "x.min()",
    "x.sum()",
    "list(x.map(lambda each: each * 2))",
    "list(x.filter(lambda each: each > 1))",
    "x.reduce(0, lambda a, b: a + b)",
    "list(x.iter())",
    "list(x.enumerate())",
    "list(x.zip(x))",
    "x.any(lambda each: each > 2)",
    "x.all(lambda each: each > 2)",
    "tuple(x)",
    "set(x)",
    "bool(x)",
    "x.repr()",
    "Copy.copy(x)",
    "Copy.deepcopy(x)",
    "Json.dumps(x)",
    "Pickle.loads(Pickle.dumps(x))",
    "Heapq.nsmallest(2, x)",
    "Bisect.bisect(x, 2)",
    "Statistics.mean(x)",
    "list(Itertools.chain(x, x))",
    "Random.Random(1).shuffle(x)",
    "Heapq.heapify(x)",
    "Bisect.insort(x, 2)",
    "Operator.itemgetter(1)(x)",
]

_DICT = [
    "x.at_put('c', 3)",
    "x.at_put('a', 9)",
    "x.at('a')",
    "x.at('b')",
    "x.get('z', 5)",
    "x.get('a')",
    "x.pop('a')",
    "x.pop('z', 5)",
    "x.popitem()",
    "x.clear()",
    "x.copy()",
    "x.update({'c': 3})",
    "x.update(d=4)",
    "x.setdefault('e', 5)",
    "x.setdefault('a', 5)",
    "x.keys()",
    "x.values()",
    "x.items()",
    "list(x.keys())",
    "list(x.items())",
    "x.reversed()",
    "x.includes('a')",
    "x.len()",
    "x | {'c': 3}",
    "{'c': 3} | x",
    "x | x",
    "x == {'a': 1, 'b': 2}",
    "{'a': 1, 'b': 2} == x",
    "x != {}",
    "bool(x)",
    "list(x)",
    "dict(x)",
    "x.repr()",
    "x.sorted()",
    "Copy.copy(x)",
    "Copy.deepcopy(x)",
    "Json.dumps(x)",
    "Pickle.loads(Pickle.dumps(x))",
    "OrderedDict(x)",
    "ChainMap(x).at('a')",
    "x.do(lambda key: key)",
]


def _answered(x: object, source: str) -> tuple[str, str, object]:
    """What `source` answers, or how it is refused, and what `x` is left with."""
    poop = Interpreter()
    namespace = poop.new_namespace()
    namespace["x"] = x
    try:
        poop.run_source_repl(f"answer = ({source}).repr()", namespace)
        answer = str(namespace["answer"])
    except Exception as exc:  # noqa: BLE001 — a refusal is compared too
        answer = f"{type(exc).__name__}: {exc}"
    return answer, type(x).__name__, to_python(x)


def _compared(make: Callable[[], object], source: str) -> None:
    native = make()
    plain = _answered(to_poop(make()), source)
    assert _answered(live(native), source) == plain
    # What the program did, Python's own collection has.
    assert native == plain[2]


@pytest.mark.parametrize("source", _LIST)
def test_a_live_list_answers_as_a_plain_one(source: str) -> None:
    _compared(lambda: [3, 1, 2], source)


@pytest.mark.parametrize("source", _DICT)
def test_a_live_dict_answers_as_a_plain_one(source: str) -> None:
    _compared(lambda: {"a": 1, "b": 2}, source)


@pytest.mark.parametrize("source", ["x += [5]", "x += x", "x *= 2"])
def test_a_live_list_changes_in_place(source: str) -> None:
    for kept in (to_poop([3, 1, 2]), live([3, 1, 2])):
        namespace = Interpreter().new_namespace()
        namespace["x"] = kept
        Interpreter().run_source_repl(source, namespace)
        assert namespace["x"] is kept


def test_one_native_collection_has_one_view() -> None:
    items, entries = [1], {"a": [1]}
    assert live(items) is live(items)
    assert live(entries).at(to_poop("a")) is live(entries["a"])
    assert live(items) is not live([1])


def test_the_storage_is_a_list_and_a_dict_to_python() -> None:
    items, entries = live([1, 2])._items, live({"a": 1})._data
    assert isinstance(items, LiveItems)
    assert isinstance(entries, LiveEntries)
    items[0:1] = [to_poop(5), to_poop(6)]
    items *= 2
    assert items.native == [5, 6, 2, 5, 6, 2]
    assert [to_python(each) for each in reversed(items)] == [2, 6, 5, 2, 6, 5]
    assert [to_python(each) for each in copy.copy(items)] == items.native
    assert [to_python(key) for key in reversed(entries)] == ["a"]
    assert {to_python(k): to_python(v) for k, v in copy.copy(entries).items()} == {
        "a": 1
    }


# What Python does to a collection the program lent it.
_BY_PYTHON: list[tuple[object, Callable[[Any], object]]] = [
    ([3, 1, 2], lambda x: x.append(5)),
    ([3, 1, 2], lambda x: x.extend([5, 6])),
    ([3, 1, 2], lambda x: x.insert(1, 5)),
    ([3, 1, 2], lambda x: x.pop(0)),
    ([3, 1, 2], lambda x: x.remove(1)),
    ([3, 1, 2], lambda x: x.__setitem__(0, 9)),
    ([3, 1, 2], lambda x: x.__setitem__(slice(0, 2), [7, 8, 9])),
    ([3, 1, 2], lambda x: x.__delitem__(0)),
    ([3, 1, 2], lambda x: (x[0], x[1:], len(x), list(x), 1 in x)),
    ([3, 1, 2], lambda x: ([*x, 5], [5, *x], x * 2, x == [3, 1, 2], repr(x))),
    ({"a": 1}, lambda x: x.update(b=2)),
    ({"a": 1}, lambda x: x.setdefault("b", 2)),
    ({"a": 1}, lambda x: x.pop("a")),
    ({"a": 1}, lambda x: x.__delitem__("a")),
    ({"a": 1}, lambda x: (x["a"], len(x), list(x), "a" in x, x | {"b": 2}, repr(x))),
    ({1, 2}, lambda x: x.add(3)),
    ({1, 2}, lambda x: x.discard(1)),
    ({1, 2}, lambda x: (1 in x, len(x), sorted(x), x | {5}, x & {1}, repr(x))),
]


@pytest.mark.parametrize(("value", "change"), _BY_PYTHON)
def test_python_reads_and_changes_what_a_program_lends(
    value: Any, change: Callable[[Any], object]
) -> None:
    program: Any = to_poop(copy.copy(value))
    given, kept = lent(program), copy.copy(value)
    assert change(given) == change(kept)
    assert to_python(program) == kept
    # Read back, it is the program's own.
    assert live(given) is program


def test_any_other_collection_is_walked_each_time_python_asks() -> None:
    walked = LentWalk([to_poop(1), to_poop(2)])
    assert (list(walked), list(walked), len(walked), 2 in walked) == (
        [1, 2],
        [1, 2],
        2,
        True,
    )
    assert repr(walked) == repr([to_poop(1), to_poop(2)])


@pytest.mark.parametrize(
    "send",
    [
        "Argparse.Namespace(held=HTTPStatus.OK).held",
        'Logging.makeLogRecord({"held": HTTPStatus.OK}).held',
        'Argparse.ArgumentParser().add_argument("--x", default=HTTPStatus.OK).default',
        'Logging.makeLogRecord({"msg": "%s", "args": (HTTPStatus.OK,)}).args.at(0)',
    ],
)
def test_a_library_s_enum_member_is_kept_as_itself(
    send: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"{send}.is_identical(HTTPStatus.OK).print()")
    assert capsys.readouterr().out == "True\n"


def test_a_formatter_s_default_prints_as_itself(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'form = Logging.Formatter("%(held)s", defaults={"held": Counter("a")})\n'
        'form.format(Logging.makeLogRecord({"msg": ""})).print()'
    )
    assert capsys.readouterr().out == "Counter({'a': 1})\n"
