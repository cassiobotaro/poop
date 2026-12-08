import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


_POINT = 'Point = namedtuple("Point", "x y")\n'


def test_namedtuple_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("namedtuple = 1")


def test_a_field_is_an_attribute(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        _POINT + "p = Point(1, y=2)\n"
        "p.x.print()\n"
        "(p.x + p.y).print()\n"
        "p.repr().print()\n"
        "p.print()\n"
        "Point.name().print()\n"
        "p.class_name().print()\n"
        "p.is_instance(tuple).print()\n",
        capsys,
    )
    assert out == "1\n3\nPoint(x=1, y=2)\n1 2\nPoint\nPoint\nTrue\n"


def test_a_named_tuple_is_a_tuple(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        _POINT + "p = Point(3, 4)\n"
        "x, y = p\n"
        "(x * y).print()\n"
        "p.at(1).print()\n"
        "p.len().print()\n"
        "(p == (3, 4)).print()\n"
        "(p.hash() == (3, 4).hash()).print()\n"
        "p.map(lambda v: v * 2).sum().print()\n"
        "p.count(3).print()\n"
        "p.index(4).print()\n"
        "(p + (5,)).print()\n",
        capsys,
    )
    assert out == "12\n4\n2\nTrue\nTrue\n14\n1\n1\n3 4 5\n"


def test_the_helpers_drop_python_s_underscore(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        'Point = namedtuple("Point", ["x", "y", "z"], defaults=[0])\n'
        "p = Point.make([1, 2])\n"
        "p.repr().print()\n"
        "p.replace(z=9).repr().print()\n"
        "p.asdict().print()\n"
        "Point.fields.print()\n"
        "p.fields.print()\n"
        "Point.field_defaults.print()\n",
        capsys,
    )
    assert out == (
        "Point(x=1, y=2, z=0)\nPoint(x=1, y=2, z=9)\n"
        "{'x': 1, 'y': 2, 'z': 0}\nx y z\nx y z\n{'z': 0}\n"
    )


def test_field_names_take_python_s_shapes(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'namedtuple("A", "x, y").fields.print()\n'
        'namedtuple("B", ("x",)).fields.print()\n'
        'namedtuple("C", "x def x", rename=True).fields.print()\n'
        'namedtuple("D", "").fields.len().print()\n'
        'namedtuple("D", "")().repr().print()\n',
        capsys,
    )
    assert out == "x y\nx\nx _1 _2\n0\nD()\n"


def test_a_program_can_subclass_one(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'class Point(namedtuple("Point", "x y")):\n'
        "    def norm(self):\n"
        "        return self.x * self.x + self.y * self.y\n"
        "Point(3, 4).norm().print()\n"
        "Point(3, 4).repr().print()\n",
        capsys,
    )
    assert out == "25\nPoint(x=3, y=4)\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            'namedtuple("P", "x 1y")',
            "Type names and field names must be valid identifiers: '1y'",
        ),
        (
            'namedtuple("P", "x class")',
            "Type names and field names cannot be a keyword: 'class'",
        ),
        (
            'namedtuple("P", "x _y")',
            "Field names cannot start with an underscore: '_y'",
        ),
        ('namedtuple("P", "x x")', "Encountered duplicate field name: 'x'"),
        (
            'namedtuple("P", "x", defaults=[1, 2])',
            "Got more default values than field names",
        ),
        (
            'namedtuple("P", "x count")',
            "Field names cannot hide a message of the named tuple: 'count'",
        ),
        (
            'namedtuple("P", "fields")',
            "Field names cannot hide a message of the named tuple: 'fields'",
        ),
        ('namedtuple(1, "x")', "#namedtuple expects a str type name, got an int"),
        ('namedtuple("P", [1])', "#namedtuple expects a str field name, got an int"),
        ('namedtuple("P", 5)', "#namedtuple expects a collection, got an int"),
        (
            _POINT + "Point(1)",
            "Point.__init__() missing 1 required positional argument: 'y'",
        ),
        (
            _POINT + "Point(1, 2).replace(z=3)",
            "Got unexpected field names: ['z']",
        ),
    ],
)
def test_refusals(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)
