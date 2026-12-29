import heapq

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.heapq_ import Heapq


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


def test_heapq_mirrors_every_name_of_the_heapq_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Heapq) if is_message(name)}
    assert mirrored == set(heapq.__all__)


def test_heapq_is_named_heapq(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Heapq.name().print()", capsys) == "Heapq\n"


def test_heapq_has_no_instances() -> None:
    assert (
        "TypeError: Heapq has no instances — send its functions to the "
        "class, as in Heapq.nsmallest(2, [3, 1, 2])"
    ) in _refusal("Heapq()")


def test_heapq_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Heapq = 1")


def test_a_pushed_heap_pops_its_smallest_element(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "heap = []\n"
        "Heapq.heappush(heap, 3)\n"
        "Heapq.heappush(heap, 1)\n"
        "Heapq.heappush(heap, 2)\n"
        "Heapq.heappop(heap).print()\n"
        "heap.repr().print()\n"
    )
    assert _printed(source, capsys) == "1\n[2, 3]\n"


@pytest.mark.parametrize(
    ("source", "printed"),
    [
        # The program's own list is the heap, changed in place.
        ("xs = [5, 3, 1]\nHeapq.heapify(xs)\nxs.repr().print()", "[1, 3, 5]"),
        ("xs = [1, 5, 3]\nHeapq.heapify_max(xs)\nxs.repr().print()", "[5, 1, 3]"),
        (
            "xs = [1, 2]\nHeapq.heapreplace(xs, 0).print()\nxs.repr().print()",
            "1\n[0, 2]",
        ),
        (
            "xs = [1, 2]\nHeapq.heappushpop(xs, 3).print()\nxs.repr().print()",
            "1\n[2, 3]",
        ),
        ("xs = [3, 1]\nHeapq.heappush_max(xs, 4)\nxs.repr().print()", "[4, 1, 3]"),
        ("xs = [3, 1]\nHeapq.heappop_max(xs).print()\nxs.repr().print()", "3\n[1]"),
        (
            "xs = [3, 1]\nHeapq.heapreplace_max(xs, 2).print()\nxs.repr().print()",
            "3\n[2, 1]",
        ),
        (
            "xs = [3, 1]\nHeapq.heappushpop_max(xs, 2).print()\nxs.repr().print()",
            "3\n[2, 1]",
        ),
    ],
)
def test_a_heap_function_changes_the_list_in_place(
    source: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(source, capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Heapq.heappush([], 1)", "None"),
        ("Heapq.heapify([])", "None"),
        ("Heapq.heappush_max([], 1)", "None"),
        ("Heapq.heapify_max([])", "None"),
        ("Heapq.heappushpop([], 1)", "1"),
        ("Heapq.heappushpop_max([], 1)", "1"),
        ("Heapq.nlargest(2, {5, 1, 9}).repr()", "[9, 5]"),
        ("Heapq.nsmallest(2, (5, 1, 9)).repr()", "[1, 5]"),
        ("Heapq.nsmallest(2, range(10, 0, -1)).repr()", "[1, 2]"),
        (
            'Heapq.nsmallest(2, ["ccc", "a", "bb"], key=lambda s: s.len()).repr()',
            "['a', 'bb']",
        ),
        ('Heapq.nlargest(1, ["ccc", "a"], key=lambda s: s.len()).repr()', "['ccc']"),
        ("Heapq.nlargest(2, [1], key=None).repr()", "[1]"),
        ("Heapq.nlargest(2, []).class_name()", "list"),
        ("list(Heapq.merge([1, 4], (2, 3), range(5, 7))).repr()", "[1, 2, 3, 4, 5, 6]"),
        ("list(Heapq.merge([4, 1], [3, 2], reverse=True)).repr()", "[4, 3, 2, 1]"),
        (
            'list(Heapq.merge(["bb"], ["a", "ccc"], key=lambda s: s.len())).repr()',
            "['a', 'bb', 'ccc']",
        ),
        ("list(Heapq.merge()).repr()", "[]"),
        ("Heapq.merge([1])", "<merge>"),
        ("Heapq.merge([1]).class_name()", "merge"),
        ("Heapq.merge([2], [1]).next()", "1"),
    ],
)
def test_a_function_answers_what_heapq_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Heapq.heappush((1, 2), 3)", "#heappush expects a list, got a tuple"),
        ("Heapq.heappop(None)", "#heappop expects a list, got a NoneType"),
        ("Heapq.heapify({1})", "#heapify expects a list, got a set"),
        ("Heapq.heapify_max(range(3))", "#heapify_max expects a list, got a range"),
        ("Heapq.nlargest(1.5, [1, 2])", "#nlargest's n must be an int, got a float"),
        ("Heapq.nsmallest(1, 5)", "#nsmallest expects a collection, got an int"),
        (
            "Heapq.nlargest(1, [1, 2], key=3)",
            "#nlargest's key must be a block, got an int — "
            "write .nlargest(key=lambda item: …)",
        ),
        ("Heapq.merge([1], 2)", "#merge expects a collection, got an int"),
        (
            "Heapq.merge([1], reverse=1.5)",
            "#merge's reverse must be a bool, got a float",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    "send",
    [
        "Heapq.heappop([])",
        "Heapq.heapreplace([], 1)",
        "Heapq.heappop_max([])",
        "Heapq.heapreplace_max([], 1)",
    ],
)
def test_an_empty_heap_raises_index_error(
    send: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("IndexError", send, capsys) == "index out of range\n"


def test_elements_that_do_not_order_are_refused() -> None:
    assert "TypeError: int does not understand #< with a str" in _refusal(
        'Heapq.heapify([1, "a"])'
    )
