import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter

_COLOR = """
class Color(Enum):
    RED = auto()
    GREEN = auto()
    CRIMSON = 1
"""

_PRIO = """
class Prio(IntEnum):
    LOW = 1
    HIGH = 2
"""

_MODE = """
class Mode(StrEnum):
    READ = auto()
    WRITE = auto()
"""

_PERM = """
class Perm(Flag):
    R = 4
    W = 2
    X = 1
"""

_BITS = """
class Bits(IntFlag):
    A = auto()
    B = auto()
"""

_PLANET = """
class Planet(Enum):
    EARTH = (5.97, 6.37)

    def __init__(self, mass, radius):
        self.mass = mass
        self.radius = radius

    def density(self):
        return self.mass / self.radius
"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


@pytest.mark.parametrize(
    ("setup", "send", "printed"),
    [
        (_COLOR, "Color.RED", "Color.RED"),
        (_COLOR, "Color.RED.repr()", "Color.RED"),
        (_COLOR, "Color.GREEN.value", "2"),
        (_COLOR, "Color.GREEN.value.class_name()", "int"),
        (_COLOR, "Color.RED.name", "RED"),
        (_COLOR, "Color.RED.class_name()", "Color"),
        (_COLOR, "Color.RED.is_instance(Color)", "True"),
        (_COLOR, "Color.RED.is_instance(Enum)", "True"),
        (_COLOR, "Color(1)", "Color.RED"),
        (_COLOR, "Color.CRIMSON", "Color.RED"),
        (_COLOR, "Color.len()", "2"),
        (_COLOR, "Color.list()", "Color.RED Color.GREEN"),
        (_COLOR, "Color.iter().next()", "Color.RED"),
        (_COLOR, "Color.members()", "RED GREEN CRIMSON"),
        (_COLOR, 'Color.at("CRIMSON")', "Color.RED"),
        (_COLOR, "Color.contains(Color.GREEN)", "True"),
        (_COLOR, "Color.contains(2)", "True"),
        (_COLOR, "Color.contains(7)", "False"),
        (_COLOR, "Color.includes(Color.GREEN)", "True"),
        (_COLOR, "Color.includes(2)", "True"),
        (_COLOR, "Color.includes(7)", "False"),
        (_COLOR, "Color.name()", "Color"),
        (_COLOR, "Color.superclass()", "Enum"),
        (_COLOR, "Color.RED == Color(1)", "True"),
        (_COLOR, "Color.RED == Color.GREEN", "False"),
        (_COLOR, "Color.RED.hash() == Color(1).hash()", "True"),
        (_PRIO, "Prio.HIGH", "2"),
        (_PRIO, "Prio.HIGH.repr()", "Prio.HIGH"),
        (_PRIO, "Prio.HIGH + 1", "3"),
        (_PRIO, "Prio.LOW < Prio.HIGH", "True"),
        (_PRIO, "Prio.HIGH == 2", "True"),
        (_PRIO, "Prio(2).name", "HIGH"),
        (_PRIO, "Prio.HIGH.value.class_name()", "int"),
        (_MODE, "Mode.WRITE", "write"),
        (_MODE, "Mode.WRITE.upper()", "WRITE"),
        (_MODE, 'Mode.READ == "read"', "True"),
        (_MODE, 'Mode("write").name', "WRITE"),
        (_PERM, "Perm.R | Perm.W", "Perm.R|W"),
        (_PERM, "(Perm.R | Perm.W).value", "6"),
        (_PERM, "(Perm.R | Perm.W).name", "R|W"),
        (_PERM, "Perm(6)", "Perm.R|W"),
        (_PERM, "(Perm.R | Perm.W) & Perm.W", "Perm.W"),
        (_PERM, "(Perm.R | Perm.W).contains(Perm.R)", "True"),
        (_PERM, "(Perm.R | Perm.W).contains(Perm.X)", "False"),
        (_PERM, "(Perm.R | Perm.W).includes(Perm.R)", "True"),
        (_PERM, "(Perm.R | Perm.W).includes(Perm.X)", "False"),
        (_PERM, "(Perm.R | Perm.X).len()", "2"),
        (_PERM, "(Perm.R | Perm.X).list()", "Perm.R Perm.X"),
        (_PERM, "Perm.R.bit_invert()", "Perm.W|X"),
        (_PERM, "Perm(0).name", "None"),
        (_PERM, "Perm.len()", "3"),
        (_PERM, "Perm.contains(6)", "True"),
        (_PERM, "Perm.R.hash() == Perm(4).hash()", "True"),
        (_PERM, "{Perm.R: 1}.at(Perm(4))", "1"),
        (_BITS, "Bits.B", "2"),
        (_BITS, "Bits.A | Bits.B", "3"),
        (_BITS, "(Bits.A | Bits.B).repr()", "Bits.A|B"),
        (_BITS, "(Bits.A | Bits.B) + 1", "4"),
        (_BITS, "Bits(3).name", "A|B"),
        (_BITS, "Bits(2) == Bits.B", "True"),
        # A combination `enum` builds for a negative number holds the bits it
        # names, as Python's `int(Bits(-1))` is `3`.
        (_BITS, "Bits(-1)", "3"),
        (_BITS, "Bits(-1) + 0", "3"),
        (_BITS, "Bits(-2).repr()", "Bits.B"),
        (_BITS, "Bits(5)", "5"),
        # `&`, `|` and `^` with an `int` answer a member, as Python's do.
        (_BITS, "(Bits.A & 3).repr()", "Bits.A"),
        (_BITS, "(3 & Bits.A).repr()", "Bits.A"),
        (_BITS, "(Bits.A | 4).repr()", "Bits.A|4"),
        (_BITS, "(4 | Bits.A).repr()", "Bits.A|4"),
        (_BITS, "(Bits.A ^ 3).repr()", "Bits.B"),
        (_BITS, "(3 ^ Bits.A).repr()", "Bits.B"),
        (_BITS, "Bits.A.bit_invert().repr()", "Bits.B"),
        (_PLANET, "Planet.EARTH.value", "5.97 6.37"),
        (_PLANET, "Planet.EARTH.mass", "5.97"),
        (_PLANET, "Planet.EARTH.density() > 0.9", "True"),
        ("", 'Enum("Animal", "ANT BEE").BEE.value', "2"),
        ("", 'Enum("Animal", "ANT BEE").BEE', "Animal.BEE"),
        ("", 'Enum("Animal", ["ANT", "BEE"], start=10).BEE.value', "11"),
        ("", 'Enum("Animal", [("ANT", 5)]).ANT.value', "5"),
        ("", 'Enum("Animal", {"ANT": "a"}).ANT.value', "a"),
        ("", 'IntEnum("Level", "LOW HIGH").HIGH + 1', "3"),
    ],
)
def test_an_enum_answers(
    setup: str, send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{setup}\n({send}).print()", capsys) == f"{printed}\n"


def test_an_enum_class_walks_its_members(capsys: pytest.CaptureFixture[str]) -> None:
    source = f"{_COLOR}\nColor.do(lambda c: c.name.print())"
    assert _printed(source, capsys) == "RED\nGREEN\n"


def test_a_flag_walks_its_members(capsys: pytest.CaptureFixture[str]) -> None:
    source = f"{_PERM}\n(Perm.R | Perm.X).do(lambda p: p.name.print())"
    assert _printed(source, capsys) == "R\nX\n"


def test_a_value_no_member_holds_raises_value_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f"{_COLOR}\n"
        "Try(lambda: Color(5)).except_(ValueError, "
        "lambda e: e.message().print()).run()"
    )
    assert _printed(source, capsys) == "5 is not a valid Color\n"


@pytest.mark.parametrize(
    ("setup", "send", "refusal"),
    [
        (_COLOR, 'Color.at("BLUE")', "KeyError: BLUE"),
        (
            _COLOR,
            "Color.at(1)",
            "TypeError: #at expects a member's name as a str, got int",
        ),
        (
            _COLOR,
            "Color(1, 2)",
            "ValueError: (1, 2) is not a valid Color",
        ),
        (
            _PERM,
            "Perm.R.contains(1)",
            "TypeError: #contains expects a Perm, got int",
        ),
        (
            _PERM,
            "Perm.R.includes(1)",
            "TypeError: #includes expects a Perm, got int",
        ),
        (
            "",
            "Enum(1)",
            "TypeError: Enum has no members to look up; to build an enum, send it "
            'a name and its members, as in Enum("Color", "RED GREEN")',
        ),
        (
            "",
            'Enum("Animal")',
            "TypeError: Enum has no members to look up",
        ),
        (
            "",
            'Enum("Animal", 5)',
            "TypeError: an enum's members are a str of names, a list of names, "
            "(name, value) pairs, or a dict, got int",
        ),
        (_COLOR, "Color.RED.value(1)", "an int cannot be called"),
    ],
)
def test_an_enum_refuses(setup: str, send: str, refusal: str) -> None:
    assert refusal in _refusal(f"{setup}\n{send}")


def test_a_member_cannot_be_reassigned() -> None:
    assert "AttributeError: cannot reassign member 'RED'" in _refusal(
        f"{_COLOR}\nColor.set_attr('RED', 3)"
    )


@pytest.mark.parametrize(
    "name", ["Enum", "IntEnum", "StrEnum", "Flag", "IntFlag", "auto"]
)
def test_the_enum_names_cannot_be_shadowed(name: str) -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source(f"{name} = 1")


@pytest.mark.parametrize(
    ("name", "printed"),
    [
        ("Enum", "Enum"),
        ("IntEnum", "IntEnum"),
        ("StrEnum", "StrEnum"),
        ("Flag", "Flag"),
        ("IntFlag", "IntFlag"),
        ("auto", "auto"),
    ],
)
def test_each_name_answers_its_python_name(
    name: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{name}.name().print()", capsys) == f"{printed}\n"


def test_auto_answers_poop_messages(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("auto().class_name().print()", capsys) == "auto\n"


def test_a_negative_value_finds_the_combination_already_made(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `Bits(-1)` is every bit, `A|B`: `enum` answers the combination `Bits(3)`
    # already made, whose number is set.
    source = (
        _BITS + "both = Bits(3)\n"
        "every = Bits(-1)\n"
        "every.is_identical(both).print()\n"
        "every.print()\n"
        "(every + 0).print()\n"
        "every.name.print()\n"
    )
    assert _printed(source, capsys) == "True\n3\n3\nA|B\n"


def test_an_int_flag_refuses_a_str_operand() -> None:
    assert _refusal(_BITS + 'Bits.A & "x"') == (
        "TypeError: Bits does not understand #& with a str (line 5)"
    )


def test_an_int_flag_subclass_keeps_its_own_operator(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Mask(IntFlag):\n"
        "    A = 1\n"
        "    def __and__(self, other):\n"
        '        return "own"\n'
        "(Mask.A & 1).print()\n"
    )
    assert _printed(source, capsys) == "own\n"


def test_an_enum_with_a_member_named_list_is_walked(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'E = Enum("E", ["list", "B"])\nlist(E.map(lambda e: e.value)).print()\n'
    assert _printed(source, capsys) == "1 2\n"


def test_an_enum_of_a_mirrored_module_is_walked(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "HTTPStatus.find(lambda status: status.is_client_error).name.print()\n"
    assert _printed(source, capsys) == "BAD_REQUEST\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("Enum.unique(5)", "AttributeError: #unique expects an enum, got an int"),
        (
            "Enum.unique(int)",
            "AttributeError: #unique expects an enum, got the class int",
        ),
        (
            "Enum.verify(Enum.UNIQUE)(5)",
            "AttributeError: #verify expects an enum, got an int",
        ),
        (
            "Enum.verify(Enum.UNIQUE)(int)",
            "TypeError: #verify expects an enum, got the class int",
        ),
        (
            'Enum.show_flag_values("a")',
            "TypeError: #show_flag_values expects a flag or an int, got a str",
        ),
        ("Color.STRICT", "Color does not understand #STRICT"),
        ("Color.unique", "Color does not understand #unique"),
        ("Color.RED.verify", "Color does not understand #verify"),
        ("Flag.member", "Flag does not understand #member"),
    ],
)
def test_a_name_of_the_enum_module_refuses(send: str, refusal: str) -> None:
    assert refusal in _refusal(f"{_COLOR}\n{send}")


def test_only_enum_lists_the_names_of_the_module(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f"{_COLOR}\n"
        'Enum.dir().includes("unique").print()\n'
        'Color.dir().includes("unique").print()\n'
        "class Role(Enum):\n    member = 1\n"
        'Role.dir().includes("member").print()\n'
    )
    assert _printed(source, capsys) == "True\nFalse\nTrue\n"


def test_a_program_may_name_a_variable_as_the_module_does(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "member = 1\nunique = 2\n(member + unique).print()"
    assert _printed(source, capsys) == "3\n"


@pytest.mark.parametrize(
    "members",
    [
        'zip(["LOW", "HIGH"], [1, 2])',
        '{"LOW": 1, "HIGH": 2}.items()',
        'Itertools.islice([("LOW", 1), ("HIGH", 2), ("TOP", 3)], 2)',
    ],
)
def test_an_enum_is_built_from_any_iterable_of_pairs(
    members: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'Level = Enum("Level", {members})\n'
        "list(Level.map(lambda level: (level.name, level.value))).repr().print()"
    )
    assert _printed(source, capsys) == "[('LOW', 1), ('HIGH', 2)]\n"


def test_only_a_list_or_a_tuple_of_names_is_numbered() -> None:
    assert "an enum's members are" in _refusal('Enum("Level", ["LOW"].iter())')


@pytest.mark.parametrize(
    "members",
    ['{"A": value}', '[("A", value)]', '[["A", value]]', 'zip(["A"], [value])'],
)
def test_an_enum_built_by_a_call_keeps_each_value(
    members: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        'value = Counter("a")\n'
        f'Made = Enum("Made", {members})\n'
        "Made.A.value.repr().print()\n"
        "Made.A.value.is_identical(value).print()\n"
        'Enum("Made", {"A": HTTPStatus.OK}).A.value.repr().print()'
    )
    assert _printed(source, capsys) == "Counter({'a': 1})\nTrue\nHTTPStatus.OK\n"


@pytest.mark.parametrize(
    ("member", "shown"),
    [
        ("Mode.READ", "Mode.READ"),
        ("HTTPMethod.GET", "HTTPMethod.GET"),
        ("Enum.EnumCheck.UNIQUE", "EnumCheck.UNIQUE"),
    ],
)
def test_a_str_enum_s_member_shows_which_it_is(
    member: str, shown: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f"{_MODE}\n{member}.repr().print()\n[{member}].repr().print()\n"
        f"({member} + '!').print()\n({member}.value + '!').print()"
    )
    shown_alone, shown_listed, printed, value = _printed(source, capsys).splitlines()
    assert (shown_alone, shown_listed) == (shown, f"[{shown}]")
    assert printed == value


_NAMED = """
TT = namedtuple("TT", "id size")


