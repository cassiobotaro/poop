import graphlib

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.graphlib_ import Graphlib, TopologicalSorter


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_graphlib_mirrors_every_name_of_the_graphlib_module() -> None:
    # A later Python's new name fails here rather than going unmirrored.
    mirrored = {name for name in vars(Graphlib) if is_message(name)}
    assert mirrored == set(graphlib.__all__)


def test_the_sorter_answers_every_method_of_python_s() -> None:
    native = {n for n in vars(graphlib.TopologicalSorter) if not n.startswith("_")}
    assert {n for n in vars(TopologicalSorter) if is_message(n)} == native


def test_graphlib_is_named_graphlib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Graphlib.name().print()", capsys) == "Graphlib\n"


def test_graphlib_has_no_instances() -> None:
    assert (
        "TypeError: Graphlib has no instances — send its names to the class, "
        'as in Graphlib.TopologicalSorter({"b": ["a"]})'
    ) in _refusal("Graphlib()")


def test_graphlib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Graphlib = 1")


def test_static_order_sorts_a_graph(capsys: pytest.CaptureFixture[str]) -> None:
    graph = {"pie": ["dough", "apples"], "dough": ["flour"]}
    source = (
        f"list(Graphlib.TopologicalSorter({graph!r}).static_order()).repr().print()"
    )
    expected = list(graphlib.TopologicalSorter(graph).static_order())
    assert _printed(source, capsys) == f"{expected}\n"


def test_static_order_is_a_one_shot_walk(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'order = Graphlib.TopologicalSorter({"b": ["a"]}).static_order()\n'
        "order.print()\n"
        "order.next().print()\n"
        "order.next().print()\n"
        "order.has_next().print()"
    )
    assert _printed(source, capsys) == "<static_order>\na\nb\nFalse\n"


def test_the_sorter_is_driven_step_by_step(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "ts = Graphlib.TopologicalSorter()\n"
        'ts.add("b", "a")\n'
        'ts.add("c", "b", "a")\n'
        "ts.prepare()\n"
        "ts.get_ready().repr().print()\n"
        'ts.done("a")\n'
        "ts.get_ready().repr().print()\n"
        "ts.is_active().print()\n"
        'ts.done("b")\n'
        "ts.get_ready().repr().print()\n"
        'ts.done("c")\n'
        "ts.is_active().print()\n"
        "ts.get_ready().repr().print()"
    )
    assert _printed(source, capsys) == "('a',)\n('b',)\nTrue\n('c',)\nFalse\n()\n"


def test_a_node_is_the_object_the_program_gave(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Task(Object):\n"
        "    pass\n"
        "t = Task()\n"
        "ts = Graphlib.TopologicalSorter()\n"
        "ts.add(t)\n"
        "ts.prepare()\n"
        "ts.get_ready().at(0).is_identical(t).print()"
    )
    assert _printed(source, capsys) == "True\n"


@pytest.mark.parametrize(
    ("send", "kind"),
    [
        ("Graphlib.TopologicalSorter()", "TopologicalSorter"),
        ("Graphlib.TopologicalSorter().static_order()", "static_order"),
        ("Graphlib.TopologicalSorter().add(1)", "NoneType"),
        ("Graphlib.TopologicalSorter().prepare()", "NoneType"),
        ("Graphlib.TopologicalSorter(None)", "TopologicalSorter"),
    ],
)
def test_the_answers_are_poop_values(
    send: str, kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.class_name().print()", capsys) == f"{kind}\n"


def test_a_cycle_is_a_cycle_error_naming_the_cycle(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'loop = Graphlib.TopologicalSorter({"a": ["b"], "b": ["a"]})\n'
        "Try(lambda: loop.prepare()).except_(\n"
        "    Graphlib.CycleError,\n"
        "    lambda e: [e.message().print(), e.args.at(1).print()],\n"
        ").run()\n"
        "Try(lambda: list(loop.static_order())).except_(\n"
        "    ValueError, lambda e: e.kind().name().print()\n"
        ").run()"
    )
    assert _printed(source, capsys) == (
        "nodes are in a cycle: ['a', 'b', 'a']\na b a\nCycleError\n"
    )


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "Graphlib.TopologicalSorter().get_ready()",
            "ValueError: #prepare must be sent first",
        ),
        (
            "ts = Graphlib.TopologicalSorter()\nts.prepare()\nts.add(1)",
            "ValueError: Nodes cannot be added after a call to #prepare",
        ),
        (
            'ts = Graphlib.TopologicalSorter()\nts.prepare()\nts.done("x")',
            "ValueError: node 'x' was not added using #add",
        ),
        (
            "ts = Graphlib.TopologicalSorter()\nts.add(1)\nts.prepare()\nts.done(1)",
            "ValueError: node 1 was not passed out (still not ready)",
        ),
        (
            "Graphlib.TopologicalSorter().add([1])",
            "TypeError: cannot use 'list' as a dict key",
        ),
        (
            "Graphlib.TopologicalSorter([1])",
            "TypeError: #TopologicalSorter's graph must be a dict, got a list",
        ),
        (
            'Graphlib.TopologicalSorter({"a": 1})',
            "TypeError: #TopologicalSorter expects a collection, got an int",
        ),
    ],
)
def test_a_refusal_is_in_poop_s_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_a_cycle_error_a_program_builds_keeps_its_sentence(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed('Graphlib.CycleError("x").print()', capsys) == "CycleError: x\n"
