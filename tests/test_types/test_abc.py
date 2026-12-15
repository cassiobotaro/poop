"""`Abc`, Python's `abc` module as a class (ADR 269)."""

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

_SHAPES = """
class Shape(Abc.ABC):
    @Abc.abstractmethod
    def area(self):
        pass

    @Abc.abstractmethod
    def label(self):
        pass

    def describe(self):
        f"{self.label()} of area {self.area()}".print()

class Square(Shape):
    def __init__(self, side):
        self.side = side

    def area(self):
        return self.side * self.side

    def label(self):
        return "square"

class Half(Shape):
    def area(self):
        return 1

class Sized(Abc.ABC):
    @property
    @Abc.abstractmethod
    def size(self):
        pass

    @classmethod
    @Abc.abstractmethod
    def make(cls):
        pass

"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_SHAPES + source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_SHAPES + source)
    return exc_info.value.message


def test_a_subclass_that_implements_every_abstract_method_is_created(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed("Square(3).describe()", capsys) == "square of area 9\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "Shape()",
            "TypeError: Shape is abstract and cannot be created — it has no "
            "implementation for #area and #label",
        ),
        (
            "Half()",
            "TypeError: Half is abstract and cannot be created — it has no "
            "implementation for #label",
        ),
        (
            "Sized()",
            "TypeError: Sized is abstract and cannot be created — it has no "
            "implementation for #make and #size",
        ),
    ],
    ids=["the-base", "a-subclass-that-leaves-one", "a-property-and-a-class-method"],
)
def test_an_abstract_class_cannot_be_created(source: str, refusal: str) -> None:
    assert _refusal(source) == refusal


def test_update_abstractmethods_reads_a_method_added_later(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Half.label = lambda self: "half"\n'
        "Try(lambda: Half()).except_(TypeError, lambda e: 'still'.print()).run()\n"
        "Abc.update_abstractmethods(Half).print()\n"
        "Half().describe()"
    )
    assert _printed(source, capsys) == "still\nHalf\nhalf of area 1\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Square(2).is_instance(Abc.ABC).print()", "True"),
        ("Abc.ABC.print()", "ABC"),
        ("Square.is_subclass(Shape).print()", "True"),
    ],
    ids=["an-instance", "the-base-s-name", "a-subclass"],
)
def test_abc_reads_as_python_s(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(source, capsys) == expected + "\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "Abc.abstractmethod(5)",
            "TypeError: #abstractmethod marks a method, got an int",
        ),
        (
            "Abc.update_abstractmethods(5)",
            "TypeError: #update_abstractmethods takes a class that extends Abc.ABC, "
            "got an int",
        ),
        (
            "Abc()",
            "TypeError: Abc has no instances — send its functions to the class, "
            "as in class Shape(Abc.ABC)",
        ),
        ("Abc.ABCMeta", "Abc does not understand"),
    ],
    ids=["not-a-method", "not-an-abc", "no-instances", "no-abcmeta"],
)
def test_abc_refuses_in_poop_s_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)
