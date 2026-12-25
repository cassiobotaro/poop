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
        (
            "Dataclasses.fields(Point).at(0).print()",
            "Field(name='x',type=<class 'int'>,default=MISSING,"
            "default_factory=MISSING,init=True,repr=True,hash=None,compare=True,"
            "metadata=frozendict(),kw_only=False,doc=None,_field_type=_FIELD)",
        ),
        ("Dataclasses.fields(Point).at(0).hash.print()", "None"),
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


def test_asdict_and_astuple_convert_inside_tuples_and_dicts(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"""{POINT}
@dataclass
class Bag(Object):
    pair: tuple
    named: dict

b = Bag((Point(1), 2), {{"p": Point(2)}})
Dataclasses.asdict(b).print()
Dataclasses.astuple(b).repr().print()
"""
    assert _printed(source, capsys) == (
        "{'pair': ({'x': 1, 'y': 0, 'tags': []}, 2), "
        "'named': {'p': {'x': 2, 'y': 0, 'tags': []}}}\n"
        "(((1, 0, []), 2), {'p': (2, 0, [])})\n"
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
        (
            'Dataclasses.make_dataclass("M", [(1, int)])',
            "expects each field as a name, a (name, type) or a (name, type, field) "
            "tuple, got a tuple",
        ),
        (
            'Dataclasses.make_dataclass("M", ["a"], eq=False, order=True)',
            "ValueError: eq must be true if order is true",
        ),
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


def test_a_class_s_own_replace_is_kept(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
@dataclass
class R(Object):
    x: int

    def replace(self):
        return "mine"

R(1).replace().print()
Dataclasses.replace(R(1), x=2).print()
"""
    assert _printed(source, capsys) == "mine\nR(x=2)\n"


def test_a_field_without_a_default_after_one_with_is_refused() -> None:
    source = "@dataclass\nclass A(Object):\n    x: int = 0\n    y: int"
    assert "TypeError: non-default argument 'y' follows default argument 'x'" in (
        _refusal(source)
    )


def test_replace_raises_what_post_init_raises(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
@dataclass
class P(Object):
    x: int

    def __post_init__(self):
        (self.x < 0).if_true(lambda: ValueError.raise_("negative"))

Try(lambda: Dataclasses.replace(P(1), x=-1)).except_(
    ValueError, lambda e: e.print()
).run()
"""
    assert _printed(source, capsys) == "ValueError: negative\n"


def test_replace_raises_a_value_error_its_factory_raises(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # A field `init=False` is made anew by its factory in the copy too.
    source = """
f = Io.BytesIO(b"ab")

@dataclass
class H(Object):
    x: int
    y: bytes = field(default_factory=f.read, init=False)

h = H(1)
h.y.print()
f.close()
Try(lambda: Dataclasses.replace(h, x=2)).except_(
    ValueError, lambda e: e.print()
).run()
"""
    assert _printed(source, capsys) == (
        "b'ab'\nValueError: I/O operation on closed file.\n"
    )


def test_order_without_eq_is_refused() -> None:
    assert "ValueError" in _refusal(
        "@dataclass(eq=False, order=True)\nclass A(Object):\n    x: int"
    )


def test_a_field_named_as_a_class_side_message_keeps_its_default(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `name`, `superclass` and `print` are messages every class answers; a
    # field's default under one of them is the class's own value (ADR 277).
    source = (
        "@dataclass\n"
        "class Person:\n"
        '    name: str = "anon"\n'
        '    superclass: str = field(default="s")\n'
        "    print: list = field(default_factory=list)\n"
        "Person().repr().print()\n"
        "Person.name.print()\n"
        'Person(name="Ana").name.print()\n'
    )
    assert _printed(source, capsys) == (
        "Person(name='anon', superclass='s', print=[])\nanon\nAna\n"
    )


def test_two_dataclasses_of_different_classes_are_unequal(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Each generated `__eq__` declines the other, and Python's own `False`
    # answered no message (ADR 297).
    source = """
@dataclass
class A:
    x: int

@dataclass
class B:
    x: int

@dataclass
class C(A):
    y: int = 0

(A(1) == B(1)).if_true_if_false(lambda: "same", lambda: "apart").print()
(A(1) != B(1)).print()
(A(1) == C(1)).print()
(1 == A(1)).print()
"""
    assert _printed(source, capsys) == "apart\nTrue\nFalse\nFalse\n"


def test_a_dataclass_asks_an_operand_that_wrote_its_equality(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
@dataclass
class A:
    x: int

class Any(Object):
    def __eq__(self, other):
        return True

(A(1) == Any()).print()
"""
    assert _printed(source, capsys) == "True\n"
