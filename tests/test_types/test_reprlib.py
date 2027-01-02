import reprlib

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.reprlib_ import Reprlib


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_reprlib_mirrors_every_name_of_reprlib_s_all() -> None:
    mirrored = {name for name in vars(Reprlib) if is_message(name)}
    # `repr` is answered class-side, by `Reprlib`'s metaclass.
    mirrored |= {name for name in vars(type(Reprlib)) if is_message(name)}
    assert mirrored == {*reprlib.__all__, "aRepr"}


def test_reprlib_is_named_reprlib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Reprlib.name().print()", capsys) == "Reprlib\n"


def test_reprlib_has_no_instances() -> None:
    assert (
        "TypeError: Reprlib has no instances — send its functions to the "
        "class, as in Reprlib.repr(xs)"
    ) in _refusal("Reprlib()")


def test_reprlib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Reprlib = 1")


def test_a_value_is_shortened_as_python_s_twin(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Reprlib.repr(list(range(100))).print()
Reprlib.repr("a" * 50).print()
Reprlib.repr((1, 2, 3, 4, 5, 6, 7)).print()
Reprlib.repr({"k": [[[[[[[1]]]]]]]}).print()
Reprlib.repr({1, 2, 3, 4, 5, 6, 7, 8}).print()
Reprlib.repr(deque([1, 2, 3, 4, 5, 6, 7, 8])).print()
Reprlib.repr(2 ** 200).print()
Reprlib.repr(None).print()
"""
    assert _printed(source, capsys) == (
        "[0, 1, 2, 3, 4, 5, ...]\n'aaaaaaaaaaaa...aaaaaaaaaaaaa'\n"
        "(1, 2, 3, 4, 5, 6, ...)\n{'k': [[[[[[...]]]]]]}\n"
        "{1, 2, 3, 4, 5, 6, ...}\ndeque([1, 2, 3, 4, 5, 6, ...])\n"
        "160693804425899027...2993782792835301376\nNone\n"
    )


def test_a_value_that_holds_itself_is_shortened(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
xs = [1]
xs.append(xs)
Reprlib.repr(xs).print()
d = {}
d.at_put("me", d)
Reprlib.repr(d).print()
"""
    assert _printed(source, capsys) == (
        "[1, [1, [1, [1, [1, [1, [...]]]]]]]\n"
        "{'me': {'me': {'me': {'me': {'me': {'me': {...}}}}}}}\n"
    )


def test_a_program_s_object_is_its_own_repr(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class P(Object):
    pass
Reprlib.repr(P()).print()
Reprlib.repr(Path("a")).print()
"""
    assert _printed(source, capsys) == "<P>\nPath('a')\n"


def test_a_repr_s_limits_are_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
r = Reprlib.Repr(maxlist=2, fillvalue="…")
r.repr([1, 2, 3]).print()
r.maxlist.print()
r.maxlist = 3
r.repr([1, 2, 3, 4]).print()
[r.maxlevel, r.maxtuple, r.maxarray, r.maxdict, r.maxset, r.maxfrozenset,
 r.maxdeque, r.maxstring, r.maxlong, r.maxother].repr().print()
r.fillvalue.print()
r.indent.print()
r.indent = 2
r.indent.print()
r.repr([1, [2]]).print()
r.indent = "-"
r.indent.print()
r.repr([1]).print()
r.indent = None
r.repr1([1, [2, [3]]], 1).print()
r.print()
"""
    assert _printed(source, capsys) == (
        "[1, 2, …]\n2\n[1, 2, 3, …]\n[6, 6, 5, 4, 6, 6, 6, 30, 40, 30]\n…\n"
        "None\n2\n[\n  1,\n  [\n    2,\n  ],\n]\n-\n[\n-1,\n]\n[1, […]]\n<Repr>\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Reprlib.Repr(maxlist="a")', "#Repr's maxlist must be an int, got a str"),
        ("Reprlib.Repr(nope=1)", "#Repr has no limit named 'nope'"),
        ("Reprlib.Repr(fillvalue=1)", "#Repr's fillvalue must be a str, got an int"),
        (
            "Reprlib.Repr(indent=1.5)",
            "#Repr's indent must be an int, a str or none, got a float",
        ),
        ('Reprlib.Repr().repr1([], "a")', "#repr1's level must be an int, got a str"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


def test_recursive_repr_answers_the_fill_value_for_a_repeat(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Node(Object):\n"
        "    def __init__(self, name):\n"
        "        self.name = name\n"
        "        self.children = []\n"
        "\n"
        "    shown = Reprlib.recursive_repr()(\n"
        '        lambda self: "Node({}: {})".format(\n'
        '            self.name, ", ".join(self.children.map(lambda c: c.shown()))\n'
        "        )\n"
        "    )\n"
        "\n"
        "    def repr(self):\n"
        "        return self.shown()\n"
        "\n"
        "\n"
        'n = Node("a")\n'
        "n.children.append(n)\n"
        'n.children.append(Node("b"))\n'
        "n.repr().print()\n"
    )
    assert _printed(source, capsys) == "Node(a: ..., Node(b: ))\n"


def test_recursive_repr_takes_its_fill_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Loop(Object):\n"
        '    shown = Reprlib.recursive_repr("<loop>")(\n'
        '        lambda self: "Loop({})".format(self.shown())\n'
        "    )\n"
        "\n"
        "\n"
        "Loop().shown().print()\n"
    )
    assert _printed(source, capsys) == "Loop(<loop>)\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "Reprlib.recursive_repr(5)",
            "#recursive_repr's fillvalue must be a str, got an int",
        ),
        (
            "Reprlib.recursive_repr()(5)",
            "#recursive_repr's block expects a method, got an int",
        ),
    ],
)
def test_recursive_repr_refusals(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_a_limit_of_the_shared_repr_is_reprlibs_own(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(reprlib.aRepr, "maxlist", reprlib.aRepr.maxlist)
    source = (
        "class Main:\n"
        "    def run(self):\n"
        "        Reprlib.aRepr.maxlist.print()\n"
        "        Reprlib.aRepr.maxlist = 2\n"
        "        Reprlib.repr([1, 2, 3]).print()\n"
        "        Reprlib.aRepr.repr([1, 2, 3]).print()\n"
        "Main().run()\n"
    )
    assert _printed(source, capsys) == "6\n[1, 2, ...]\n[1, 2, ...]\n"
