"""`Http.cookiejar`, whose jars `test_python_parity.py` runs beside Python's."""

import http.cookiejar
lazy from pathlib import Path

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.http_cookiejar import CookiejarModule

_NAMES = """
J = Http.cookiejar
request = Urllib.request.Request("http://a.example/x")
cookie = J.Cookie(0, "a", "1", None, False, "a.example", False, False, "/", True, False, None, True, None, None, {})
"""

# The expressions a jar reads its headers with, which no message takes.
_LEFT_OUT = {
    "dots_re",
    "domain_re",
    "magic_re",
    "non_word_re",
    "quote_re",
    "strict_domain_re",
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_NAMES + source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_NAMES + source)
    return str(exc_info.value)


def test_it_mirrors_every_name_of_http_cookiejar() -> None:
    mirrored = {name for name in vars(CookiejarModule) if is_message(name)}
    assert mirrored == set(http.cookiejar.__all__)


@pytest.mark.parametrize(
    "name", [name for name in http.cookiejar.__all__ if name != "LoadError"]
)
def test_a_class_answers_every_message_of_python_s(name: str) -> None:
    pythons = {n for n in dir(getattr(http.cookiejar, name)) if is_message(n)}
    mirror = getattr(CookiejarModule, name)
    assert pythons - _LEFT_OUT <= {n for kind in mirror.__mro__ for n in vars(kind)}


@pytest.mark.parametrize(
    ("sent", "refusal"),
    [
        ("J()", "TypeError: Http.cookiejar has no instances — build one of its jars"),
        (
            "J.CookieJar(3)",
            "TypeError: #CookieJar's policy must be a CookiePolicy, got an int",
        ),
        (
            "J.CookieJar().set_cookie(3)",
            "TypeError: #set_cookie's cookie must be a Cookie, got an int",
        ),
        (
            "J.CookieJar().add_cookie_header(3)",
            "TypeError: #add_cookie_header's request must be a Request, got an int",
        ),
        (
            "J.CookieJar().extract_cookies(3, request)",
            "TypeError: #extract_cookies's response must be a response, got an int",
        ),
        (
            'J.CookieJar().clear("a.example", "/")',
            "KeyError: CookieJar has no cookie of 'a.example//'",
        ),
        (
            'J.CookieJar().clear(None, "/")',
            "ValueError: domain must be given to remove cookies by path",
        ),
        (
            "J.CookiePolicy().set_ok(cookie, request)",
            "NotImplementedError",
        ),
        ("J.CookiePolicy().netscape", "AttributeError"),
        (
            "J.DefaultCookiePolicy().return_ok(cookie, request)",
            "AttributeError: #return_ok asks for the time a jar tells its policy",
        ),
        (
            "J.DefaultCookiePolicy(blocked_domains=3)",
            "TypeError: #DefaultCookiePolicy's domains must be a collection of str, "
            "got an int",
        ),
        (
            'J.DefaultCookiePolicy(netscape="zz")',
            "TypeError: #DefaultCookiePolicy's netscape must be a bool, got a str",
        ),
        (
            'J.Cookie(0, "a", "1", None, True, "a", False, False, "/", True, False, '
            "None, True, None, None, {})",
            "ValueError: if port is None, port_specified must be false",
        ),
        (
            'J.Cookie(0, "a", "1", None, False, "a", False, False, "/", True, False, '
            "None, True, None, None, 3)",
            "TypeError: #Cookie's rest must be a dict, got an int",
        ),
        (
            'cookie.is_expired("zz")',
            "TypeError: #is_expired's now must be a number or none, got a str",
        ),
        ('J.FileCookieJar("zz").save()', "NotImplementedError"),
        (
            'J.FileCookieJar("zz").load()',
            "AttributeError: FileCookieJar knows no format to read",
        ),
        (
            'J.LWPCookieJar("/no/such/jar").load()',
            "FileNotFoundError: No such file or directory: '/no/such/jar'",
        ),
        (
            "J.LWPCookieJar(3)",
            "TypeError: #LWPCookieJar expects a str or a path, got an int",
        ),
    ],
)
def test_a_refusal(sent: str, refusal: str) -> None:
    assert refusal in _refusal(sent)


def test_a_cookie_is_the_same_object_each_time(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
jar = J.CookieJar()
jar.set_cookie(cookie)
jar.find(lambda c: True).is_identical(cookie).print()
cookie.value = None
cookie.print()
cookie.set_nonstandard_attr("SameSite", "Lax")
cookie.get_nonstandard_attr("SameSite").print()
(Copy.copy(cookie).name, Copy.deepcopy(cookie).domain).print()
jar.len().print()
"""
    assert _printed(source, capsys) == (
        "True\n<Cookie a for a.example/>\nLax\na a.example\n1\n"
    )


def test_a_jar_sends_itself_what_the_program_overrides(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Told(J.CookieJar):
    def set_cookie(self, cookie):
        ("set", cookie.name).print()
        super().set_cookie(cookie)


class Held(J.Cookie):
    def is_expired(self, now=None):
        return True


jar = Told()
jar.set_policy(J.DefaultCookiePolicy(strict_ns_domain=0))
jar.set_cookie_if_ok(cookie, request)
held = Held(0, "b", "1", None, False, "a.example", False, False, "/", True, False, None, True, None, None, {})
jar.set_cookie(held)
jar.clear_expired_cookies()
jar.map(lambda c: c.name).do(lambda name: name.print())
"""
    assert _printed(source, capsys) == "set a\nset b\na\n"


def test_what_a_policy_raises_is_the_program_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Refused(ValueError):
    pass


class Strict(J.DefaultCookiePolicy):
    def domain_return_ok(self, domain, request):
        Refused(domain).raise_()


jar = J.CookieJar(Strict())
jar.set_cookie(cookie)
Try(lambda: jar.add_cookie_header(request)).except_(
    Refused, lambda e: e.message().print()
).run()
"""
    assert _printed(source, capsys) == "a.example\n"


def test_a_jar_is_written_to_a_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
jar = J.MozillaCookieJar(Path({str(tmp_path / "jar")!r}))
cookie.expires = 4000000000
cookie.discard = False
jar.set_cookie(cookie)
jar.save()
jar.clear()
jar.load()
jar.do(lambda c: (c.name, c.expires).print())
"""
    assert _printed(source, capsys) == "a 4000000000\n"


def test_a_response_of_the_program_s_answers_an_email_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Response:
    def info(self):
        headers = Email.message.Message()
        headers.at_put("Set-Cookie", "a=1; Path=/")
        headers.at_put("Set-Cookie", "b=2")
        return headers


jar = J.CookieJar()
jar.extract_cookies(Response(), request)
jar.add_cookie_header(request)
request.get_header("Cookie").print()
"""
    assert _printed(source, capsys) == "a=1; b=2\n"
