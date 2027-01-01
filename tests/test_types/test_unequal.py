import pytest

from poop.interpreter import Interpreter

ANY = """
class Any(Object):
    def __eq__(self, other):
        return True

    def __ne__(self, other):
        return "asked"

    def __hash__(self):
        return (1).hash()

a = Any()
"""

# One receiver per `__eq__` in the library.
_LEFT = (
    "1",
    "1.5",
    "True",
    "1j",
    '"s"',
    'b"s"',
    "[1]",
    "(1,)",
    "{1}",
    "{1: 2}",
    "{1: 2}.keys()",
    "range(2)",
    "slice(1, 2)",
    "None",
    "object()",
    "int",
    '"s".upper',
    "Decimal(1)",
    "Decimal.getcontext()",
    "Fraction(1)",
    "Date(2020, 1, 1)",
    'Path("x")',
    'Re.compile("a")',
    'Counter("a")',
    'Ipaddress.ip_address("1.1.1.1")',
    "Statistics.NormalDist(0, 1)",
    "Argparse.Namespace(x=1)",
    'ElementTree.Element("a")',
    "Email.message.Message()",
    "Email.policy.default",
    "Http.cookies.Morsel()",
    "Weakref.ref(Any())",
    "Weakref.WeakSet()",
    'Xmlrpc.client.Binary(b"a")',
    "Xmlrpc.client.DateTime(0)",
    'Sqlite3.Row(Sqlite3.connect(":memory:").cursor(), (1,))',
)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


@pytest.mark.parametrize("left", _LEFT)
def test_an_operand_that_knows_nothing_of_the_other_asks_it(
    left: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"{ANY}({left} == a).print()\n({left} == object()).print()\n"
    assert _printed(source, capsys) == "True\nFalse\n"


@pytest.mark.parametrize("left", ["1", "[1]", "None", "object()", 'Path("x")'])
def test_unequal_asks_the_other_operands_own(
    left: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{ANY}({left} != a).print()\n", capsys) == "asked\n"


def test_a_class_with_its_own_equality_flips_it_for_unequal(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"""{ANY}
class One(Object):
    def __eq__(self, other):
        return True

(One() != a).print()
(a != a).print()
"""
    assert _printed(source, capsys) == "False\nasked\n"


def test_a_collection_finds_what_an_element_equals(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"""{ANY}
[5, 6].includes(a).print()
(5, 6).index(a).print()
[5, 6].count(a).print()
{{1: "one"}}.at(a).print()
([5] == [a]).print()
"""
    assert _printed(source, capsys) == "True\n0\n2\none\nTrue\n"


def test_a_caught_error_asks_the_other_operand(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"""{ANY}
Try(lambda: ValueError("x").raise_()).except_(
    ValueError, lambda e: (e == a).print()
).run()
"""
    assert _printed(source, capsys) == "True\n"


# Each class whose operand asks it back, and one of each that may equal any.
_ASKED_BACK = [
    "Unittest.mock.MagicMock()",
    "Unittest.mock.call(1)",
    'ValueError("a")',
    'Try(lambda: ValueError("a").raise_()).except_(ValueError, lambda e: e).run()',
    'Xmlrpc.client.DateTime("20200101T00:00:00")',
    'Xmlrpc.client.Binary(b"a")',
    "Selectors.DefaultSelector().get_map()",
    "Weakref.WeakKeyDictionary()",
    '{"a": 1}.keys()',
]


@pytest.mark.parametrize("left", _ASKED_BACK)
def test_two_that_ask_each_other_back_answer_a_boolean(
    left: str, capsys: pytest.CaptureFixture[str]
) -> None:
    others = ", ".join(_ASKED_BACK)
    Interpreter().run_source(
        f"[{others}].do(lambda x: [{left} == x, {left} != x].do(lambda b: b.repr()))\n"
        f"({left} == Unittest.mock.MagicMock()).repr().print()\n"
        f"(Unittest.mock.MagicMock() != {left}).repr().print()\n"
    )
    assert capsys.readouterr().out == "False\nTrue\n"


@pytest.mark.parametrize("left", _ASKED_BACK)
def test_what_may_equal_anything_equals_one_that_is_asked_back(
    left: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(
        'told = Unittest.mock.MagicMock(**{"__eq__.return_value": True})\n'
        f"x = {left}\n"
        "any_ = Unittest.mock.ANY\n"
        "[x == any_, any_ == x, x == told, told == x, x != any_].repr().print()\n"
    )
    assert capsys.readouterr().out == "[True, True, True, True, False]\n"
