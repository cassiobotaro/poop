import unicodedata

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.unicodedata_ import UCD, Unicodedata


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


def _public(names: object) -> set[str]:
    return {name for name in dir(names) if is_message(name)}


def test_unicodedata_mirrors_every_name_of_the_unicodedata_module() -> None:
    # `unicodedata` has no `__all__`: its public names are the ones it
    # exports. `name` is answered on the class side (see `_UnicodedataMeta`).
    mirrored = {name for name in vars(Unicodedata) if not name.startswith("_")}
    assert mirrored | {"name"} == _public(unicodedata)


def test_ucd_answers_every_function_of_python_s() -> None:
    mirrored = {name for name in vars(UCD) if not name.startswith("_")}
    assert mirrored == _public(unicodedata.ucd_3_2_0)


def test_unicodedata_is_named_unicodedata(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Unicodedata.name().print()", capsys) == "Unicodedata\n"


def test_unicodedata_has_no_instances() -> None:
    assert (
        "TypeError: Unicodedata has no instances — send its functions to the "
        'class, as in Unicodedata.name("é")'
    ) in _refusal("Unicodedata()")


def test_unicodedata_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Unicodedata = 1")


@pytest.mark.parametrize(
    "source",
    ["Unicodedata.UCD()", "Unicodedata.iter_graphemes('a').next().class_()(1)"],
)
def test_ucd_and_segment_have_no_constructor(source: str) -> None:
    assert "has no constructor" in _refusal(source)


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Unicodedata.name("é")', "LATIN SMALL LETTER E WITH ACUTE"),
        ('Unicodedata.name("\\x00", "none")', "none"),
        ('Unicodedata.name("\\x00", None)', "None"),
        ('Unicodedata.lookup("SNOWMAN")', "☃"),
        ('Unicodedata.bidirectional("a")', "L"),
        ('Unicodedata.block("a")', "Basic Latin"),
        ('Unicodedata.category("A")', "Lu"),
        ('Unicodedata.combining("\\u0301")', "230"),
        ('Unicodedata.decimal("7")', "7"),
        ('Unicodedata.decimal("a", -1)', "-1"),
        ('Unicodedata.digit("²")', "2"),
        ('Unicodedata.digit("a", None)', "None"),
        ('Unicodedata.numeric("½")', "0.5"),
        ('Unicodedata.numeric("a", 0)', "0"),
        ('Unicodedata.decomposition("é")', "0065 0301"),
        ('Unicodedata.east_asian_width("あ")', "W"),
        ('Unicodedata.extended_pictographic("☃")', "True"),
        ('Unicodedata.grapheme_cluster_break("\\r")', "CR"),
        ('Unicodedata.indic_conjunct_break("a")', "None"),
        ('Unicodedata.isxidstart("a")', "True"),
        ('Unicodedata.isxidcontinue("-")', "False"),
        ('Unicodedata.mirrored("(")', "1"),
        ('Unicodedata.normalize("NFD", "é").len()', "2"),
        ('Unicodedata.is_normalized("NFC", "é")', "True"),
        ("Unicodedata.unidata_version", unicodedata.unidata_version),
        ("Unicodedata.ucd_3_2_0.unidata_version", "3.2.0"),
        ('Unicodedata.ucd_3_2_0.category("A")', "Lu"),
        ('Unicodedata.ucd_3_2_0.name("é")', "LATIN SMALL LETTER E WITH ACUTE"),
        ('Unicodedata.ucd_3_2_0.lookup("SNOWMAN")', "☃"),
        ('Unicodedata.ucd_3_2_0.bidirectional("a")', "L"),
        ('Unicodedata.ucd_3_2_0.combining("a")', "0"),
        ('Unicodedata.ucd_3_2_0.decimal("7")', "7"),
        ('Unicodedata.ucd_3_2_0.digit("7")', "7"),
        ('Unicodedata.ucd_3_2_0.numeric("7")', "7.0"),
        ('Unicodedata.ucd_3_2_0.decomposition("é")', "0065 0301"),
        ('Unicodedata.ucd_3_2_0.east_asian_width("a")', "Na"),
        ('Unicodedata.ucd_3_2_0.mirrored("a")', "0"),
        ('Unicodedata.ucd_3_2_0.normalize("NFC", "e\\u0301")', "é"),
        ('Unicodedata.ucd_3_2_0.is_normalized("NFD", "é")', "False"),
        ("Unicodedata.ucd_3_2_0.class_name()", "UCD"),
    ],
)
def test_a_function_answers_what_unicodedata_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('list(Unicodedata.iter_graphemes("e\\u0301x"))', "e\u0301 x"),
        ('list(Unicodedata.iter_graphemes("abc", 1))', "b c"),
        ('list(Unicodedata.iter_graphemes("abc", 0, 2))', "a b"),
        ('Unicodedata.iter_graphemes("ab")', "<GraphemeBreakIterator>"),
        ('Unicodedata.iter_graphemes("e\\u0301x").next().repr()', "<Segment 0:2>"),
        ('Unicodedata.iter_graphemes("e\\u0301x").next().start', "0"),
        ('Unicodedata.iter_graphemes("e\\u0301x").next().end', "2"),
        ('Unicodedata.iter_graphemes("ab").next().class_name()', "Segment"),
    ],
)
def test_iter_graphemes_answers_segments(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        ("ValueError", 'Unicodedata.name("\\x00")', "no such name"),
        ("ValueError", 'Unicodedata.decimal("a")', "not a decimal"),
        ("ValueError", 'Unicodedata.ucd_3_2_0.numeric("a")', "not a numeric character"),
        ("ValueError", 'Unicodedata.normalize("X", "a")', "invalid normalization form"),
        ("KeyError", 'Unicodedata.lookup("NOPE")', "undefined character name 'NOPE'"),
    ],
)
def test_a_wrong_value_raises_unicodedata_s_exception(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Unicodedata.category("ab")',
            "#category expects a str of one character, got a str of length 2",
        ),
        ("Unicodedata.block(5)", "#block expects a str of one character, got an int"),
        (
            'Unicodedata.normalize(1, "a")',
            "#normalize expects a normalization form as a str, got an int",
        ),
        ('Unicodedata.lookup(b"A")', "#lookup expects a str, got a bytes"),
        (
            'Unicodedata.iter_graphemes("a", "1")',
            "#iter_graphemes's start must be an int, got a str",
        ),
        (
            'Unicodedata.name("a", 1, 2)',
            "#name takes a character and a default, got 3 arguments",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"
