import dataclasses

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types.dataclasses_ import Dataclasses

POINT = """
@dataclass(order=True)
class Point(Object):
    x: int
    y: int = 0
    tags: list = field(default_factory=list, repr=False)
"""

FROZEN = """
@dataclass(frozen=True)
class Pin(Object):
    a: int
"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_dataclasses_mirrors_every_name_of_the_dataclasses_module() -> None:
    # A later Python's new name fails here rather than going unmirrored.
    assert set(dataclasses.__all__) <= set(vars(Dataclasses))


def test_dataclasses_has_no_instances() -> None:
    assert (
        "TypeError: Dataclasses has no instances — send its functions to the "
        "class, as in Dataclasses.asdict(point)"
    ) in _refusal("Dataclasses()")


@pytest.mark.parametrize(
    "name", ["dataclass", "field", "KW_ONLY", "InitVar", "Dataclasses"]
)
def test_the_injected_names_cannot_be_shadowed(name: str) -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source(f"{name} = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Point(1).print()", "Point(x=1, y=0)"),
        ("Point(1, 2).repr().print()", "Point(x=1, y=2)"),
        ("Point(1).x.print()", "1"),
        ("Point(x=3, y=4).y.print()", "4"),
        ("(Point(1) == Point(1, 0)).print()", "True"),
        ("(Point(1) == Point(2)).print()", "False"),
        ("(Point(0, 5) < Point(1)).print()", "True"),
        ("(Point(1, 1) >= Point(1)).print()", "True"),
        ("Point(1).replace(y=9).print()", "Point(x=1, y=9)"),
        ("Dataclasses.replace(Point(1), x=7).print()", "Point(x=7, y=0)"),
        ("Dataclasses.asdict(Point(1)).print()", "{'x': 1, 'y': 0, 'tags': []}"),
        ("Dataclasses.astuple(Point(1)).repr().print()", "(1, 0, [])"),
        ("Dataclasses.is_dataclass(Point).print()", "True"),
        ("Dataclasses.is_dataclass(Point(1)).print()", "True"),
        ("Dataclasses.is_dataclass(1).print()", "False"),
        ("Dataclasses.fields(Point).len().print()", "3"),
        ("Dataclasses.fields(Point(1)).at(0).name.print()", "x"),
        ("Dataclasses.fields(Point).at(0).default.print()", "MISSING"),
        ("Dataclasses.fields(Point).at(1).default.print()", "0"),
        ("Dataclasses.fields(Point).at(2).repr.print()", "False"),
        ("Dataclasses.fields(Point).at(2).default_factory.print()", "list"),
        ("Dataclasses.fields(Point).at(0).print()", "Field(name='x')"),
    ],
)
def test_a_dataclass_answers_as_python_s_does(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{POINT}\n{send}", capsys) == f"{printed}\n"


def test_a_default_factory_gives_each_instance_its_own_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"{POINT}\na = Point(1)\na.tags.append(3)\nPoint(2).tags.repr().print()\n"
    assert _printed(source, capsys) == "[]\n"


def test_asdict_converts_nested_dataclasses(capsys: pytest.CaptureFixture[str]) -> None:
    source = f"""{POINT}
@dataclass
class Line(Object):
    start: Point
    points: list

