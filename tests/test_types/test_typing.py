"""`Typing`, Python's `typing` module as a class (ADR 357)."""

import typing

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types.typing_ import LEFT_OUT, MIRRORED_FUNCTIONS, Typing


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return exc_info.value.message


def test_every_name_of_typing_is_mirrored_or_left_out() -> None:
    held = {name for name in typing.__all__ if name in vars(Typing)}
    assert held | set(LEFT_OUT) == set(typing.__all__)
    assert set(MIRRORED_FUNCTIONS) <= held
    assert not held & set(LEFT_OUT)


@pytest.mark.parametrize(
    "name", ["Optional", "Callable", "ClassVar", "Any", "Literal", "Self", "List"]
)
def test_an_annotation_name_is_typing_s_own(name: str) -> None:
    assert vars(Typing)[name] is getattr(typing, name)


def test_a_dataclass_reads_class_var_and_the_other_forms(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
@dataclass(frozen=True)
class Point:
    x: int
    tag: Typing.Optional[str] = None
    extra: Typing.Annotated[Typing.Any, "free"] = None
    label: Typing.Final[str] = "p"
    count: Typing.ClassVar[int] = 0

    def moved(self, by: Typing.Callable[[int], int]) -> Typing.Self:
        return Point(by(self.x))

Point(1).moved(lambda n: n + 1).print()
Point.count.print()
list(Dataclasses.fields(Point).map(lambda f: f.name)).print()
"""
    assert _printed(source, capsys) == (
        "Point(x=2, tag=None, extra=None, label='p')\n0\nx tag extra label\n"
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('Typing.cast(int, "seven").print()', "seven"),
        ("Typing.assert_type(5, int).print()", "5"),
        ("Typing.TYPE_CHECKING.print()", "False"),
        ('str(Typing.TypeVar("T")).print()', "~T"),
        ('str(Typing.TypeVar("N", int, float)).print()', "~N"),
        ('str(Typing.TypeVar("B", bound=int, covariant=True)).print()', "+B"),
        ('str(Typing.TypeVar("C", contravariant=True)).print()', "-C"),
        ('str(Typing.TypeVar("I", infer_variance=True)).print()', "I"),
        ('str(Typing.ParamSpec("P")).print()', "~P"),
        ('str(Typing.TypeVarTuple("Ts")).print()', "~Ts"),
        ('Typing.NewType("UserId", int)(5).print()', "5"),
        ("str(Typing.Optional).print()", "typing.Optional"),
    ],
    ids=[
        "cast",
        "assert-type",
        "type-checking",
        "type-var",
        "constrained",
        "bound-covariant",
        "contravariant",
        "inferred",
        "param-spec",
        "type-var-tuple",
        "new-type",
        "a-form",
    ],
)
def test_typing_answers_as_python_s(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(source, capsys) == expected + "\n"


@pytest.mark.parametrize(
    ("source", "shown"),
    [("3", "'int'"), ('"a"', "'str'"), ("Typing", "'type'")],
    ids=["an-int", "a-str", "a-class"],
)
def test_reveal_type_writes_the_class_to_standard_error(
    source: str, shown: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"Typing.reveal_type({source})\n'after'.print()")
    printed = capsys.readouterr()
    assert printed.err == f"Runtime type is {shown}\n"
    assert printed.out == "after\n"


@pytest.mark.parametrize(
    ("source", "shown"),
    [('"abc"', "'abc'"), ('"x" * 120', "'" + "x" * 99 + "...")],
    ids=["short", "cut-at-a-hundred"],
)
def test_assert_never_raises_with_the_value(source: str, shown: str) -> None:
    assert _refusal(f"Typing.assert_never({source})") == (
        f"AssertionError: Expected code to be unreachable, but got: {shown}"
    )


def test_typing_s_decorators_hand_back_what_they_mark(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Shape:
    @Typing.overload
    def scale(self, by: int) -> int: ...
    @Typing.overload
    def scale(self, by: float) -> float: ...
    def scale(self, by):
        return by * 2

    @Typing.final
    def area(self) -> int:
        return 0

@Typing.final
class Leaf(Shape):
    @Typing.override
    def area(self) -> int:
        return 1

@Typing.dataclass_transform(frozen_default=True)
class Model:
    pass

@Typing.no_type_check
class Loose:
    pass

@Typing.disjoint_base
class Base:
    pass

Shape().scale(3).print()
Leaf().area().print()
Model().print()
Loose().print()
Base().print()
"""
    assert _printed(source, capsys) == "6\n1\n<Model>\n<Loose>\n<Base>\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "Typing.TypeVar(3)",
            "TypeError: #TypeVar's name must be a str, got an int",
        ),
        (
            "Typing.ParamSpec(Typing)",
            "TypeError: #ParamSpec's name must be a str, got ",
        ),
        (
            "Typing.NewType([1], int)",
            "TypeError: #NewType's name must be a str, got a list",
        ),
        (
            "Typing()",
            "TypeError: Typing has no instances — send its functions to the class, "
            "as in Typing.cast(int, value)",
        ),
        ("Typing.get_type_hints", "Typing does not understand"),
        ("Typing.Protocol", "Typing does not understand"),
    ],
    ids=["type-var", "param-spec", "new-type", "no-instances", "hints", "protocol"],
)
def test_typing_refuses_in_poop_s_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)
