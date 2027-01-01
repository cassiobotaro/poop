import locale
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.exceptions import PoopExcMeta
from poop.types.locale_ import Locale

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture(autouse=True)
def _restored() -> Iterator[None]:
    """`setlocale` changes the process's locale; each test leaves it as found."""
    saved = locale.setlocale(locale.LC_ALL)
    yield
    locale.setlocale(locale.LC_ALL, saved)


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


def test_locale_mirrors_every_name_of_locale_s_all() -> None:
    mirrored = {name for name in vars(Locale) if is_message(name)}
    # Python documents these outside `__all__`, the texts `nl_langinfo` is
    # asked for among them, which each system has its own of.
    beside = {"localize", "delocalize", "nl_langinfo"} | {
        name for name in vars(locale) if name.isupper() and name[0] != "_"
    }
    assert mirrored == set(locale.__all__) | beside


def test_locale_is_named_locale(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Locale.name().print()", capsys) == "Locale\n"


def test_locale_has_no_instances() -> None:
    assert (
        "TypeError: Locale has no instances — send its functions to the "
        'class, as in Locale.setlocale(Locale.LC_ALL, "")'
    ) in _refusal("Locale()")


def test_locale_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Locale = 1")


@pytest.mark.parametrize(
    "name",
    [
        "LC_CTYPE",
        "LC_COLLATE",
        "LC_TIME",
        "LC_MONETARY",
        "LC_NUMERIC",
        "LC_ALL",
        "LC_MESSAGES",
        "CHAR_MAX",
    ],
)
def test_a_constant_is_what_locale_holds(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Locale.{name}.print()", capsys) == f"{getattr(locale, name)}\n"


def test_the_locale_is_set_and_read(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Locale.setlocale(Locale.LC_NUMERIC, "C").print()
Locale.setlocale(Locale.LC_NUMERIC).print()
Locale.setlocale(Locale.LC_CTYPE, ("C", "UTF-8")).print()
Locale.setlocale(Locale.LC_CTYPE, (None, None)).class_name().print()
Locale.getlocale(Locale.LC_NUMERIC).repr().print()
Locale.getlocale().class_name().print()
Locale.getdefaultlocale().class_name().print()
Locale.getdefaultlocale(["LANG"]).class_name().print()
Locale.getencoding().class_name().print()
Locale.getpreferredencoding(False).class_name().print()
Locale.getpreferredencoding().class_name().print()
Locale.normalize("pt_BR").print()
Locale.localeconv().at("decimal_point").print()
"""
    assert _printed(source, capsys) == (
        "C\nC\nC.UTF-8\nstr\n(None, None)\ntuple\ntuple\ntuple\nstr\nstr\nstr\n"
        f"{locale.normalize('pt_BR')}\n.\n"
    )


def test_text_and_numbers_follow_the_locale(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Locale.setlocale(Locale.LC_ALL, "C")
(Locale.strcoll("a", "b") < 0).print()
Locale.strxfrm("abc").print()
Locale.str(1234.5).print()
Locale.str(7).print()
Locale.str(Decimal("1.5")).print()
Locale.atof("1.5").print()
Locale.atoi("42").print()
Locale.format_string("%d items", 1234, True).print()
Locale.format_string("%s-%s", ("a", "b")).print()
Locale.format_string("%(n).1f", {"n": 3}, False, False).print()
"""
    assert _printed(source, capsys) == (
        "True\nabc\n1234.5\n7\n1.5\n1.5\n42\n1234 items\na-b\n3.0\n"
    )


def test_locale_s_failures_keep_their_sentences(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught(
        "Locale.Error", 'Locale.setlocale(Locale.LC_ALL, "xx_XX.nope")', capsys
    ) == ("unsupported locale setting\n")
    assert _caught("ValueError", 'Locale.atof("x")', capsys) == (
        "could not convert string to float: 'x'\n"
    )
    assert _caught(
        "ValueError",
        '[Locale.setlocale(Locale.LC_MONETARY, "C"), Locale.currency(5)]',
        capsys,
    ) == ("Currency formatting is not possible using the 'C' locale.\n")


def test_an_overflow_keeps_its_sentence(capsys: pytest.CaptureFixture[str]) -> None:
    assert _caught("OverflowError", 'Locale.format_string("%c", 2 ** 40)', capsys)


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Locale.setlocale("a")', "#setlocale's category must be an int, got a str"),
        (
            "Locale.setlocale(Locale.LC_ALL, 5)",
            "#setlocale's locale must be a str, a (language, encoding) tuple or none, got an int",
        ),
        (
            "Locale.setlocale(Locale.LC_ALL, (1, 2))",
            "#setlocale's locale must be a str, got an int",
        ),
        ('Locale.getlocale("a")', "#getlocale's category must be an int, got a str"),
        (
            "Locale.getdefaultlocale(5)",
            "#getdefaultlocale expects a collection, got an int",
        ),
        (
            "Locale.getdefaultlocale([5])",
            "#getdefaultlocale's envvars must be a str, got an int",
        ),
        (
            "Locale.getpreferredencoding('yes')",
            "#getpreferredencoding's do_setlocale must be a bool, got a str",
        ),
        ("Locale.normalize(5)", "#normalize's localename must be a str, got an int"),
        ('Locale.strcoll(5, "a")', "#strcoll's os1 must be a str, got an int"),
        ("Locale.strxfrm(5)", "#strxfrm's string must be a str, got an int"),
        ('Locale.str("x")', "#str expects a number, got a str"),
        ("Locale.str(True)", "#str expects a number, got a bool"),
        ("Locale.atof(5)", "#atof's string must be a str, got an int"),
        ("Locale.atoi(5)", "#atoi's string must be a str, got an int"),
        ("Locale.format_string(5, 1)", "#format_string's f must be a str, got an int"),
        (
            'Locale.format_string("%s", 1, "yes")',
            "#format_string's grouping must be a bool, got a str",
        ),
        ('Locale.currency("x")', "#currency expects a number, got a str"),
        ("Locale.currency(1, 'yes')", "#currency's symbol must be a bool, got a str"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            'Locale.format_string("%d %d", 1)',
            "TypeError: #format_string's f has more conversions than val has "
            "values: '%d %d'",
        ),
        (
            'Locale.format_string("%(x)s", {"y": 1})',
            "KeyError: #format_string's f names 'x', which val does not hold",
        ),
        (
            'Locale.format_string("%d", "a")',
            "TypeError: format argument: %d requires a real number, not str",
        ),
    ],
)
def test_values_that_do_not_fit_the_format_raise_mirrors(
    source: str, sentence: str
) -> None:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    assert sentence in str(exc_info.value)
    assert isinstance(type(exc_info.value.__cause__), PoopExcMeta)


def test_a_number_is_written_and_read_in_the_locale(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Locale.localize('1234.5').print()\n"
        "Locale.delocalize('1234.5').print()\n"
        "Locale.atof('1.10', Decimal).repr().print()\n"
        "Locale.atof('1.5', func=lambda text: text + '!').print()\n"
        "Locale.nl_langinfo(Locale.RADIXCHAR).print()\n"
    )
    assert _printed(source, capsys) == "1234.5\n1234.5\nDecimal('1.10')\n1.5!\n.\n"


_TAG = """class Tag:
    def __str__(self):
        return "tag"
    def __float__(self):
        return 2.5
"""


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Locale.str(Fraction(3, 2))", "1.5"),
        ("Locale.str(Tag())", "2.5"),
        ('Locale.format_string("%.1f", Fraction(3, 2))', "1.5"),
        ('Locale.format_string("%s", [1])', "[1]"),
        ('Locale.format_string("%s", None)', "None"),
        ('Locale.format_string("%s", Date(2020, 1, 2))', "2020-01-02"),
        ('Locale.format_string("%s %.1f", (Tag(), Tag()))', "tag 2.5"),
        ('Locale.format_string("%(a)s %(b)d%%", {"a": Tag(), "b": 1})', "tag 1%"),
        ('Locale.format_string("%(a)s", ChainMap({"a": 1}))', "1"),
        ('Locale.format_string("%s %s", {"a": 1})', "{'a': 1} {'a': 1}"),
    ],
)
def test_locale_formats_every_value_percent_takes(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{_TAG}{send}.print()", capsys) == f"{printed}\n"


def test_a_dict_where_a_number_is_read_is_named_as_python_names_it() -> None:
    refusal = _refusal('Locale.format_string("%d", {"a": 1})')
    assert "%d requires a real number, not dict" in refusal
