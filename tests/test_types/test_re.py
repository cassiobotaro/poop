import re

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.re_ import Match, Pattern, Re


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


# `re`'s names that `Re` leaves out: the flag class (the flags are plain ints),
# the undocumented `Scanner`, and three modules `re` imports for itself.
_UNMIRRORED = {"RegexFlag", "Scanner", "copyreg", "enum", "functools"}


def _own(cls: type) -> set[str]:
    return {name for name in vars(cls) if is_message(name)}


def test_re_mirrors_every_documented_name_of_the_re_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    expected = {name for name in dir(re) if is_message(name)} - _UNMIRRORED
    assert _own(Re) == expected


def test_pattern_mirrors_every_documented_name_of_re_pattern() -> None:
    expected = {name for name in dir(re.Pattern) if is_message(name)} - {"scanner"}
    assert _own(Pattern) == expected


def test_match_mirrors_every_documented_name_of_re_match() -> None:
    # `at` is POOP's spelling of `m[g]`; `regs` is undocumented.
    expected = {name for name in dir(re.Match) if is_message(name)} - {"regs"}
    assert _own(Match) == expected | {"at"}


def test_re_is_named_re(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Re.name().print()", capsys) == "Re\n"


def test_re_has_no_instances() -> None:
    assert (
        "TypeError: Re has no instances — send its functions to the class, "
        'as in Re.search("a+", "baa")'
    ) in _refusal("Re()")


def test_re_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Re = 1")


@pytest.mark.parametrize(
    ("name", "flag"),
    [
        ("A", re.ASCII),
        ("ASCII", re.ASCII),
        ("DEBUG", re.DEBUG),
        ("S", re.DOTALL),
        ("DOTALL", re.DOTALL),
        ("I", re.IGNORECASE),
        ("IGNORECASE", re.IGNORECASE),
        ("L", re.LOCALE),
        ("LOCALE", re.LOCALE),
        ("M", re.MULTILINE),
        ("MULTILINE", re.MULTILINE),
        ("NOFLAG", re.NOFLAG),
        ("U", re.UNICODE),
        ("UNICODE", re.UNICODE),
        ("X", re.VERBOSE),
        ("VERBOSE", re.VERBOSE),
    ],
)
def test_a_flag_is_an_int_attribute(
    name: str, flag: re.RegexFlag, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"Re.{name}.print()\nRe.{name}.class_name().print()"
    assert _printed(source, capsys) == f"{flag.value}\nint\n"


def test_flags_combine(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("(Re.I | Re.M).print()", capsys) == "10\n"


def test_a_flag_cannot_be_reassigned() -> None:
    with pytest.raises(ExecutionError):
        Interpreter().run_source("Re.I = 0")


@pytest.mark.parametrize(
    ("source", "out"),
    [
        ('Re.match("A", "abc", Re.I).group()', "a"),
        ('Re.search("a+", "baa").group()', "aa"),
        ('Re.match("a", "b").is_none()', "True"),
        ('Re.prefixmatch("b", "ba").group()', "b"),
        ('Re.fullmatch("a", "ab").is_none()', "True"),
        ('Re.fullmatch("a.", "ab").group()', "ab"),
        ('Re.findall("\\\\d+", "a1b22c333")', "1 22 333"),
        ('Re.findall("(\\\\w)=(\\\\d)", "a=1 b=2")', "('a', '1') ('b', '2')"),
        ('Re.split(",\\\\s*", "a, b,c", maxsplit=1)', "a b,c"),
        ('Re.split("(x)?,", "a,b")', "a None b"),
        ('Re.split("A", "bab", flags=Re.I)', "b b"),
        ('Re.sub("(\\\\w+)@(\\\\w+)", "\\\\2 at \\\\1", "me@home")', "home at me"),
        ('Re.sub("a", "x", "banana", count=1)', "bxnana"),
        ('Re.sub("\\\\d", lambda m: str(int(m.group()) * 2), "a1b2")', "a2b4"),
        ('Re.subn("a", "x", "banana")', "bxnxnx 3"),
        ('Re.subn("a", lambda m: "y", "ab", count=1, flags=Re.I)', "yb 1"),
        ('Re.escape("1+1")', "1\\+1"),
        ('Re.escape(b"a.b")', "b'a\\\\.b'"),
        ('list(Re.finditer("\\\\d", "a1b2").map(lambda m: m.start()))', "1 3"),
        ('Re.finditer("a", "a").class_name()', "callable_iterator"),
        ('Re.search(Re.compile("b+"), "abb").group()', "bb"),
        ('Re.search(b"b", b"ab").group()', "b'b'"),
        ('Re.search(b"b", bytearray(b"ab")).span()', "1 2"),
        ("Re.purge()", "None"),
    ],
)
def test_every_re_function_answers_as_re_does(
    source: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{out}\n"


@pytest.mark.parametrize(
    ("source", "out"),
    [
        ('Re.compile("o+").search("foo").span()', "1 3"),
        ('Re.compile("o").search("foo", 2).start()', "2"),
        ('Re.compile("o").search("foo", 0, 1).is_none()', "True"),
        ('Re.compile("o").match("foo", 1).group()', "o"),
        ('Re.compile("f").prefixmatch("foo").group()', "f"),
        ('Re.compile("fo").fullmatch("foo", endpos=2).group()', "fo"),
        ('Re.compile(",").split("a,b,c", 1)', "a b,c"),
        ('Re.compile("o").findall("foo", 2)', "o"),
        ('list(Re.compile("o").finditer("foo").map(lambda m: m.start()))', "1 2"),
        ('Re.compile("o").sub("0", "foo", 1)', "f0o"),
        ('Re.compile("o").subn(lambda m: "0", "foo")', "f00 2"),
        (
            'Re.compile("(?P<y>\\\\d{4})-(\\\\d\\\\d)").pattern',
            "(?P<y>\\d{4})-(\\d\\d)",
        ),
        ('Re.compile("(a)(b)").groups', "2"),
        ('Re.compile("(?P<y>a)").groupindex.at("y")', "1"),
        ('Re.compile("(?P<y>a)").groupindex.class_name()', "mappingproxy"),
        ('Re.compile("a", Re.I).flags', "34"),
        ('Re.compile("a") == Re.compile("a")', "True"),
        ('Re.compile("a") == Re.compile("a", Re.I)', "False"),
        ('Re.compile("a") == "a"', "False"),
        ('Re.compile("a").hash() == Re.compile("a").hash()', "True"),
        ('Re.compile("a+", Re.I)', "re.compile('a+', re.IGNORECASE)"),
        ('Re.compile("a").class_name()', "Pattern"),
        ('Re.compile("a").is_instance(Re.Pattern)', "True"),
    ],
)
def test_a_pattern_answers_as_re_pattern_does(
    source: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{out}\n"


_M = 'm = Re.match("(?P<k>\\\\w+)=(\\\\w+)(!)?", "a=1;", 0)\n'


@pytest.mark.parametrize(
    ("send", "out"),
    [
        ("m.group()", "a=1"),
        ("m.group(1)", "a"),
        ('m.group("k")', "a"),
        ("m.group(1, 2)", "a 1"),
        ("m.group(3)", "None"),
        ("m.at(2)", "1"),
        ('m.at("k")', "a"),
        ("m.groups()", "a 1 None"),
        ('m.groups("-")', "a 1 -"),
        ("m.groupdict()", "{'k': 'a'}"),
        ('Re.match("(?P<x>a)?", "").groupdict(0)', "{'x': 0}"),
        ("m.start()", "0"),
        ("m.end(2)", "3"),
        ('m.span("k")', "0 1"),
        ('m.expand("\\\\2:\\\\g<k>")', "1:a"),
        ("m.pos", "0"),
        ("m.endpos", "4"),
        ("m.lastindex", "2"),
        ("m.lastgroup", "None"),
        ('Re.match("(?P<k>a)", "a").lastgroup', "k"),
        ('Re.match("a", "a").lastindex', "None"),
        ("m.re.pattern", "(?P<k>\\w+)=(\\w+)(!)?"),
        ("m.string", "a=1;"),
        ("m", "<re.Match object; span=(0, 3), match='a=1'>"),
        ("m.class_name()", "Match"),
        ("m.is_instance(Re.Match)", "True"),
    ],
)
def test_a_match_answers_as_re_match_does(
    send: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{_M}({send}).print()", capsys) == f"{out}\n"


def test_the_searched_string_is_the_one_handed_in(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 's = "xay"\nRe.search("a", s).string.is_identical(s).print()'
    assert _printed(source, capsys) == "True\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "Re.Pattern()",
            "TypeError: Pattern has no constructor — Re.compile answers one",
        ),
        ("Re.Match()", "TypeError: Match has no constructor — Re.search answers one"),
        (
            'Re.search("a", 5)',
            "TypeError: #search's string must be a str or a bytes-like object, "
            "got an int",
        ),
        (
            "Re.compile(5)",
            "TypeError: #compile's pattern must be a str, a bytes or a Pattern, "
            "got an int",
        ),
        (
            'Re.compile("a", "b")',
            "TypeError: #compile's flags must be an int, got a str",
        ),
        (
            "Re.escape(5)",
            "TypeError: #escape's pattern must be a str or a bytes, got an int",
        ),
        (
            'Re.sub("a", 5, "a")',
            "TypeError: #sub's repl must be a str or a bytes, got an int",
        ),
        (
            'Re.match("a", "a").group([1])',
            "TypeError: #group's group must be an int or a str, got a list",
        ),
        (
            'Re.match("a", "a").expand(1)',
            "TypeError: #expand's template must be a str or a bytes, got an int",
        ),
        (
            'Re.compile("(")',
            "PatternError: missing ), unterminated subpattern at position 0",
        ),
        ('Re.match("a", "a").group(3)', "IndexError: no such group"),
        ('Re.match("a", "a").at("x")', "IndexError: no such group"),
        (
            'Re.sub("a", lambda m: 1, "a")',
            "TypeError: #sub's block must answer a str, got an int",
        ),
        (
            'Re.search("a", b"a")',
            "TypeError: cannot use a string pattern on a bytes-like object",
        ),
        (
            'Re.compile("a", Re.L)',
            "ValueError: cannot use LOCALE flag with a str pattern",
        ),
        ('Re.sub("a", lambda m: 1 / 0, "a")', "ZeroDivisionError: division by zero"),
        ('"abc".match("a")', "str does not understand #match"),
    ],
)
def test_refusals(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_a_block_that_answers_none_puts_nothing_in_the_match_s_place(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
known = {"a": "1"}
Re.sub("[a-z]", lambda m: known.get(m.group()), "a-b").print()
Re.subn(b"a", lambda m: None, b"ab").print()
"""
    assert _printed(source, capsys) == "1-\nb'b' 1\n"


def test_split_takes_maxsplit_by_keyword_only() -> None:
    assert "takes 2 positional arguments" in _refusal('Re.split(",", "a,b", 1)')


def test_a_block_s_own_exception_reaches_the_program(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Stop(Exception):\n    pass\n"
        'Try(lambda: Re.sub("a", lambda m: Stop.raise_("x"), "a"))'
        ".except_(Stop, lambda e: e.kind().name()).run().print()"
    )
    assert _printed(source, capsys) == "Stop\n"


@pytest.mark.parametrize("name", ["PatternError", "error"])
def test_an_invalid_pattern_is_caught_as_pattern_error(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'Try(lambda: Re.compile("(")).except_(Re.{name}, '
        "lambda e: e.kind().name()).run().print()"
    )
    assert _printed(source, capsys) == "PatternError\n"


def test_pattern_error_is_an_exception(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Try(lambda: Re.compile("(")).except_(Exception, '
        "lambda e: e.message()).run().print()"
    )
    assert _printed(source, capsys) == (
        "missing ), unterminated subpattern at position 0\n"
    )


def test_pattern_error_is_not_a_global_name() -> None:
    assert "NameError" in _refusal("PatternError.print()")
