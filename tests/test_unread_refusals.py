"""A question that a missing name answers composes no refusal.

`does not understand #x — did you mean #y?` is looked for among every message
of the receiver, which costs more than anything around it. Counted here, never
timed (ADR 62).
"""

import pytest

from poop.interpreter import Interpreter
from poop.types import meta
from poop.types import object as object_

_SETUP = """
class Note(Object):
    total = 0

    @property
    def broken(self):
        return AttributeError.raise_("no")

class Proxy(Object):
    def does_not_understand(self, name):
        return str(name) + "!"

note = Note()
"""


@pytest.fixture
def composed(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The names a refusal was composed for."""
    names: list[str] = []
    explain = object_.explain

    def counted(obj: object, name: str, label: str | None = None) -> str:
        # `asyncio` asks each method of a class being made for its marker.
        if name != "_is_coroutine_marker":
            names.append(name)
        return explain(obj, name, label)

    monkeypatch.setattr(object_, "explain", counted)
    monkeypatch.setattr(meta, "explain", counted)
    return names


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_SETUP + source)
    return capsys.readouterr().out


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Note.total = 1\nNote.total += 1\nNote.total.print()", "2\n"),
        ('Note.set_attr("total", 5)\nNote.total.print()', "5\n"),
        ('note.has_attr("nope").print()', "False\n"),
        ('note.has_attr("total").print()', "True\n"),
        ('note.has_attr("broken").print()', "False\n"),
        ('note.get_attr("nope", 7).print()', "7\n"),
        ('(1 == "a").print()', "False\n"),
        ('("a" == note).print()', "False\n"),
        ("({1} == 1).print()", "False\n"),
        ('(b"a" == 1).print()', "False\n"),
    ],
)
def test_no_refusal_is_composed(
    source: str,
    expected: str,
    composed: list[str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed(source, capsys) == expected
    assert composed == []


def test_a_proxy_still_answers_for_every_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'Proxy().has_attr("x").print()\nProxy().get_attr("x", 1).print()'
    assert _printed(source, capsys) == "True\nx!\n"


def test_a_proxy_that_refuses_a_name_has_it_not(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Picky(Object):
    def does_not_understand(self, name):
        return AttributeError.raise_("no")

Picky().has_attr("x").print()
Picky().get_attr("x", 1).print()
"""
    assert _printed(source, capsys) == "False\n1\n"


def test_an_object_given_the_hook_answers_for_every_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
note.does_not_understand = lambda name: name
note.has_attr("x").print()
"""
    assert _printed(source, capsys) == "True\n"