class Sized(TT):
    def doubled(self):
        return self.size * 2


class Table(Enum):
    NONE = TT(0, 3)
    SOME = Sized(4, 5)
    PLAIN = 1, 2

    def __init__(self, number, size):
        self.total = number + size
"""


@pytest.mark.parametrize(
    ("asked", "answer"),
    [
        ("Table.NONE.value.repr()", "TT(id=0, size=3)"),
        ("Table.NONE.value.size", "3"),
        ("Table.SOME.value.doubled()", "10"),
        ("Table.SOME.total", "9"),
        ("Table.PLAIN.value.repr()", "(1, 2)"),
        ("Table(TT(0, 3)).repr()", "Table.NONE"),
        ("Table((1, 2)).repr()", "Table.PLAIN"),
    ],
)
def test_a_named_tuple_is_the_value_of_a_member(
    asked: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{_NAMED}\n{asked}.print()", capsys) == f"{answer}\n"


def test_an_auto_inside_a_named_tuple_keeps_its_kind(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
TT = namedtuple("TT", "id size")
class Table(Enum):
    FEW = TT(auto(), 7)
    MANY = TT(auto(), 8)
Table.MANY.value.repr().print()
Table.MANY.value.is_identical(Table.MANY.value).print()
"""
    assert _printed(source, capsys) == "TT(id=2, size=8)\nTrue\n"


