import http.client
import urllib.parse
from typing import Any
lazy from pathlib import Path

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.bytes import Bytes
from poop.types.http_message import HTTPMessage
from poop.types.int import Int
from poop.types.none import none
from poop.types.string import Str
from poop.types.urllib_ import Parse, Urllib


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(send: str, kind: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_urllib_parse_mirrors_every_name_of_the_module() -> None:
    # A later Python's new function or class fails here rather than going
    # unmirrored.
    mirrored = {name for name in vars(Parse) if is_message(name)}
    assert mirrored == set(urllib.parse.__all__)


@pytest.mark.parametrize(
    ("send", "printed"),
    [("Urllib.name()", "Urllib"), ("Urllib.parse.name()", "Urllib.parse")],
)
def test_the_classes_are_named(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Urllib()",
            "Urllib has no instances — send its modules' functions to them, "
            'as in Urllib.parse.quote("a b")',
        ),
        (
            "Urllib.parse()",
            "Urllib.parse has no instances — send its functions to it, "
            'as in Urllib.parse.quote("a b")',
        ),
    ],
)
def test_neither_class_has_instances(source: str, sentence: str) -> None:
    assert f"TypeError: {sentence}" in _refusal(source)


def test_urllib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Urllib = 1")


_URL = '"https://ana:pw@example.com:8080/a/b;p?q=1&r=2#top"'


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        (
            f"Urllib.parse.urlparse({_URL}).repr()",
            "ParseResult(scheme='https', netloc='ana:pw@example.com:8080', path='/a/b', params='p', query='q=1&r=2', fragment='top')",
        ),
        (f"Urllib.parse.urlparse({_URL}).class_name()", "ParseResult"),
        (f"Urllib.parse.urlparse({_URL}).netloc", "ana:pw@example.com:8080"),
        (f"Urllib.parse.urlparse({_URL}).username", "ana"),
        (f"Urllib.parse.urlparse({_URL}).password", "pw"),
        (f"Urllib.parse.urlparse({_URL}).hostname", "example.com"),
        (f"Urllib.parse.urlparse({_URL}).port", "8080"),
        ('Urllib.parse.urlparse("https://x.org").port', "None"),
        (
            f"Urllib.parse.urlparse({_URL}).geturl()",
            "https://ana:pw@example.com:8080/a/b;p?q=1&r=2#top",
        ),
        (
            f'Urllib.parse.urlparse({_URL}).replace(fragment="").geturl()',
            "https://ana:pw@example.com:8080/a/b;p?q=1&r=2",
        ),
        (f"Urllib.parse.urlparse({_URL}).len()", "6"),
        ('Urllib.parse.urlparse("x.org/a", scheme="https").scheme', "https"),
        ('Urllib.parse.urlparse("/a#b", allow_fragments=False).path', "/a#b"),
        (
            f"Urllib.parse.urlsplit({_URL}).repr()",
            "SplitResult(scheme='https', netloc='ana:pw@example.com:8080', path='/a/b;p', query='q=1&r=2', fragment='top')",
        ),
        (
            'Urllib.parse.urlsplit(b"http://x.org/").repr()',
            "SplitResultBytes(scheme=b'http', netloc=b'x.org', path=b'/', query=b'', fragment=b'')",
        ),
        (
            'Urllib.parse.urlsplit("http://x.org/").encode().class_name()',
            "SplitResultBytes",
        ),
        (
            'Urllib.parse.urlsplit(b"http://x.org/").decode().class_name()',
            "SplitResult",
        ),
        ('Urllib.parse.urlparse(b"http://x.org/").decode("utf-8").hostname', "x.org"),
        (
            'Urllib.parse.urldefrag("https://x.org/a#top").repr()',
            "DefragResult(url='https://x.org/a', fragment='top')",
        ),
        (
            'Urllib.parse.urldefrag("https://x.org/a#top").geturl()',
            "https://x.org/a#top",
        ),
        (
            'Urllib.parse.urlunparse(("https", "x.org", "/a", "", "q=1", ""))',
            "https://x.org/a?q=1",
        ),
        (
            'Urllib.parse.urlunsplit(["https", "x.org", "/p", "q=1", "f"])',
            "https://x.org/p?q=1#f",
        ),
        (
            'Urllib.parse.urlunsplit(Urllib.parse.urlsplit("https://x.org/p"))',
            "https://x.org/p",
        ),
        ('Urllib.parse.urljoin("https://x.org/a/b", "../c")', "https://x.org/c"),
        (
            'Urllib.parse.urljoin("https://x.org/a", "#f", allow_fragments=False)',
            "https://x.org/#f",
        ),
        ('Urllib.parse.urlencode({"q": "poop lang", "n": 1})', "q=poop+lang&n=1"),
        ('Urllib.parse.urlencode([("a", "1"), ("b", "2")])', "a=1&b=2"),
        ('Urllib.parse.urlencode({"a": [1, 2]}, doseq=True)', "a=1&a=2"),
        ('Urllib.parse.urlencode({"p": "a/b"}, safe="/")', "p=a/b"),
        (
            'Urllib.parse.urlencode({"q": "a b"}, quote_via=lambda s, safe, enc, err: Urllib.parse.quote(s, safe, enc, err))',
            "q=a%20b",
        ),
        (
            'Urllib.parse.parse_qs("a=1&a=2&b=3").repr()',
            "{'a': ['1', '2'], 'b': ['3']}",
        ),
        (
            'Urllib.parse.parse_qs("a=&b=1", keep_blank_values=True).repr()',
            "{'a': [''], 'b': ['1']}",
        ),
        (
            'Urllib.parse.parse_qs("a=1;b=2", separator=";").repr()',
            "{'a': ['1'], 'b': ['2']}",
        ),
        ('Urllib.parse.parse_qsl("a=1&b=2").repr()', "[('a', '1'), ('b', '2')]"),
        ('Urllib.parse.quote("a b/c")', "a%20b/c"),
        ('Urllib.parse.quote("a b/c", safe="")', "a%20b%2Fc"),
        ('Urllib.parse.quote(b"\\xff")', "%FF"),
        ('Urllib.parse.quote_plus("a b&c")', "a+b%26c"),
        ('Urllib.parse.quote_from_bytes(b"a b")', "a%20b"),
        ('Urllib.parse.unquote("caf%C3%A9")', "café"),
        ('Urllib.parse.unquote("%E9", encoding="latin-1")', "é"),
        ('Urllib.parse.unquote_plus("a+b%26c")', "a b&c"),
        ('Urllib.parse.unquote_to_bytes("a%20b").repr()', "b'a b'"),
        ("Urllib.parse.ParseResult.name()", "ParseResult"),
        (
            'Urllib.parse.SplitResult("https", "x.org", "/", "", "").geturl()',
            "https://x.org/",
        ),
    ],
)
def test_a_function_answers_what_urllib_parse_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            "Urllib.parse.urlparse(1)",
            "#urlparse's url must be a str or a bytes, got an int",
        ),
        (
            'Urllib.parse.urlparse("a", 1)',
            "#urlparse's scheme must be a str or a bytes, got an int",
        ),
        (
            "Urllib.parse.urlsplit(None)",
            "#urlsplit's url must be a str or a bytes, got a NoneType",
        ),
        (
            'Urllib.parse.urljoin(1, "a")',
            "#urljoin's base must be a str or a bytes, got an int",
        ),
        (
            'Urllib.parse.urljoin("a", 1)',
            "#urljoin's url must be a str or a bytes, got an int",
        ),
        (
            "Urllib.parse.urldefrag(1)",
            "#urldefrag's url must be a str or a bytes, got an int",
        ),
        (
            "Urllib.parse.urlunparse(1)",
            "#urlunparse expects a tuple or a list of a URL's parts, got an int",
        ),
        (
            "Urllib.parse.urlunsplit(1)",
            "#urlunsplit expects a tuple or a list of a URL's parts, got an int",
        ),
        (
            'Urllib.parse.urlencode({"a": 1}, safe=1)',
            "#urlencode's safe must be a str or a bytes, got an int",
        ),
        (
            'Urllib.parse.urlencode({"a": 1}, quote_via=1)',
            "#urlencode's quote_via must be a block, got an int",
        ),
        (
            "Urllib.parse.parse_qs(1)",
            "#parse_qs's qs must be a str or a bytes, got an int",
        ),
        (
            'Urllib.parse.parse_qs("a", encoding=1)',
            "#parse_qs's encoding must be a str, got an int",
        ),
        (
            'Urllib.parse.parse_qsl("a", errors=1)',
            "#parse_qsl's errors must be a str, got an int",
        ),
        (
            'Urllib.parse.parse_qsl("a", separator=1)',
            "#parse_qsl's separator must be a str or a bytes, got an int",
        ),
        (
            "Urllib.parse.quote(1)",
            "#quote's string must be a str or a bytes, got an int",
        ),
        (
            'Urllib.parse.quote_plus("a", safe=1)',
            "#quote_plus's safe must be a str or a bytes, got an int",
        ),
        (
            'Urllib.parse.quote_from_bytes("a")',
            "#quote_from_bytes's bs must be a bytes, got a str",
        ),
        (
            "Urllib.parse.unquote(1)",
            "#unquote's string must be a str or a bytes, got an int",
        ),
        (
            'Urllib.parse.unquote_plus(b"a")',
            "#unquote_plus's string must be a str, got a bytes",
        ),
        (
            "Urllib.parse.unquote_to_bytes(1)",
            "#unquote_to_bytes's string must be a str or a bytes, got an int",
        ),
        (
            'Urllib.parse.urlsplit("a").encode(1)',
            "#encode's encoding must be a str, got an int",
        ),
        (
            'Urllib.parse.urlsplit(b"a").decode(errors=1)',
            "#decode's encoding must be a str, got an int",
        ),
        ('Urllib.parse.urljoin("a", b"b")', "Cannot mix str and non-str arguments"),
    ],
)
def test_a_wrong_kind_raises_type_error(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(send, "TypeError", capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Urllib.parse.urlparse("http://x.org:99999").port',
            "Port out of range 0-65535",
        ),
        ('Urllib.parse.parse_qs("a", strict_parsing=True)', "bad query field: 'a'"),
        (
            'Urllib.parse.parse_qs("a=1&b=2", max_num_fields=1)',
            "Max number of fields exceeded",
        ),
        ('Urllib.parse.urlsplit("http://[x")', "Invalid IPv6 URL"),
    ],
)
def test_a_bad_value_raises_urllib_s_value_error(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(send, "ValueError", capsys) == f"{sentence}\n"


def test_an_http_error_is_built_from_a_response_s_headers() -> None:
    native = http.client.HTTPMessage()
    native["X-One"] = "1"
    mirror: Any = Urllib.error.HTTPError
    error = mirror(
        Str("http://a/"), Int(404), Str("Gone"), HTTPMessage._of(native), none
    )
    assert error.info().get(Str("X-One")) == Str("1")
    assert error.read() == Bytes(b"")


def test_an_http_error_built_from_too_little_is_refused() -> None:
    with pytest.raises(ExecutionError, match="TypeError: .*missing"):
        Interpreter().run_source('Urllib.error.HTTPError("http://a/")')


def test_an_empty_part_of_a_url_is_kept_when_asked(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source("""
P = Urllib.parse
kept = P.urlsplit("http://a/b?", missing_as_none=True)
kept.repr().print()
kept.geturl().print()
kept.replace(path="/c").geturl().print()
P.urlunsplit(kept).print()
P.urlunsplit(kept, keep_empty=False).print()
P.urlunsplit(P.urlsplit("http://a/b?")).print()
P.urlunparse(("http", "a", "/b", None, "", None), keep_empty=True).print()
P.urldefrag("a#", missing_as_none=True).geturl().print()
""")
    assert capsys.readouterr().out == (
        "SplitResult(scheme='http', netloc='a', path='/b', query='', fragment=None)\n"
        "http://a/b?\nhttp://a/c?\nhttp://a/b?\nhttp://a/b\nhttp://a/b\n"
        "http://a/b?\na#\n"
    )


def test_a_url_split_without_its_empty_parts_cannot_keep_them() -> None:
    source = (
        "P = Urllib.parse\nP.urlunsplit(P.urlsplit('http://a/b?'), keep_empty=True)"
    )
    with pytest.raises(ExecutionError, match="ValueError: Cannot distinguish"):
        Interpreter().run_source(source)


def test_a_file_that_is_not_there_is_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "none.txt"
    source = (
        f"Try(lambda: Urllib.request.urlopen({missing.as_uri()!r}))"
        ".except_(Urllib.error.URLError, lambda e: e.filename.print()).run()"
    )
    assert _printed(source, capsys) == f"{missing}\n"


def test_an_http_error_answers_its_parts(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
body = Io.BytesIO(b"gone")
error = Urllib.error.HTTPError("http://a/", 404, "Gone", {"A": "b"}, body)
(error.msg == "Gone").print()
(error.hdrs == {"A": "b"}).print()
error.fp.is_identical(body).print()
error.read().print()
error.msg = "Lost"
error.reason.print()
error.headers = {"C": "d"}
error.hdrs.print()
error.fp = None
error.fp.print()
"""
    assert _printed(source, capsys) == (
        "True\nTrue\nTrue\nb'gone'\nLost\n{'C': 'd'}\nNone\n"
    )


def test_an_http_error_built_without_a_file_reads_nothing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
error = Urllib.error.HTTPError("http://a/", 404, "Gone", None, None)
error.fp.read().print()
error.read().print()
"""
    assert _printed(source, capsys) == "b''\nb''\n"
