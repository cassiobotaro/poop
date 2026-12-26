import copy

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.copy_ import Copy

_POINT = """
@dataclass
class Point(Object):
    x: int
    y: int
"""

_BOX = """
class Box(Object):
    def __init__(self, items):
        self.items = items
"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(kind: str, send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_copy_mirrors_every_name_of_copy_s_all() -> None:
    mirrored = {name for name in vars(Copy) if is_message(name)}
    assert mirrored == set(copy.__all__)


def test_copy_is_named_copy(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Copy.name().print()", capsys) == "Copy\n"


def test_copy_has_no_instances() -> None:
    assert (
        "TypeError: Copy has no instances — send its functions to the class, "
        "as in Copy.deepcopy(xs)"
    ) in _refusal("Copy()")


def test_copy_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Copy = 1")


def test_copy_shares_what_the_original_holds(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
xs = [[1], 2]
ys = Copy.copy(xs)
ys.is_identical(xs).print()
ys.at(0).is_identical(xs.at(0)).print()
ys.class_name().print()
"""
    assert _printed(source, capsys) == "False\nTrue\nlist\n"


def test_deepcopy_copies_what_the_original_holds(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
xs = [[1], {"a": [2]}]
ys = Copy.deepcopy(xs)
ys.at(0).append(9)
ys.at(1).at("a").append(9)
xs.repr().print()
ys.repr().print()
"""
    assert _printed(source, capsys) == "[[1], {'a': [2]}]\n[[1, 9], {'a': [2, 9]}]\n"


def test_a_program_s_object_is_copied(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        _BOX
        + """
b = Box([1])
shallow = Copy.copy(b)
deep = Copy.deepcopy(b)
shallow.class_name().print()
shallow.items.is_identical(b.items).print()
deep.items.is_identical(b.items).print()
"""
    )
    assert _printed(source, capsys) == "Box\nTrue\nFalse\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Copy.copy(1)", "1"),
        ('Copy.deepcopy("s")', "s"),
        ('Copy.copy(Counter("aab"))', "Counter({'a': 2, 'b': 1})"),
        ('Copy.deepcopy(Decimal("1.10"))', "1.10"),
        ("Copy.copy(lambda x: x).class_name()", "block"),
    ],
)
def test_a_value_is_copied_as_python_copies_it(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Copy.replace(Point(1, 2), y=5)", "Point(x=1, y=5)"),
        ('Copy.replace(namedtuple("Pt", "x y")(1, 2), x=9).repr()', "Pt(x=9, y=2)"),
        ("Copy.replace(Date(2026, 1, 1), year=2027)", "2027-01-01"),
        ("Copy.replace(DateTime(2026, 1, 1, 8), hour=9)", "2026-01-01 09:00:00"),
        ("Copy.replace(Date(2026, 1, 1)).class_name()", "Date"),
    ],
)
def test_replace_answers_a_copy_with_fields_changed(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(_POINT + f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("Copy.replace(5, x=1)", "#replace cannot copy an int"),
        ('Copy.replace("s")', "#replace cannot copy a str"),
        (
            "Copy.replace(Point(1, 2), z=1)",
            "#replace has no field 'z' to change on a Point",
        ),
        ("Copy.copy(Itertools.count(1))", "#copy cannot copy a count"),
        ("Copy.deepcopy(Itertools.count(1))", "#deepcopy cannot copy a count"),
        ("Copy.replace(TimeDelta(days=1), days=3)", "#replace cannot copy a TimeDelta"),
    ],
)
def test_what_cannot_be_copied_is_refused_in_poop_s_words(
    send: str, message: str
) -> None:
    assert f"TypeError: {message}" in _refusal(_POINT + send)


def test_a_file_cannot_be_copied(
    tmp_path: object, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
f = Path({str(tmp_path)!r}).joinpath("a.txt").open("w")
Try(lambda: Copy.copy(f)).except_(TypeError, lambda e: e.message().print()).run()
Try(lambda: Copy.deepcopy(f)).except_(TypeError, lambda e: e.message().print()).run()
f.close()
"""
    assert _printed(source, capsys) == (
        "#copy cannot copy a File\n#deepcopy cannot copy a File\n"
    )


def test_a_bad_value_for_a_field_keeps_python_s_sentence(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught("ValueError", "Copy.replace(Date(2026, 1, 1), month=13)", capsys)
        == "month must be in 1..12, not 13\n"
    )


def test_a_named_tuple_keeps_its_own_sentence(
    capsys: pytest.CaptureFixture[str],
) -> None:
    send = 'Copy.replace(namedtuple("Pt", "x y")(1, 2), z=1)'
    assert _caught("ValueError", send, capsys) == (
        "Got unexpected field names: ['z']\n"
    )


def test_a_program_s_own_type_error_is_not_reworded() -> None:
    source = """
@dataclass
class Strict(Object):
    x: int
    def __post_init__(self):
        self.x.is_instance(int).if_false(lambda: TypeError("x is wrong").raise_())
Copy.replace(Strict(1), x="a")
"""
    assert "TypeError: x is wrong" in _refusal(source)


def test_error_is_copy_s_exception(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Copy.Error.name().print()
Try(lambda: Copy.Error("bad").raise_()).except_(Exception, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == "Error\nbad\n"