_ALIASED = """
class Color(Enum):
    RED = 1
    BLUE = 2
    def __init__(self, number):
        self._add_alias_(f"DEEP_{self.name}")
        self._add_value_alias_(number * 10)
        self._add_value_alias_((number, number))
    def named(self, name):
        return self._add_alias_(name)
    def also(self, value):
        return self._add_value_alias_(value)
"""


@pytest.mark.parametrize(
    ("asked", "answer"),
    [
        ("Color.DEEP_RED", "Color.RED"),
        ('Color.at("DEEP_BLUE")', "Color.BLUE"),
        ("Color(20)", "Color.BLUE"),
        ("Color((1, 1))", "Color.RED"),
        ("Color.list()", "Color.RED Color.BLUE"),
        ('Color.RED.named("RED")', "None"),
    ],
)
def test_a_member_takes_an_alias(
    asked: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{_ALIASED}\n{asked}.print()", capsys) == f"{answer}\n"


@pytest.mark.parametrize(
    ("sent", "sentence"),
    [
        ('Color.RED.named("BLUE")', "'BLUE' is already bound: Color.BLUE"),
        ("Color.RED.also(2)", "2 is already bound: Color.BLUE"),
        ("Color.RED.named(3)", "#_add_alias_ takes a name as a str, got an int"),
    ],
)
def test_an_alias_another_member_has_is_refused(sent: str, sentence: str) -> None:
    assert sentence in _refusal(f"{_ALIASED}\n{sent}")
