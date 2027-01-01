"""The openers of `Urllib.request`, which `test_python_parity.py` runs beside Python's."""

import http.server
import threading
import urllib.request
lazy import ssl
lazy from collections.abc import Iterator

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.urllib_openers import RequestModule
from tests._servers import server_context

_NAMES = """
R = Urllib.request
request = R.Request("http://a.example/x")
"""

# What hands out Python's own machinery: an expression, digest functions and a
# connection of `ftplib`'s, and the cache `FileHandler` keeps on its class.
_LEFT_OUT = {
    "connect_ftp",
    "get_algorithm_impls",
    "get_entity_digest",
    "names",
    "rx",
}

_CLASSES = [
    name
    for name in urllib.request.__all__
    if isinstance(getattr(urllib.request, name), type) and name != "Request"
]


@pytest.fixture(autouse=True)
def _no_opener_left() -> Iterator[None]:
    yield
    urllib.request.install_opener(None)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_NAMES + source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_NAMES + source)
    return str(exc_info.value)


@pytest.mark.parametrize("name", _CLASSES)
def test_a_class_answers_every_message_of_python_s(name: str) -> None:
    pythons = {n for n in dir(getattr(urllib.request, name)) if is_message(n)}
    mirror = getattr(RequestModule, name)
    assert pythons - _LEFT_OUT <= {n for kind in mirror.__mro__ for n in vars(kind)}


@pytest.mark.parametrize("name", _CLASSES)
def test_a_class_has_the_bases_of_python_s(name: str) -> None:
    for other in _CLASSES:
        assert issubclass(
            getattr(RequestModule, name), getattr(RequestModule, other)
        ) == issubclass(getattr(urllib.request, name), getattr(urllib.request, other))


@pytest.mark.parametrize(
    ("sent", "refusal"),
    [
        ("R.build_opener(3)", "TypeError: #build_opener expects a handler, got an int"),
        (
            "R.OpenerDirector().add_handler(3)",
            "TypeError: #add_handler expects a handler, got an int",
        ),
        (
            "R.install_opener(3)",
            "TypeError: #install_opener expects an OpenerDirector, got an int",
        ),
        (
            "R.build_opener().open(3)",
            "TypeError: #open's fullurl must be a str or a Request, got an int",
        ),
        (
            "R.build_opener().addheaders = 3",
            "TypeError: addheaders must be a list of (name, value) tuples, got an int",
        ),
        (
            "R.ProxyHandler(3)",
            "TypeError: #ProxyHandler's proxies must be a dict of str to str, "
            "got an int",
        ),
        (
            "R.HTTPCookieProcessor(3)",
            "TypeError: #HTTPCookieProcessor's cookiejar must be a CookieJar, "
            "got an int",
        ),
        (
            "R.HTTPBasicAuthHandler(3)",
            "TypeError: #HTTPBasicAuthHandler's password manager must be an "
            "HTTPPasswordMgr, got an int",
        ),
        (
            'R.HTTPPasswordMgr().add_password("r", 3, "u", "p")',
            "TypeError: #add_password's uri must be a str or a collection of str, "
            "got an int",
        ),
        (
            "R.HTTPPasswordMgr().is_suburi(3, 4)",
            "TypeError: #is_suburi's base must be what #reduce_uri answers, got an int",
        ),
        (
            "R.HTTPHandler().do_open(3, request)",
            "TypeError: #do_open's http_class must be a class of connection, "
            "got an int",
        ),
        (
            "R.HTTPHandler().do_request_(request)",
            "AttributeError: HTTPHandler is in no opener",
        ),
        ("R.BaseHandler().parent", "AttributeError"),
        (
            "R.CacheFTPHandler().check_cache()",
            "ValueError: CacheFTPHandler has no connection open",
        ),
        (
            "R.CacheFTPHandler().clear_cache()",
            "ValueError: CacheFTPHandler has no connection open",
        ),
        (
            "R.BaseHandler().add_parent(3)",
            "TypeError: #add_parent expects an OpenerDirector, got an int",
        ),
        (
            "R.HTTPErrorProcessor().http_response(request, 3)",
            "TypeError: #http_response's response must be a response, got an int",
        ),
        (
            "R.HTTPDigestAuthHandler().get_authorization(request, 3)",
            "TypeError: #get_authorization's chal must be a dict, got an int",
        ),
        (
            "R.HTTPHandler().http_open(3)",
            "TypeError: #http_open's req must be a Request, got an int",
        ),
    ],
)
def test_a_refusal(sent: str, refusal: str) -> None:
    assert refusal in _refusal(sent)


def test_what_a_handler_raises_is_the_program_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Closed(ValueError):
    pass


