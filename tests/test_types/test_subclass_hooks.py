"""An override of a message Python's module sends itself answers there too
(`doc/adr/0303-what-a-subclass-overrides-is-what-its-module-uses.md`)."""

import configparser
import random
from typing import TYPE_CHECKING

import pytest

from poop.interpreter import Interpreter

if TYPE_CHECKING:
    from pathlib import Path


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


_GENERATORS = """
class Half(Random.Random):
    def random(self):
        return 0.5

class Low(Random.Random):
    def getrandbits(self, k, /):
        return 0

class Halved(Random.Random):
    def random(self):
        return super().random() / 2

class Below(Low):
    def random(self):
        return 0.25

class Seeded(Random.Random):
    def seed(self, a=None, version=2):
        ("seed", a).print()
        super().seed(7)

class Normal(Random.Random):
    def normalvariate(self, mu=0.0, sigma=1.0):
        return 0.0

class System(Random.SystemRandom):
    def random(self):
        return 0.5

class Quiet(Random.Random):
    def __init__(self):
        self.made = True
"""


class _Half(random.Random):
    def random(self) -> float:
        return 0.5


class _Low(random.Random):
    def getrandbits(self, k: int, /) -> int:
        return 0


class _Halved(random.Random):
    def random(self) -> float:
        return super().random() / 2


class _Below(_Low):
    def random(self) -> float:
        return 0.25


