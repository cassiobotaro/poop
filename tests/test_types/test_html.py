import html
import html.entities
import html.parser

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.html_ import Html


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_html_mirrors_every_function_of_the_html_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Html) if is_message(name)}
    assert mirrored == {*html.__all__, "parser", "entities"}


def test_html_is_named_html(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Html.name().print()", capsys) == "Html\n"


def test_html_has_no_instances() -> None:
    assert (
        "TypeError: Html has no instances — send its functions to the class, "
        'as in Html.escape("<b>")'
    ) in _refusal("Html()")


def test_html_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Html = 1")


@pytest.mark.parametrize(
    ("send", "answer"),
    [
        ("""Html.escape("<a href='x'>&\\"</a>")""", html.escape("<a href='x'>&\"</a>")),
        (
            """Html.escape("<a href='x'>", quote=False)""",
            html.escape("<a href='x'>", quote=False),
        ),
        ('Html.escape("plain")', "plain"),
        (
            'Html.unescape("&lt;b&gt; &amp;amp; &#39; &eacute; &#x263A;")',
            "<b> &amp; ' é ☺",
        ),
        ('Html.unescape(Html.escape("<p>\\"x\\"</p>"))', '<p>"x"</p>'),
    ],
)
def test_a_function_answers_what_html_answers(
    send: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{answer}\n"


@pytest.mark.parametrize("send", ['Html.escape("<")', 'Html.unescape("&lt;")'])
def test_the_answers_are_strs(send: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed(f"{send}.class_name().print()", capsys) == "str\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("Html.escape(5)", "TypeError: #escape expects a str, got an int"),
        ('Html.escape(b"<")', "TypeError: #escape expects a str, got a bytes"),
        (
            'Html.escape("<", quote="yes")',
            "TypeError: #escape's quote must be a bool, got a str",
        ),
        ("Html.unescape(None)", "TypeError: #unescape expects a str, got a NoneType"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)


def test_the_submodules_mirror_html_s() -> None:
    assert {name for name in vars(Html.parser) if is_message(name)} == {"HTMLParser"}
    assert {name for name in vars(Html.entities) if is_message(name)} == set(
        html.entities.__all__
    )


def test_a_parser_answers_every_message_python_does_not_call_internal() -> None:
    internal = {
        # Python's source marks these `Internal`: each reads the text at an index.
        "check_for_whole_start_tag",
        "goahead",
        "parse_bogus_comment",
        "parse_comment",
        "parse_declaration",
        "parse_endtag",
        "parse_html_declaration",
        "parse_marked_section",
        "parse_pi",
        "parse_starttag",
        "updatepos",
    }
    native = {name for name in dir(html.parser.HTMLParser) if is_message(name)}
    answered = {name for name in vars(Html.parser.HTMLParser) if is_message(name)}
    assert native - internal <= answered


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("Html.parser()", "TypeError: Html.parser has no instances"),
        ("Html.entities()", "TypeError: Html.entities has no instances"),
        (
            "Html.parser.HTMLParser().feed(b'a')",
            "TypeError: #feed expects a str, got a bytes",
        ),
    ],
)
def test_the_submodules_refuse_in_poop_s_words(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)


def test_a_parser_that_overrides_nothing_only_reads(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
p = Html.parser.HTMLParser(convert_charrefs=False)
p.feed("<!DOCTYPE html><!--c--><?x><![CDATA[y]]><a>&lt;&#33;b</a><br/>")
p.set_cdata_mode("xmp", escapable=True)
p.cdata_elem.print()
p.clear_cdata_mode()
(p.cdata_elem, p.getpos(), p.get_starttag_text()).print()
"""
    assert _printed(source, capsys) == "xmp\nNone (1, 62) <br/>\n"
