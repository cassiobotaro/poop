import configparser
import sys
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.configparser_ import Configparser

if TYPE_CHECKING:
    import pathlib

_INI = "[DEFAULT]\\nhost = localhost\\n\\n[db]\\nport = 5432\\nurl = %(host)s:%(port)s\\ndebug = yes\\nratio = 0.5\\n"


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(kind: str, send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f'c = Configparser.ConfigParser()\nc.read_string("{_INI}")\n'
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_configparser_mirrors_every_name_of_configparser_s_all_but_one() -> None:
    mirrored = {name for name in vars(Configparser) if is_message(name)}
    # `Error`, the root of the module's exceptions, is out of `__all__`.
    assert mirrored == set(configparser.__all__) - {"ConverterMapping"} | {"Error"}


def test_configparser_is_named_configparser(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Configparser.name().print()", capsys) == "Configparser\n"


def test_configparser_has_no_instances() -> None:
    assert (
        "TypeError: Configparser has no instances — send its functions to the "
        "class, as in Configparser.ConfigParser()"
    ) in _refusal("Configparser()")


def test_configparser_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Configparser = 1")


def test_the_constants_are_configparser_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Configparser.DEFAULTSECT.print()
Configparser.MAX_INTERPOLATION_DEPTH.print()
Configparser.UNNAMED_SECTION.print()
"""
    assert _printed(source, capsys) == "DEFAULT\n10\n<UNNAMED_SECTION>\n"


def test_a_config_is_read_and_its_values_got(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"""
config = Configparser.ConfigParser()
config.read_string("{_INI}")
config.sections().repr().print()
config.at("db").at("url").print()
config.getint("db", "port").print()
config.getboolean("db", "debug").print()
config.getfloat("db", "ratio").print()
config.get("db", "url", raw=True).print()
config.get("db", "url", vars={{"host": "remote"}}).print()
config.defaults().print()
config.options("db").repr().print()
config.has_section("db").print()
config.has_option("db", "port").print()
config.keys().repr().print()
config.includes("db").print()
config.len().print()
config.print()
"""
    assert _printed(source, capsys) == (
        "['db']\nlocalhost:5432\n5432\nTrue\n0.5\n%(host)s:%(port)s\n"
        "remote:5432\n{'host': 'localhost'}\n"
        "['port', 'url', 'debug', 'ratio', 'host']\nTrue\nTrue\n"
        "['DEFAULT', 'db']\nTrue\n2\n<ConfigParser>\n"
    )


def test_a_fallback_is_answered_as_passed(capsys: pytest.CaptureFixture[str]) -> None:
    source = f"""
config = Configparser.ConfigParser()
config.read_string("{_INI}")
config.get("db", "nope", fallback="x").print()
config.get("db", "nope", fallback=None).print()
config.getint("db", "nope", fallback=0).print()
config.getfloat("nope", "nope", fallback=1.5).print()
config.getboolean("db", "nope", fallback=False).print()
"""
    assert _printed(source, capsys) == "x\nNone\n0\n1.5\nFalse\n"


def test_a_section_is_a_mapping(capsys: pytest.CaptureFixture[str]) -> None:
    source = f"""
config = Configparser.ConfigParser()
config.read_string("{_INI}")
db = config.at("db")
db.print()
db.name.print()
db.parser.is_identical(config).print()
db.get("nope").print()
db.getint("nope", 7).print()
db.getint("port").print()
db.getfloat("ratio").print()
db.getboolean("debug").print()
db.at_put("user", "poop")
db.at("user").print()
db.includes("user").print()
db.keys().repr().print()
db.values().len().print()
db.items().at(0).repr().print()
db.len().print()
"""
    assert _printed(source, capsys) == (
        "<Section: db>\ndb\nTrue\nNone\n7\n5432\n0.5\nTrue\npoop\nTrue\n"
        "['port', 'url', 'debug', 'ratio', 'user', 'host']\n6\n"
        "('port', '5432')\n6\n"
    )


def test_a_config_is_written_and_read_back(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
config = Configparser.ConfigParser(allow_no_value=True)
config.at_put("cache", {"size": "10"})
config.add_section("log")
config.set("cache", "ttl", "60")
config.set("log", "level")
config.items("cache").repr().print()
config.items().map(lambda pair: pair.at(0)).sorted().repr().print()
With(lambda: Path("app.ini").open("w")).do(lambda f: config.write(f))
again = Configparser.ConfigParser(allow_no_value=True)
again.read("app.ini").repr().print()
again.read([Path("app.ini"), "missing.ini"], encoding="utf-8").repr().print()
With(lambda: Path("app.ini").open()).do(lambda f: again.read_file(f, source="app"))
again.get("cache", "ttl").print()
again.remove_option("cache", "ttl").print()
again.remove_section("log").print()
again.remove_section("log").print()
again.sections().repr().print()
"""
    assert _printed(source, capsys) == (
        "[('size', '10'), ('ttl', '60')]\n['DEFAULT', 'cache', 'log']\n"
        "['app.ini']\n['app.ini']\n60\nTrue\nTrue\nFalse\n['cache']\n"
    )


def test_the_settings_are_configparser_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
raw = Configparser.RawConfigParser()
raw.read_dict({"a": {"x": "%(y)s", "n": 5}})
raw.get("a", "x").print()
raw.set("a", "m", 6)
raw.get("a", "m").print()
raw.print()
ext = Configparser.ConfigParser(interpolation=Configparser.ExtendedInterpolation())
ext.read_string("[a]\\nx = 1\\n[b]\\ny = ${a:x}2\\n")
ext.get("b", "y").print()
plain = Configparser.ConfigParser(interpolation=None)
plain.read_string("[a]\\nx = 100%\\n")
plain.get("a", "x").print()
Configparser.ConfigParser(interpolation=Configparser.Interpolation()).print()
case = Configparser.ConfigParser()
case.optionxform = lambda option: option
case.read_string("[a]\\nKey = 1\\n")
case.options("a").repr().print()
case.optionxform("Up").print()
unnamed = Configparser.ConfigParser(allow_unnamed_section=True)
unnamed.read_string("top = 1\\n[a]\\nx = 2\\n")
unnamed.get(Configparser.UNNAMED_SECTION, "top").print()
unnamed.sections().at(0).is_identical(Configparser.UNNAMED_SECTION).print()
bare = Configparser.ConfigParser(allow_no_value=True, delimiters=["="], comment_prefixes=["#"], inline_comment_prefixes=[";"], strict=False, empty_lines_in_values=False, default_section="ALL")
bare.read_string("[a]\\nflag\\nx = 1 ; note\\n")
bare.get("a", "flag").print()
bare.get("a", "x").print()
states = Configparser.ConfigParser(defaults={"x": "sure"})
states.BOOLEAN_STATES = {"sure": True, "nah": False}
states.BOOLEAN_STATES.len().print()
states.read_string("[a]\\n")
states.getboolean("a", "x").print()
"""
    assert _printed(source, capsys) == (
        "%(y)s\n6\n<RawConfigParser>\n12\n100%\n<ConfigParser>\n['Key']\nUp\n"
        "1\nTrue\nNone\n1\n2\nTrue\n"
    )


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        ("Configparser.NoSectionError", 'c.get("b", "x")', "No section: 'b'"),
        (
            "Configparser.NoOptionError",
            'c.get("db", "z")',
            "No option 'z' in section: 'db'",
        ),
        ("Configparser.Error", 'c.options("b")', "No section: 'b'"),
        (
            "ValueError",
            'c.getint("db", "url")',
            "#getint cannot read 'localhost:5432' as an int",
        ),
        (
            "ValueError",
            'c.getfloat("db", "url")',
            "#getfloat cannot read 'localhost:5432' as a float",
        ),
        ("ValueError", 'c.getboolean("db", "port")', "Not a boolean: 5432"),
        (
            "Configparser.DuplicateSectionError",
            'c.add_section("db")',
            "Section 'db' already exists",
        ),
        ("ValueError", 'c.add_section("DEFAULT")', "Invalid section name: 'DEFAULT'"),
        (
            "Configparser.InterpolationMissingOptionError",
            'c.get("db", "url", vars={"port": "%(nope)s"})',
            "Bad value substitution: option 'url' in section 'db' contains an "
            "interpolation key 'nope' which is not a valid option name. "
            "Raw value: '%(host)s:%(port)s'",
        ),
        (
            "ValueError",
            'c.set("db", "bad", "100%")',
            "invalid interpolation syntax in '100%' at position 3",
        ),
        (
            "Configparser.InterpolationSyntaxError",
            '[c.read_string("[z]\\nbad = %x\\n"), c.get("z", "bad")]',
            "'%' must be followed by '%' or '(', found: '%x'",
        ),
        (
            "Configparser.UnnamedSectionDisabledError",
            "c.add_section(Configparser.UNNAMED_SECTION)",
            "Support for UNNAMED_SECTION is disabled.",
        ),
        (
            "TypeError",
            'c.set("db", "x")',
            "#set's value must be a str, got a NoneType",
        ),
        ("KeyError", 'c.at("nope")', "ConfigParser has no key 'nope'"),
        ("KeyError", 'c.at("db").at("nope")', "SectionProxy has no key 'nope'"),
        (
            "Configparser.DuplicateOptionError",
            'c.read_string("[x]\\na = 1\\na = 2\\n")',
            "While reading from '<string>' [line  3]: option 'a' in section 'x' already exists",
        ),
        (
            "Configparser.MissingSectionHeaderError",
            'c.read_string("x = 1")',
            "File contains no section headers.\nfile: '<string>', line: 1\n'x = 1'",
        ),
        (
            "Configparser.NoSectionError",
            'Configparser.NoSectionError("mine").raise_()',
            "No section: 'mine'",
        ),
    ],
)
def test_a_failure_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


def test_a_value_with_no_value_is_not_a_number(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
c = Configparser.ConfigParser(allow_no_value=True)
c.read_string("[a]\\nflag\\n")
Try(lambda: c.getint("a", "flag")).except_(ValueError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == "#getint cannot read None as an int\n"


def test_an_int_too_long_to_read_is_refused_in_int_s_words(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Not a value `getint` could not read as an int: one past the digits an
    # int reads, refused as `int` refuses it.
    limit = sys.get_int_max_str_digits()
    source = f"""
c = Configparser.ConfigParser()
c.read_string("[a]\\nbig = {"1" * (limit + 1)}\\n")
Try(lambda: c.getint("a", "big")).except_(ValueError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == (
        f"int reads at most {limit} decimal digits, got {limit + 1}\n"
    )


def test_the_exceptions_descend_as_in_python(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
[Configparser.NoSectionError, Configparser.DuplicateSectionError, Configparser.DuplicateOptionError,
 Configparser.NoOptionError, Configparser.InterpolationError, Configparser.ParsingError
].map(lambda c: c.is_subclass(Configparser.Error)).sorted().at(0).print()
[Configparser.InterpolationDepthError, Configparser.InterpolationMissingOptionError,
 Configparser.InterpolationSyntaxError].map(lambda c: c.is_subclass(Configparser.InterpolationError)).sorted().at(0).print()
[Configparser.MissingSectionHeaderError, Configparser.MultilineContinuationError
].map(lambda c: c.is_subclass(Configparser.ParsingError)).sorted().at(0).print()
Configparser.Error.is_subclass(Exception).print()
"""
    assert _printed(source, capsys) == "True\nTrue\nTrue\nTrue\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("c.add_section(5)", "#add_section's section must be a str, got an int"),
        ('c.get("db", 5)', "#get's option must be a str, got an int"),
        ('c.set("db", "x", 5)', "#set's value must be a str, got an int"),
        ('c.at("db").at_put("x", 5)', "#at_put's value must be a str, got an int"),
        ("c.at(5)", "#at's key must be a str, got an int"),
        ('c.at_put("x", 5)', "#at_put's value must be a dict, got an int"),
        ('c.get("db", "port", raw="yes")', "#get's raw must be a bool, got a str"),
        ('c.get("db", "port", vars=1)', "#get's vars must be a dict, got an int"),
        ("c.read(5)", "#read's filenames must be a str or a path, got an int"),
        ("c.read_file(5)", "#read_file's f must be a file opened as text, got an int"),
        (
            'With(lambda: Path("a").open("wb")).do(lambda f: c.write(f))',
            "#write's fp must be a file opened as text, got a File",
        ),
        ("c.read_string(5)", "#read_string's string must be a str, got an int"),
        ("c.read_dict(5)", "#read_dict's dictionary must be a dict, got an int"),
        (
            "Configparser.ConfigParser(interpolation=5)",
            "#ConfigParser's interpolation must be an Interpolation, got an int",
        ),
        (
            "Configparser.ConfigParser(delimiters=5)",
            "#ConfigParser expects a collection, got an int",
        ),
        (
            "Configparser.RawConfigParser(strict='yes')",
            "#RawConfigParser's strict must be a bool, got a str",
        ),
        (
            "c.optionxform = 5",
            "#optionxform expects a block over an option's name",
        ),
        (
            "c.BOOLEAN_STATES = {1: 2}",
            "#RawConfigParser's BOOLEAN_STATES must be a dict of strs to bools",
        ),
        (
            "Configparser.SectionProxy()",
            "SectionProxy has no constructor — a parser answers one to #at",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert message in _refusal(
        f'c = Configparser.ConfigParser()\nc.read_string("{_INI}")\n{send}'
    )


def test_an_optionxform_must_answer_a_str() -> None:
    assert "#optionxform's answer must be a str, got an int" in _refusal(
        'c = Configparser.ConfigParser()\nc.optionxform = lambda o: 5\nc.read_string("[a]\\nx = 1\\n")'
    )


def test_a_number_read_from_a_missing_option_names_the_option(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "c = Configparser.ConfigParser()\n"
        'c.read_string("[a]")\n'
        'Try(lambda: c.getfloat("a", "zz")).except_(\n'
        "    Configparser.NoOptionError, lambda e: e.message().print()\n"
        ").run()"
    )
    assert capsys.readouterr().out == "No option 'zz' in section: 'a'\n"


def test_a_programs_raw_parser_reads_values_as_written(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Settings(Configparser.RawConfigParser):\n"
        "    def load(self):\n"
        '        self.read_string("[a]\\nb = 1\\nc = x%(b)s %%\\n")\n'
        "s = Settings()\n"
        "s.load()\n"
        's.get("a", "c").print()\n'
    )
    assert _printed(source, capsys) == "x%(b)s %%\n"


def test_an_override_of_popitem_reaches_pythons(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Settings(Configparser.ConfigParser):\n"
        "    def popitem(self):\n"
        '        "one".print()\n'
        "        return super().popitem()\n"
        "s = Settings()\n"
        's.read_string("[a]\\nb = 1\\n")\n'
        "s.popitem().at(0).print()\n"
        "s.sections().len().print()\n"
    )
    assert _printed(source, capsys) == "one\na\n0\n"