Dataclasses.asdict(Line(Point(1), [Point(2)])).print()
"""
    assert _printed(source, capsys) == (
        "{'start': {'x': 1, 'y': 0, 'tags': []}, "
        "'points': [{'x': 2, 'y': 0, 'tags': []}]}\n"
    )


def test_a_factory_receives_the_pairs(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        f"{POINT}\nDataclasses.asdict(Point(1), dict_factory=lambda p: p.len()).print()"
    )
    assert _printed(source, capsys) == "3\n"


def test_a_frozen_dataclass_hashes_and_refuses_assignment(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"""{FROZEN}
(Pin(1).hash() == Pin(1).hash()).print()
Try(lambda: Pin(1).set_attr("a", 2)).except_(
    Dataclasses.FrozenInstanceError, lambda e: e.message().print()
).run()
Try(lambda: Pin(1).del_attr("a")).except_(
    AttributeError, lambda e: e.kind().print()
).run()
"""
    assert _printed(source, capsys) == (
        "True\ncannot assign to field 'a'\nFrozenInstanceError\n"
    )


def test_assigning_to_a_frozen_field_raises() -> None:
    assert "FrozenInstanceError: cannot assign to field 'a'" in _refusal(
        f"{FROZEN}\np = Pin(1)\np.a = 2"
    )


def test_post_init_and_kw_only(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
@dataclass
class K(Object):
    a: int
    _: KW_ONLY
    b: int = 2
    c: InitVar = None

    def __post_init__(self, c):
        self.a = self.a + 1

K(1, b=5).print()
"""
    assert _printed(source, capsys) == "K(a=2, b=5)\n"


def test_a_class_s_own_str_is_kept(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
@dataclass
class Named(Object):
    a: int

    def __str__(self):
        return "named"

Named(1).print()
Named(1).repr().print()
"""
    assert _printed(source, capsys) == "named\nNamed(a=1)\n"


def test_make_dataclass(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
M = Dataclasses.make_dataclass("M", ["a", ("b", int, field(default=4))], frozen=True)
M(1).print()
Dataclasses.is_dataclass(M).print()
Try(lambda: M(1).set_attr("a", 2)).except_(AttributeError, lambda e: e.kind().print()).run()
"""
    assert _printed(source, capsys) == "M(a=1, b=4)\nTrue\nFrozenInstanceError\n"


def test_dataclasses_dataclass_is_the_injected_decorator(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class A(Object):
    x: int
B = Dataclasses.dataclass(A)
B(1).print()
f = Dataclasses.field(default=3)
"""
    assert _printed(source, capsys) == "A(x=1)\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("Dataclasses.asdict(1)", "#asdict expects a dataclass instance, got an int"),
        ("Dataclasses.asdict(Point)", "#asdict expects a dataclass instance"),
        ("Dataclasses.astuple(1)", "#astuple expects a dataclass instance"),
        ("Dataclasses.replace(1)", "#replace expects a dataclass instance"),
        ("Dataclasses.fields(1)", "#fields expects a dataclass or a dataclass"),
        (
            "Dataclasses.asdict(Point(1), dict_factory=1)",
            "#asdict expects its factory to be a class or a block",
        ),
        ("Dataclasses.replace(Point(1), z=1)", "TypeError"),
        ("Point()", "TypeError"),
        ("field(default=1, default_factory=list)", "cannot specify both"),
        ("field(default_factory=1)", "default_factory to be a class or a block"),
        ("field(metadata=1)", "metadata to be a dict"),
        ("dataclass(1)", "@dataclass decorates a class, got an int"),
        ('Dataclasses.make_dataclass("M", 1)', "expects its fields as a list"),
        ('Dataclasses.make_dataclass("M", [1])', "expects each field as a name"),
        ('Dataclasses.make_dataclass("M", [], bases=1)', "bases as a tuple"),
        ('Dataclasses.make_dataclass("M", [], spam=True)', "unexpected keyword"),
        ('Dataclasses.make_dataclass("M", ["a", "a"])', "TypeError"),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(send: str, refusal: str) -> None:
    assert refusal in _refusal(f"{POINT}\n{send}")


def test_field_reads_its_options(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
@dataclass
class A(Object):
    x: int = field(default=1, hash=True, compare=False, kw_only=True, metadata={"u": 1}, doc="the x")

f = Dataclasses.fields(A).at(0)
f.init.print()
f.hash.print()
f.compare.print()
f.kw_only.print()
f.metadata.print()
f.doc.print()
f.type.print()
"""
    assert _printed(source, capsys) == (
        "True\nTrue\nFalse\nTrue\n{'u': 1}\nthe x\nint\n"
    )


def test_order_without_eq_is_refused() -> None:
    assert "ValueError" in _refusal(
        "@dataclass(eq=False, order=True)\nclass A(Object):\n    x: int"
    )