@pytest.mark.parametrize(
    ("poop", "native"),
    [("Half", _Half), ("Low", _Low), ("Halved", _Halved), ("Below", _Below)],
)
def test_an_override_of_random_draws_every_value(
    poop: str, native: type[random.Random], capsys: pytest.CaptureFixture[str]
) -> None:
    ours = _printed(
        f"""{_GENERATORS}
g = {poop}(3)
g.random().print()
g.uniform(0, 10).print()
g.randint(1, 100).print()
g.choice([1, 2, 3, 4]).print()
g.sample(range(50), 1).repr().print()
g.triangular().print()
xs = [1, 2, 3, 4, 5]
g.shuffle(xs)
xs.repr().print()
""",
        capsys,
    )
    g = native(3)
    print(g.random(), g.uniform(0, 10), g.randint(1, 100), sep="\n")  # noqa: T201
    print(g.choice([1, 2, 3, 4]), g.sample(range(50), 1), sep="\n")  # noqa: T201
    print(g.triangular())  # noqa: T201
    xs = [1, 2, 3, 4, 5]
    g.shuffle(xs)
    print(xs)  # noqa: T201
    assert ours == capsys.readouterr().out


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Seeded(3).random().print()", "seed 3\n0.32383276483316237\n"),
        ("Normal(1).lognormvariate(0, 1).print()", "1.0\n"),
        ("System().uniform(0, 10).print()", "5.0\n"),
        ("(Quiet().random() < 1).print()", "True\n"),
    ],
    ids=["seed", "normalvariate", "system", "an-init-of-its-own"],
)
def test_the_other_overrides_of_a_generator(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{_GENERATORS}\n{source}", capsys) == expected


def test_a_dialect_reads_the_settings_its_class_writes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Semi(Csv.excel):
    delimiter = ";"

class Quoted(Semi):
    quoting = Csv.QUOTE_ALL

list(Csv.reader(["a;b,c"], dialect=Semi)).repr().print()
Semi(delimiter="|").delimiter.print()
out = Io.StringIO()
Csv.writer(out, dialect=Quoted).writerow([1, "x"])
out.getvalue().repr().print()
Csv.register_dialect("semi", Semi)
list(Csv.reader(["a;b"], dialect="semi")).repr().print()
Csv.unregister_dialect("semi")
"""
    assert _printed(source, capsys) == (
        "[['a', 'b,c']]\n|\n'\"1\";\"x\"\\r\\n'\n[['a', 'b']]\n"
    )


def test_a_parser_folds_options_with_its_own_optionxform(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Exact(Configparser.ConfigParser):
    BOOLEAN_STATES = {"sim": True, "não": False}

    def optionxform(self, optionstr):
        return optionstr

c = Exact(defaults={"Base": "1"})
c.read_string("[a]\\nChave = sim\\n")
c.options("a").repr().print()
c.getboolean("a", "Chave").print()
Exact().optionxform("A").print()

class Upper(Configparser.RawConfigParser):
    def optionxform(self, optionstr):
        return super().optionxform(optionstr) + "!"

Upper(defaults={"B": "1"}).defaults().repr().print()
"""
    assert _printed(source, capsys) == "['Chave', 'Base']\nTrue\nA\n{'b!': '1'}\n"
    assert configparser.ConfigParser().optionxform("A") == "a"


def test_a_parser_refuses_boolean_states_of_the_wrong_kind() -> None:
    with pytest.raises(Exception, match="BOOLEAN_STATES must be a dict"):
        Interpreter().run_source(
            "class C(Configparser.ConfigParser):\n    BOOLEAN_STATES = 5\n\nC()"
        )


def test_a_parser_finds_sections_with_its_own_sectcre(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Angled(Configparser.ConfigParser):
    SECTCRE = Re.compile("<(?P<header>[^>]+)>")

c = Angled()
c.read_string("<a>\\nb = 1\\n")
c.sections().repr().print()
plain = Configparser.ConfigParser()
plain.SECTCRE = c.SECTCRE
plain.read_string("<z>\\nb = 1\\n")
plain.sections().repr().print()
Configparser.ConfigParser().SECTCRE.match("[q]").group("header").print()
"""
    assert _printed(source, capsys) == "['a']\n['z']\nq\n"


@pytest.mark.parametrize("value", ["5", "Re.compile(b'a')"])
def test_a_parser_refuses_a_sectcre_of_the_wrong_kind(value: str) -> None:
    with pytest.raises(Exception, match="SECTCRE must be a Pattern of a str"):
        Interpreter().run_source(
            f"class C(Configparser.ConfigParser):\n    SECTCRE = {value}\n\nC()"
        )


def test_a_comparison_of_a_programs_class_is_copied(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    source = f"""
class Compared(Filecmp.dircmp):
    note = "n"

c = Compared("{tmp_path}", "{tmp_path}")
d = Copy.copy(c)
(d.class_().name(), d.left == c.left, Copy.deepcopy(c).right == c.right).repr().print()
"""
    assert _printed(source, capsys) == "('Compared', True, True)\n"


def test_a_partial_of_a_programs_class_shows_its_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Later(Functools.partial):
    note = "n"

Later(int, "3").print()
Functools.partial(int, "3").print()
"""
    assert _printed(source, capsys) == (
        "Later(<class 'int'>, '3')\nfunctools.partial(<class 'int'>, '3')\n"
    )


def test_a_zone_of_a_programs_class_fills_a_template(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Zone(ZoneInfo):
    note = "n"

class Named(ZoneInfo):
    def __str__(self):
        return "mine"

f"{Zone('UTC')} {Named('UTC')}".print()
"{} {!r}".format(Zone("UTC"), Zone("UTC")).print()
"""
    assert _printed(source, capsys) == "UTC mine\nUTC Zone(key='UTC')\n"


def test_a_dict_that_walks_its_own_way_is_copied_by_its_keys(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Sorted(dict):
    def __iter__(self):
        return super().keys().sorted().iter()
    def keys(self):
        return list(self.iter())
d = Sorted(b=1, a=2)
(dict(d), {**d}, {} | d, d | {}, d.copy()).do(lambda copied: copied.print())
Counter(d).keys().print()
class Plain(dict):
    def keys(self):
        return ["other"]
dict(Plain(b=1)).print()
"""
    assert _printed(source, capsys) == (
        "{'a': 2, 'b': 1}\n" * 5 + "dict_keys(['a', 'b'])\n{'b': 1}\n"
    )
