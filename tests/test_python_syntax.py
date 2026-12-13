"""Python syntax POOP once refused and now runs as Python does."""

import re

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def test_a_walrus_binds_and_answers_the_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "(n := 10).print()\n(n + 1).print()\n"
    assert _printed(source, capsys) == "10\n11\n"


def test_a_walrus_in_a_block_binds_a_name_of_the_block(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "f = lambda x: (y := x * 2) + y\nf(3).print()\n"
    assert _printed(source, capsys) == "12\n"


def test_a_walrus_cannot_rebind_a_poop_name() -> None:
    with pytest.raises(ValidationError, match="POOP builtin name"):
        Interpreter().run_source("(Object := 5)")


_HOLDER = """
class Holder(Object):
    def __init__(self):
        self.x = 1
        self.__secret = 2

    def drop(self):
        del self.x, self.__secret
        return self.has_attr("x")

    @property
    def temp(self):
        return 20

    @temp.deleter
    def temp(self):
        "deleted".print()
"""


def test_del_removes_an_attribute_and_a_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _HOLDER + "h = Holder()\nh.drop().print()\na = 1\ndel a, h.temp\n"
    assert _printed(source, capsys) == "False\ndeleted\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ("del Holder().nope", "Holder has no attribute 'nope' to remove"),
        ("del Holder().x\ndel Holder.nope", "Holder has no attribute 'nope' to remove"),
        (
            "del [1].append",
            "list is a value — it holds no state of its own; "
            "only an object of a class you defined can be given one",
        ),
        (
            "class Plain(Object):\n    @property\n    def p(self):\n        return 1\n"
            "del Plain().p",
            "Plain computes #p — it cannot be deleted",
        ),
        ("del str.upper", "str is a POOP builtin"),
        ("del Object.print", "#print is answered by every class"),
        (
            'Holder().del_attr("nope")',
            "Holder has no attribute 'nope' to remove",
        ),
    ],
    ids=[
        "absent",
        "absent-on-the-class",
        "a-value",
        "a-property",
        "a-builtin-class",
        "a-class-side-message",
        "del_attr-words-it-the-same",
    ],
)
def test_del_is_refused_in_poop_words(source: str, refusal: str) -> None:
    with pytest.raises(ExecutionError, match=re.escape(refusal)):
        Interpreter().run_source(_HOLDER + source)


def test_del_of_a_frozen_field_raises_the_dataclass_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "@dataclass(frozen=True)\nclass P:\n    x: int\n"
        "Try(lambda: P(1).del_attr('x')).except_(Dataclasses.FrozenInstanceError, "
        "lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == "cannot delete field 'x'\n"
