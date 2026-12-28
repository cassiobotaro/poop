"""`HTTPMessage`: the headers a response answers, read from `data:` URLs offline."""

import http.client

import pytest

from poop.interpreter import Interpreter
from poop.types.http_message import HTTPMessage

_HTML = 'Urllib.request.urlopen("data:text/html;charset=latin-1,hi").headers'


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        (f"{_HTML}.keys()", "Content-type Content-length"),
        (f"{_HTML}.values()", "text/html;charset=latin-1 2"),
        (
            f"{_HTML}.items().repr()",
            "[('Content-type', 'text/html;charset=latin-1'), ('Content-length', '2')]",
        ),
        (f"{_HTML}.len()", "2"),
        (f'{_HTML}.includes("Content-type")', "True"),
        (f'{_HTML}.includes("X-Absent")', "False"),
        (f"{_HTML}.get_content_maintype()", "text"),
        (f"{_HTML}.get_content_subtype()", "html"),
        (f"{_HTML}.get_content_charset()", "latin-1"),
        (
            'Urllib.request.urlopen("data:image/png,hi").headers.get_content_charset("none")',
            "none",
        ),
        (
            'Urllib.request.urlopen("data:image/png,hi").headers.get_content_charset()',
            "None",
        ),
        (
            f"{_HTML}.as_string().repr()",
            "'Content-type: text/html;charset=latin-1\\nContent-length: 2\\n\\n'",
        ),
    ],
    ids=[
        "keys",
        "values",
        "items",
        "len",
        "includes",
        "includes-absent",
        "maintype",
        "subtype",
        "charset",
        "charset-failobj",
        "charset-absent",
        "as-string",
    ],
)
def test_headers_answer_what_python_s_answer(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_headers_have_no_constructor(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        f"Try(lambda: {_HTML}.class_()()).except_(TypeError, lambda e: e.print()).run()"
    )
    assert _printed(source, capsys) == (
        "TypeError: HTTPMessage has no constructor — a response answers one, "
        'as in Urllib.request.urlopen("https://example.com").headers\n'
    )


def test_headers_with_none_among_them_are_false() -> None:
    native = http.client.HTTPMessage()
    assert not HTTPMessage._of(native)
    native["A"] = "1"
    assert HTTPMessage._of(native)
