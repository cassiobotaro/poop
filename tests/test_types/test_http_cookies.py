"""`Http.cookies`: cookie jars and their morsels, as Python's."""

import http.cookies
import re

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.http_cookies import BaseCookie, CookiesModule, Morsel


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def test_cookies_mirrors_every_name_of_http_cookies() -> None:
    mirrored = {name for name in vars(CookiesModule) if is_message(name)}
    assert set(http.cookies.__all__) | {"Morsel"} == mirrored


@pytest.mark.parametrize(
    ("cls", "native", "left_out"),
    [
        (BaseCookie, http.cookies.BaseCookie, {"js_output"}),
        (Morsel, http.cookies.Morsel, {"js_output"}),
    ],
)
def test_a_class_answers_every_method_of_python_s(
    cls: type, native: type, left_out: set[str]
) -> None:
    methods = {n for n in vars(native) if is_message(n) and callable(vars(native)[n])}
    answered = {n for k in cls.__mro__ for n in vars(k)}
    assert methods - left_out <= answered
    assert not left_out & answered


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Http.cookies.SimpleCookie("a=1").at("a").value', "1"),
        ('Http.cookies.SimpleCookie("a=1").at("a").key', "a"),
        ('Http.cookies.SimpleCookie("a=\\"x y\\"").at("a").value', "x y"),
        ('Http.cookies.SimpleCookie("a=\\"x y\\"").at("a").coded_value', '"x y"'),
        ('Http.cookies.SimpleCookie("a=1; b=2").keys().repr()', "['a', 'b']"),
        ('Http.cookies.SimpleCookie("a=1; b=2").len()', "2"),
        ('Http.cookies.SimpleCookie("a=1").includes("a")', "True"),
        ('Http.cookies.SimpleCookie("a=1").get("b", 0)', "0"),
        ('Http.cookies.SimpleCookie("a=1").get("b")', "None"),
        ('Http.cookies.SimpleCookie("a=1").get("a").class_name()', "Morsel"),
        ('Http.cookies.SimpleCookie("a=1").values().len()', "1"),
        ('Http.cookies.SimpleCookie("a=1").items().at(0).at(0)', "a"),
        ('Http.cookies.SimpleCookie("a=1").output()', "Set-Cookie: a=1"),
        (
            'Http.cookies.SimpleCookie("a=1; b=2").output(header="Cookie:", sep="; ")',
            "Cookie: a=1; Cookie: b=2",
        ),
        ('Http.cookies.SimpleCookie("a=1").repr()', "<SimpleCookie: a='1'>"),
        (
            'Http.cookies.SimpleCookie().value_encode("a b").repr()',
            "('a b', '\"a b\"')",
        ),
        (
            'Http.cookies.SimpleCookie().value_decode("\\"a\\"").repr()',
            "('a', '\"a\"')",
        ),
        ("Http.cookies.BaseCookie().value_encode(1).repr()", "('1', '1')"),
        ('Http.cookies.BaseCookie({"a": "1"}).at("a").value', "1"),
        ("Http.cookies.Morsel().key", "None"),
        ('Http.cookies.Morsel().isReservedKey("Path")', "True"),
        ('Http.cookies.Morsel().isReservedKey("x")', "False"),
        ("Http.cookies.Morsel().keys().len()", "10"),
        ('Http.cookies.Morsel().at("path")', ""),
        ('Http.cookies.Morsel().get("x", 1)', "1"),
        ('Http.cookies.Morsel().get("Path")', "None"),
        ('Http.cookies.SimpleCookie("a=1; Path=/x").at("a").get("path")', "/x"),
        ('Http.cookies.Morsel().get("domain", "unset").repr()', "''"),
        ('Http.cookies.Morsel().includes("PATH")', "False"),
        ('Http.cookies.Morsel().includes("path")', "True"),
        ("Http.cookies.Morsel().values().len()", "10"),
        ("Http.cookies.Morsel().items().at(0).at(0)", "expires"),
        ("Http.cookies.Morsel().len()", "10"),
    ],
)
def test_a_message_answers_what_python_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_jar_and_its_morsels_change_as_python_s_do(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
jar = Http.cookies.SimpleCookie()
jar.at_put("session", "abc 123")
jar.at("session").at_put("path", "/")
jar.at("session").at_put("max-age", 60)
jar.at("session").at_put("httponly", True)
jar.output().print()
jar.at("session").OutputString(["path"]).print()
jar.at("session").output(header="Cookie:").print()
jar.load("theme=dark")
jar.keys().repr().print()
m = Http.cookies.Morsel()
m.set("k", "v", "v")
m.update({"domain": "x.org"})
m.OutputString().print()
copy = m.copy()
copy.at_put("domain", "y.org")
m.at("domain").print()
(copy == m).print()
(m.copy() == m).print()
jar.at_put("k", m)
jar.at("k").value.print()
"""
    assert _printed(source, capsys) == (
        'Set-Cookie: session="abc 123"; HttpOnly; Max-Age=60; Path=/\n'
        'session="abc 123"; Path=/\n'
        'Cookie: session="abc 123"; HttpOnly; Max-Age=60; Path=/\n'
        "['session', 'theme']\n"
        "k=v; Domain=x.org\n"
        "x.org\n"
        "False\n"
        "True\n"
        "v\n"
    )


def test_a_bad_cookie_raises_cookie_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
jar = Http.cookies.SimpleCookie()
Try(lambda: jar.at_put("a b", "1")).except_(Http.cookies.CookieError, lambda e: e.message().print()).run()
Try(lambda: Http.cookies.Morsel().at_put("bogus", "1")).except_(Http.cookies.CookieError, lambda e: e.message().print()).run()
Try(lambda: Http.cookies.Morsel().set("path", "1", "1")).except_(Http.cookies.CookieError, lambda e: e.message().print()).run()
Try(lambda: jar.at("missing")).except_(KeyError, lambda e: e.message().print()).run()
Try(lambda: Http.cookies.Morsel().at("bogus")).except_(KeyError, lambda e: e.message().print()).run()
Http.cookies.CookieError.superclass().is_identical(Exception).print()
"""
    assert _printed(source, capsys) == (
        "Illegal key 'a b'\n"
        "Invalid attribute 'bogus'\n"
        "Attempt to set a reserved key 'path'\n"
        "SimpleCookie has no key 'missing'\n"
        "Morsel has no key 'bogus'\n"
        "True\n"
    )


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "Http.cookies.SimpleCookie(1)",
            "#load's rawdata must be a str or a dict, got an int",
        ),
        (
            'Http.cookies.SimpleCookie().at_put("a", 1)',
            "#at_put's value must be a str or a Morsel, got an int",
        ),
        (
            'Http.cookies.SimpleCookie().output(attrs="path")',
            "#output's attrs must be a list of strs or none, got a str",
        ),
        (
            'Http.cookies.Morsel().at_put("path", 1.5)',
            "a Morsel attribute must be a str, an int or a boolean, got a float",
        ),
        (
            "Http.cookies.Morsel().update(1)",
            "#update's values must be a dict, got an int",
        ),
        ("Http.cookies.Morsel().at(1)", "#at's K must be a str, got an int"),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(source: str, refusal: str) -> None:
    with pytest.raises(ExecutionError, match=re.escape(refusal)):
        Interpreter().run_source(source)


def test_a_cookie_in_a_collection_is_shown_as_python_shows_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source('Http.cookies.SimpleCookie("a=1").copy().print()')
    assert capsys.readouterr().out == "{'a': <Morsel: a=1>}\n"
