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