class Shut(R.BaseHandler):
    def __init__(self, why):
        self.why = why

    def foo_open(self, req):
        Closed(self.why).raise_()


Try(lambda: R.build_opener(Shut("late")).open("foo:x")).except_(
    Closed, lambda e: e.message().print()
).run()
"""
    assert _printed(source, capsys) == "late\n"


def test_a_handler_answers_an_object_of_the_program_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Page:
    code = 404
    msg = "Gone"

    def info(self):
        return R.urlopen("data:,x").headers

    def read(self):
        return "page"


class Pages(R.BaseHandler):
    handler_order = 100

    def http_open(self, req):
        return Page()

    def http_error_404(self, req, fp, code, msg, headers):
        (code, msg, headers.get_content_type()).print()
        return fp


R.build_opener(R.ProxyHandler({}), Pages()).open("http://a.example/").read().print()
"""
    assert _printed(source, capsys) == "404 Gone text/plain\npage\n"


def test_a_handler_of_two_bases_answers_both(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Both(R.HTTPCookieProcessor, R.HTTPRedirectHandler):
    max_repeats = 2


both = Both()
(both.cookiejar.len(), both.max_repeats, both.max_redirections).print()
opener = R.build_opener(both, R.ProxyHandler({}))
list(opener.handlers.map(lambda h: h.class_name())).includes("HTTPRedirectHandler").print()
both.parent.is_identical(opener).print()
opener.handle_open.keys().sorted().print()
opener.close()
"""
    assert _printed(source, capsys) == (
        "0 2 10\nFalse\nTrue\ndata file ftp http https unknown\n"
    )


def test_the_settings_of_a_handler(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
proxy = R.ProxyHandler({"http": "http://p.example:1"})
proxy.proxies.print()
digest = R.HTTPDigestAuthHandler(R.HTTPPasswordMgrWithDefaultRealm())
digest.retried = 3
digest.reset_retry_count()
(digest.retried, digest.last_nonce, digest.get_cnonce("n").len()).print()
(digest < proxy, proxy < digest).print()
digest.add_password(None, "a.example", "u", "p")
digest.passwd.find_user_password("any", "a.example").print()
digest.passwd.passwd.len().print()
kept = R.CacheFTPHandler()
kept.setMaxConns(1)
kept.setTimeout(2)
(kept.max_conns, kept.delay).print()
"""
    assert _printed(source, capsys) == (
        "{'http': 'http://p.example:1'}\n0 None 16\nFalse True\nu p\n1\n1 2\n"
    )


class _Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *_args: object) -> None:
        pass


def test_an_opener_uses_the_context_given(capsys: pytest.CaptureFixture[str]) -> None:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Page)
    context: ssl.SSLContext = server_context()
    server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    source = f"""
context = Ssl.create_default_context()
open = lambda handler: R.build_opener(R.ProxyHandler({{}}), handler).open(
    "https://127.0.0.1:{server.server_address[1]}/"
).read()
Try(lambda: open(R.HTTPSHandler())).except_(
    Urllib.error.URLError, lambda e: "refused".print()
).run()
context.check_hostname = False
context.verify_mode = Ssl.CERT_NONE
open(R.HTTPSHandler(context=context)).print()
"""
    try:
        assert _printed(source, capsys) == "refused\nb'ok'\n"
    finally:
        server.shutdown()
        server.server_close()


def test_headers_may_be_an_email_message(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
headers = Email.message.Message()
U = Urllib.request


class Redirect(U.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        headers.class_().name().print()
        return super().redirect_request(req, fp, code, msg, headers, newurl)


new = Redirect().redirect_request(
    U.Request("http://a.example/"), None, 302, "Found", headers, "http://b.example/"
)
new.full_url.print()
error = Urllib.error.HTTPError("http://a.example/", 404, "Gone", headers, None)
error.info().is_identical(headers).print()
"""
    assert _printed(source, capsys) == "Message\nhttp://b.example/\nTrue\n"


def test_a_handler_hands_its_manager_all_add_password_takes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
manager = Urllib.request.HTTPPasswordMgrWithPriorAuth()
handler = Urllib.request.HTTPBasicAuthHandler(manager)
handler.add_password(None, "https://a/", "u", "p", is_authenticated=True)
manager.is_authenticated("https://a/").print()
handler.add_password(None, "https://b/", "u", "p", True)
manager.is_authenticated("https://b/").print()
"""
    assert _printed(source, capsys) == "True\nTrue\n"


def test_a_plain_manager_takes_no_is_authenticated() -> None:
    assert "is_authenticated" in _refusal(
        "Urllib.request.HTTPDigestAuthHandler().add_password("
        '"r", "https://a/", "u", "p", is_authenticated=True)'
    )
