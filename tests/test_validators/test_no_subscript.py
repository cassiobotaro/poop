"""`no_subscript` leaves annotations, bases and type aliases alone (ADRs 273, 275)."""

import ast

import pytest

from poop.errors import ValidationError
from poop.interpreter import Interpreter
from poop.validators.no_subscript import NoSubscriptValidator


def _errors(source: str) -> list[str]:
    return [e.message for e in NoSubscriptValidator().collect(ast.parse(source))]


@pytest.mark.parametrize(
    "source",
    [
        "def f(self, xs: list[int]) -> dict[str, int]:\n    return xs",
        "async def f(self, xs: list[int]) -> dict[str, int]:\n    return xs",
        "def f(self, *args: tuple[int, ...], **kw: dict[str, int]) -> None:\n    pass",
        "count: dict[str, int] = {}",
        "class A:\n    xs: list[int]",
        "def f(self, x: Callable[[int], list[str]] | None = None) -> None:\n    pass",
    ],
    ids=["method", "async", "star-args", "ann-assign", "class-field", "nested"],
)
def test_an_annotation_takes_python_s_notation(source: str) -> None:
    assert _errors(source) == []


@pytest.mark.parametrize(
    ("source", "line"),
    [
        ("first: int = xs[0]", 1),
        ("def f(self, x: int = xs[0]) -> None:\n    pass", 1),
        ("def f(self, xs: list[int]) -> int:\n    return xs[0]", 2),
        ("@marks[0]\ndef f(self) -> None:\n    pass", 1),
        ("xs[0]: int = 1", 1),
    ],
    ids=["ann-value", "default", "body", "decorator", "ann-target"],
)
def test_a_subscript_outside_an_annotation_is_still_refused(
    source: str, line: int
) -> None:
    errors = NoSubscriptValidator().collect(ast.parse(source))
    assert len(errors) == 1
    assert errors[0].lineno == line


def test_the_refusal_names_at() -> None:
    with pytest.raises(ValidationError) as exc_info:
        NoSubscriptValidator().validate(ast.parse("first: int = xs[0]"))
    assert exc_info.value.message == (
        "subscript obj[key] is forbidden — use obj.at(key) instead"
    )


def test_an_annotated_program_runs(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class Tally(Object):\n"
        "    counts: dict[str, int]\n"
        "    def __init__(self) -> None:\n"
        "        self.counts = {}\n"
        "    def add(self, words: list[str]) -> dict[str, int]:\n"
        "        words.do(lambda w: self.counts.at_put(w, self.counts.get(w, 0) + 1))\n"
        "        return self.counts\n"
        "total: int = 0\n"
        "Tally().add(['a', 'b', 'a']).print()\n"
        "@dataclass\n"
        "class Point:\n"
        "    xy: tuple[int, int]\n"
        "    tags: list[str]\n"
        "Point((1, 2), ['x']).print()\n"
    )
    Interpreter().run_source(source)
    assert capsys.readouterr().out == (
        "{'a': 2, 'b': 1}\nPoint(xy=(1, 2), tags=['x'])\n"
    )


@pytest.mark.parametrize(
    "source",
    [
        "class Box(Generic[T]):\n    pass",
        "class IntBox(Box[int], Mixin):\n    pass",
        "type IntList = list[int]",
        "type Pair[T] = tuple[T, T]",
        "class Box[T: list[int]]:\n    pass",
        "def first[T: dict[str, int] = dict[str, int]](self, xs: T) -> T:\n    pass",
    ],
    ids=["generic", "subscripted-base", "alias", "generic-alias", "bound", "default"],
)
def test_generic_notation_takes_python_s_form(source: str) -> None:
    assert _errors(source) == []


@pytest.mark.parametrize(
    "source",
    [
        "class Box(Base):\n    first = xs[0]",
        "@marks[0]\nclass Box(Base):\n    pass",
        "class Box[T]:\n    def m(self):\n        return xs[0]",
    ],
    ids=["class-body", "class-decorator", "generic-class-body"],
)
def test_a_class_body_still_refuses_a_subscript(source: str) -> None:
    assert len(_errors(source)) == 1


@pytest.mark.parametrize(
    "source",
    ["Box[int](3)", "Pair[str, int]('a', 1)", "Typing.Box[int](x=xs)"],
    ids=["one-argument", "two-arguments", "dotted-with-a-keyword"],
)
def test_a_generic_class_called_with_its_type_arguments_passes(source: str) -> None:
    assert _errors(source) == []


@pytest.mark.parametrize(
    "source",
    ["xs[1:2]()", "Box[int](xs[0])", "Box[xs[0]](1)", "Box[int](k=xs[0])"],
    ids=["a-slice", "an-argument", "a-type-argument", "a-keyword"],
)
def test_a_call_still_refuses_a_subscript_inside_it(source: str) -> None:
    assert len(_errors(source)) == 1
