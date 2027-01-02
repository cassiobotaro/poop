"""`Typing`, Python's `typing` module as a class (ADR 274)."""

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
        (
            "class P(Typing.NamedTuple):\n    x: int = 1\n    y: int",
            "TypeError: Non-default namedtuple field y cannot follow default field x",
        ),
        (
            "class P(Typing.NamedTuple):\n    a: int = 1\n    b: int = 2\n    c: int",
            "TypeError: Non-default namedtuple field c cannot follow default "
            "fields a, b",
        ),
        (
            "class P(Typing.NamedTuple):\n    def __init__(self):\n        pass",
            "AttributeError: Cannot overwrite NamedTuple attribute __init__",
        ),
        (
            "class Base:\n    pass\nclass P(Typing.NamedTuple, Base):\n    x: int",
            "TypeError: a NamedTuple class can only extend Typing.NamedTuple",
        ),
        (
            "class Base:\n    pass\nclass M(Typing.TypedDict, Base):\n    x: int",
            "TypeError: cannot inherit from both a TypedDict type and a "
            "non-TypedDict base class",
        ),
        (
            "class M(Typing.TypedDict):\n    x: int\n[].is_instance(M)",
            "TypeError: TypedDict does not support instance and class checks",
        ),
        (
            "class M(Typing.TypedDict):\n    x: int\nM.is_subclass(M)",
            "TypeError: TypedDict does not support instance and class checks",
        ),
        (
            "class G(Typing.Protocol):\n    pass\nG()",
            "TypeError: Protocols cannot be instantiated",
        ),
        (
            'Typing.NamedTuple("P", [()])',
            "a str field name",
        ),
    ],
    ids=[
        "type-var",
        "param-spec",
        "new-type",
        "no-instances",
        "hints",
        "default-order",
        "default-order-many",
        "own-init",
        "named-tuple-base",
        "typed-dict-base",
        "typed-dict-instance",
        "typed-dict-subclass",
        "protocol-instance",
        "named-tuple-empty-pair",
    ],
)
def test_typing_refuses_in_poop_s_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_a_named_tuple_class_is_a_namedtuple(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Point(Typing.NamedTuple):
    x: int
    y: int = 0

    def norm(self) -> int:
        return self.x * self.x + self.y * self.y

p = Point(3, 4)
p.norm().print()
str(p).print()
str(p.replace(y=1)).print()
str(Point(1)).print()
Point.fields.print()
Point.name().print()
str(Typing.NamedTuple("Pair", [("a", int), ("b", str)])(1, "z")).print()
str(Typing.NamedTuple).print()

class Empty(Typing.NamedTuple):
    pass

str(Empty()).print()
"""
    assert _printed(source, capsys) == (
        "25\nPoint(x=3, y=4)\nPoint(x=3, y=1)\nPoint(x=1, y=0)\nx y\nPoint\n"
        "Pair(a=1, b='z')\ntyping.NamedTuple\nEmpty()\n"
    )


def test_a_typed_dict_class_answers_a_dict(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Movie(Typing.TypedDict):
    title: str
    year: Typing.NotRequired[int]

class Sequel(Movie):
    part: int

m = Movie(title="Dune")
m.print()
m.at("title").print()
Movie({"title": "X"}, year=1).print()
Sequel(title="Dune", part=2).print()
Typing.TypedDict("Plain", {"a": int}, total=False)(a=1).print()
Movie.name().print()
"""
    assert _printed(source, capsys) == (
        "{'title': 'Dune'}\nDune\n{'title': 'X', 'year': 1}\n"
        "{'title': 'Dune', 'part': 2}\n{'a': 1}\nMovie\n"
    )


def test_a_protocol_and_a_generic_class_are_poop_classes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
@Typing.runtime_checkable
class Greeter(Typing.Protocol):
    def greet(self) -> str: ...

class English:
    def greet(self) -> str:
        return "hi"

class Mute:
    pass

class Formal(Greeter):
    def greet(self) -> str:
        return "good day"

English().is_instance(Greeter).print()
Mute().is_instance(Greeter).print()
Formal().greet().print()
Formal().is_instance(Greeter).print()
Greeter.name().print()

T = Typing.TypeVar("T")

class Stack(Typing.Generic[T]):
    def __init__(self):
        self.items = []

    def push(self, item: T) -> None:
        self.items.append(item)

class IntStack(Stack[int]):
    pass

s = IntStack()
s.push(1)
s.items.print()
s.print()
s.is_instance(Stack).print()

class GenericGreeter(Typing.Protocol[T]):
    def greet(self) -> T: ...

GenericGreeter.name().print()
"""
    assert _printed(source, capsys) == (
        "True\nFalse\ngood day\nTrue\nGreeter\n1\n<IntStack>\nTrue\nGenericGreeter\n"
    )


def test_type_parameters_and_aliases_run_as_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Box[T]:
    def __init__(self, item: T):
        self.item = item

    def first[U](self, xs: list[U]) -> U:
        return xs.at(0)

class IntBox(Box[int]):
    pass

class Many[*Ts, **P]:
    pass

IntBox(5).item.print()
Box(1).first([7, 8]).print()
Many().print()
type IntList = list[int]
type Pair[A] = tuple[A, A]
str(IntList).print()
str(Pair).print()
str(Typing.TypeAliasType("Alias", int)).print()
"""
    assert _printed(source, capsys) == "5\n7\n<Many>\nIntList\nPair\nAlias\n"


@pytest.mark.parametrize(
    ("asked", "answer"),
    [
        ("Mute().is_instance(Speaks)", "False"),
        ("Mute.is_subclass(Speaks)", "False"),
        ("Muter().is_instance(Speaks)", "False"),
        ("Loud().is_instance(Speaks)", "True"),
        ("Loud.is_subclass(Speaks)", "True"),
        ("Heir().is_instance(Speaks)", "True"),
    ],
)
def test_a_method_set_to_none_does_not_answer_a_protocol(
    asked: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
@Typing.runtime_checkable
class Speaks(Typing.Protocol):
    def speak(self): pass
class Loud:
    def speak(self): return "HI"
class Mute:
    speak = None
class Muter(Mute):
    pass
class Heir(Speaks):
    speak = None
{asked}.print()
"""
    assert _printed(source, capsys) == f"{answer}\n"


def test_an_attribute_set_to_none_answers_a_protocol(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
@Typing.runtime_checkable
class Named(Typing.Protocol):
    name: str
class Anonymous:
    name = None
Anonymous().is_instance(Named).print()
"""
    assert _printed(source, capsys) == "True\n"


def test_a_new_type_is_named_for_the_program(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source('str(Typing.NewType("UserId", int)).print()')
    assert capsys.readouterr().out == "__main__.UserId\n"
