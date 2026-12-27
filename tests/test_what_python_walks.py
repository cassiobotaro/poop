"""What a `for` walks in Python answers the collection protocol in POOP (ADR 341).

Each object is made by both languages, Python asks it with its syntax and POOP
with the message that stands for it, and the two answers have to be the same.
"""

from itertools import product
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from tests._twins import in_poop, in_python

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def _own_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A database is a file, which two tests at once would fight over."""
    monkeypatch.chdir(tmp_path)


_MADE = {
    "parser": 'made = Configparser.ConfigParser()\nmade.read_string("[b]\\nx=1\\n[a]\\n")',
    "section": "made = Configparser.ConfigParser()\n"
    'made.read_string("[b]\\nx=1\\na=2\\n")\nmade = made.{at}',
    "environ": "made = Os.environ",
    "environb": "made = Os.environb",
    "database": 'made = Dbm.open("walked", "n")\nmade.update({"b": "1", "a": "2"})',
    "shelf": 'made = Shelve.open("walked", "n")\nmade.update({"b": 1, "a": 2})',
    "jar": 'made = Http.cookies.SimpleCookie("b=1; a=2")',
    "morsel": "made = Http.cookies.Morsel()",
    "network": 'made = Ipaddress.ip_network("10.0.0.0/30")',
    "message": 'made = Email.message_from_string("B: 1\\nA: 2\\n\\n")',
    "row": 'made = Sqlite3.connect(":memory:")\nmade.row_factory = Sqlite3.Row\n'
    'made = made.execute("select 2 as b, 1 as a").fetchone()',
}

_ASKED = {
    "list({})": "list({})",
    "[*{}]": "[*{}]",
    "[(i, x) for i, x in enumerate({})]": "list({}.enumerate())",
    "[x for x in {}]": "list({}.map(lambda x: x))",
    "next(iter({}))": "{}.iter().next()",
    "sorted({}, key=repr)": "{}.sorted(key=lambda x: x.repr())",
    "len({})": "{}.len()",
    "next(iter({0})) in {0}": "{0}.includes({0}.iter().next())",
}


@pytest.mark.parametrize(
    ("made", "asked"),
    # Python's network has no length to answer.
    [pair for pair in product(_MADE, _ASKED) if pair != ("network", "len({})")],
)
def test_poop_walks_what_python_walks(made: str, asked: str) -> None:
    source = _MADE[made]
    python = source.replace(".{at}", '["b"]') + f"\ngot = repr({asked.format('made')})"
    poop = (
        source.replace("{at}", 'at("b")')
        + f"\ngot = ({_ASKED[asked].format('made')}).repr()"
    )
    assert str(in_poop(poop)["got"]) == in_python(python)["got"]


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def test_the_flags_of_a_context_are_a_mapping(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
c = Decimal.Context()
c.flags.len().print()
c.flags.includes(Decimal.Inexact).print()
c.flags.includes("x").print()
c.flags.get(Decimal.Inexact).print()
c.flags.get("x", 5).print()
c.flags.get("x").print()
c.flags.update({Decimal.Inexact: True})
c.flags.filter(lambda signal: c.flags.at(signal)).do(lambda s: s.name().print())
"""
    assert _printed(source, capsys).split() == [
        "9",
        "True",
        "False",
        "False",
        "5",
        "None",
        "Inexact",
    ]


def test_a_parser_answers_its_sections_as_values(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
c = Configparser.ConfigParser()
c.read_string("[a]\\nx=1")
c.values().map(lambda s: s.name).do(lambda n: n.print())
"""
    assert _printed(source, capsys) == "DEFAULT\na\n"


def test_the_environment_takes_an_update(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("POOP_A", "0")
    monkeypatch.setenv("POOP_B", "0")
    source = """
Os.environ.update({"POOP_A": "1"}, POOP_B="2")
(Os.environ.at("POOP_A"), Os.environ.at("POOP_B")).print()
(Os.environ == Os.environ.copy()).print()
"""
    assert _printed(source, capsys) == "1 2\nTrue\n"
    with pytest.raises(ExecutionError, match="value must be a str, got an int"):
        Interpreter().run_source('Os.environ.update({"POOP_A": 1})')


def test_a_row_and_an_element_are_sliced_and_reversed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
row = Sqlite3.connect(":memory:")
row.row_factory = Sqlite3.Row
row = row.execute("select 1, 2, 'x'").fetchone()
row.slice(1, None).repr().print()
row.reversed().repr().print()
row.includes("x").print()
row.includes(9).print()
e = ElementTree.fromstring("<a><b/><c/><d/></a>")
e.slice(None, None, 2).map(lambda c: c.tag).do(lambda t: t.print())
e.reversed().map(lambda c: c.tag).do(lambda t: t.print())
"""
    assert _printed(source, capsys).split("\n") == [
        "(2, 'x')",
        "('x', 2, 1)",
        "True",
        "False",
        *"bddcb",
        "",
    ]
