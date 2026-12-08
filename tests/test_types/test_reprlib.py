import reprlib

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.reprlib_ import Reprlib

# A decorator, which POOP bans (ADR 233).
_LEFT_OUT = {"recursive_repr"}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_reprlib_mirrors_every_name_of_reprlib_s_all_but_recursive_repr() -> None:
    mirrored = {name for name in vars(Reprlib) if is_message(name)}
    # `repr` is answered class-side, by `Reprlib`'s metaclass.
    mirrored |= {name for name in vars(type(Reprlib)) if is_message(name)}
    assert mirrored == set(reprlib.__all__) - _LEFT_OUT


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
            "#Repr's indent must be an int, a str or None, got a float",
        ),
        ('Reprlib.Repr().repr1([], "a")', "#repr1's level must be an int, got a str"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)
