"""`Urllib.request`, `Urllib.error` and `Urllib.robotparser`, against a server on loopback."""

import http.server
import socket
import threading
import urllib.error
import urllib.request
import urllib.robotparser
lazy from collections.abc import Iterator
lazy from pathlib import Path

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.urllib_request import (
    ErrorModule,
    RequestModule,
    RobotFileParser,
    RobotParserModule,
)

# The opener machinery ADR 139 leaves out: handlers a program would subclass,
# and the opener that chains them.
_LEFT_OUT = {
    "OpenerDirector",
    "BaseHandler",
    "HTTPDefaultErrorHandler",
    "HTTPRedirectHandler",
    "HTTPCookieProcessor",
    "ProxyHandler",
    "HTTPPasswordMgr",
    "HTTPPasswordMgrWithDefaultRealm",
    "HTTPPasswordMgrWithPriorAuth",
    "AbstractBasicAuthHandler",
    "HTTPBasicAuthHandler",
    "ProxyBasicAuthHandler",
    "AbstractDigestAuthHandler",
    "HTTPDigestAuthHandler",
    "ProxyDigestAuthHandler",
    "HTTPHandler",
    "FileHandler",
    "FTPHandler",
    "CacheFTPHandler",
    "DataHandler",
    "UnknownHandler",
    "HTTPErrorProcessor",
    "install_opener",
    "build_opener",
    "HTTPSHandler",
}


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/missing":
            self.send_error(404)
            return
        if self.path == "/short":
            # Promises ten bytes and sends two: `urlretrieve` meets the end first.
            self.send_response(200)
            self.send_header("Content-Length", "10")
            self.end_headers()
            self.wfile.write(b"ab")
            return
        if self.path == "/robots.txt":
            body = b"User-agent: *\nDisallow: /private\nCrawl-delay: 2\nRequest-rate: 3/10\n"
        elif self.path == "/agent":
            body = self.headers.get("User-Agent", "").encode()
        else:
            body = b"hello\nworld\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Set-Cookie", "a=1")
        self.send_header("Set-Cookie", "b=2")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(201)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args: object) -> None:
        pass


@pytest.fixture(scope="module")
def base() -> Iterator[str]:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


@pytest.fixture
def mute_port() -> Iterator[int]:
    """A port that takes connections into its queue and never answers."""
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    yield listener.getsockname()[1]
    listener.close()


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _caught(send: str, kind: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_request_mirrors_urllib_request_but_the_opener_machinery() -> None:
    mirrored = {name for name in vars(RequestModule) if is_message(name)}
    assert mirrored == set(urllib.request.__all__) - _LEFT_OUT


def test_error_mirrors_every_name_of_urllib_error() -> None:
    mirrored = {name for name in vars(ErrorModule) if is_message(name)}
    assert mirrored == set(urllib.error.__all__)


def test_robotparser_mirrors_every_name_of_urllib_robotparser() -> None:
    mirrored = {name for name in vars(RobotParserModule) if is_message(name)}
    assert mirrored == set(urllib.robotparser.__all__)


def test_robot_file_parser_answers_every_method_of_python_s() -> None:
    native = urllib.robotparser.RobotFileParser
    methods = {n for n in vars(native) if is_message(n) and callable(vars(native)[n])}
    assert methods <= {n for n in vars(RobotFileParser) if is_message(n)}


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Urllib.request.name()", "Urllib.request"),
        ("Urllib.error.name()", "Urllib.error"),
        ("Urllib.robotparser.name()", "Urllib.robotparser"),
        ('Urllib.request.urlopen("data:,hi%20there").read()', "b'hi there'"),
        ('Urllib.request.urlopen("data:,hi").class_name()', "addinfourl"),
        (
            'Urllib.request.urlopen("data:text/plain,hi").headers.get_content_type()',
            "text/plain",
        ),
        ('Urllib.request.pathname2url("a b")', "a%20b"),
        ('Urllib.request.url2pathname("a%20b")', "a b"),
        ("Urllib.request.getproxies().class_name()", "dict"),
        ("Urllib.request.urlcleanup()", "None"),
        ('Urllib.request.Request("http://x.org/a?b=1").full_url', "http://x.org/a?b=1"),
        ('Urllib.request.Request("http://x.org/a?b=1").host', "x.org"),
        ('Urllib.request.Request("http://x.org/a?b=1").type', "http"),
        ('Urllib.request.Request("http://x.org/a?b=1").selector', "/a?b=1"),
        ('Urllib.request.Request("http://x.org/").get_method()', "GET"),
        ('Urllib.request.Request("http://x.org/", data=b"x").get_method()', "POST"),
        ('Urllib.request.Request("http://x.org/", method="PUT").method', "PUT"),
        (
            'Urllib.request.Request("http://x.org/", headers={"user-agent": "poop"}).headers.repr()',
            "{'User-agent': 'poop'}",
        ),
        (
            'Urllib.request.Request("http://x.org/", headers={"A": "1"}).has_header("A")',
            "True",
        ),
        ('Urllib.request.Request("http://x.org/").get_header("A", "none")', "none"),
        (
            'Urllib.request.Request("http://x.org/", headers={"A": "1"}).get_header("A")',
            "1",
        ),
        (
            'Urllib.request.Request("http://x.org/a#f").get_full_url()',
            "http://x.org/a#f",
        ),
        (
            'Urllib.request.Request("http://x.org/").repr()',
            "<Request GET http://x.org/>",
        ),
        (
            'Urllib.robotparser.RobotFileParser("http://x.org/robots.txt").url',
            "http://x.org/robots.txt",
        ),
    ],
)
def test_a_message_answers_what_python_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_request_changes_as_python_s_does(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
r = Urllib.request.Request("http://x.org/")
r.add_header("x-one", "1")
r.add_unredirected_header("x-two", "2")
r.header_items().repr().print()
r.remove_header("X-one")
r.has_header("X-one").print()
r.full_url = "http://y.org/b#frag"
r.host.print()
r.data = b"body"
r.data.print()
r.method = "PATCH"
r.get_method().print()
r.set_proxy("proxy:3128", "http")
r.has_proxy().print()
"""
    assert _printed(source, capsys) == (
        "[('X-two', '2'), ('X-one', '1')]\nFalse\ny.org\nb'body'\nPATCH\nTrue\n"
    )


def test_urlopen_reads_a_response(
    base: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
r = Urllib.request.urlopen("{base}/")
r.class_name().print()
r.status.print()
r.reason.print()
r.version.print()
r.length.print()
r.getcode().print()
r.url.print()
r.geturl().print()
r.getheader("content-type").print()
r.getheader("x-none", "absent").print()
r.headers.get_all("Set-Cookie").repr().print()
r.info().get_content_charset().print()
r.isclosed().print()
r.readline().print()
r.read().print()
r.close()
r.closed.print()
"""
    assert _printed(source, capsys) == (
        f"HTTPResponse\n200\nOK\n10\n12\n200\n{base}/\n{base}/\n"
        "text/plain; charset=utf-8\nabsent\n['a=1', 'b=2']\nutf-8\nFalse\n"
        "b'hello\\n'\nb'world\\n'\nTrue\n"
    )


def test_a_response_is_a_context_manager_and_a_collection(
    base: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
With(lambda: Urllib.request.urlopen("{base}/")).do(
    lambda r: r.do(lambda line: line.decode().strip().print())
)
"""
    assert _printed(source, capsys) == "hello\nworld\n"


def test_urlopen_sends_a_request(base: str, capsys: pytest.CaptureFixture[str]) -> None:
    source = f"""
req = Urllib.request.Request("{base}/echo", data=b"ping", method="POST")
r = Urllib.request.urlopen(req, timeout=5)
(r.status, r.read()).print()
Urllib.request.urlopen("{base}/echo", b"pong").read().print()
agent = Urllib.request.Request("{base}/agent", headers={{"User-Agent": "poop"}})
Urllib.request.urlopen(agent).read().print()
"""
    assert _printed(source, capsys) == "201 b'ping'\nb'pong'\nb'poop'\n"


def test_an_http_error_is_also_a_response(
    base: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
Try(lambda: Urllib.request.urlopen("{base}/missing")).except_(
    Urllib.error.HTTPError,
    lambda e: (e.code, e.reason, e.getcode(), e.url == e.geturl(), e.message()).print(),
).run()
Try(lambda: Urllib.request.urlopen("{base}/missing")).except_(
    Urllib.error.URLError, lambda e: e.headers.get("Content-Type").print()
).run()
Try(lambda: Urllib.request.urlopen("{base}/missing")).except_(
    OSError, lambda e: (e.read().len() > 0, e.info().class_name()).print()
).run()
Try(lambda: Urllib.request.urlopen("{base}/missing")).except_(
    Urllib.error.HTTPError, lambda e: e.kind().name().print()
).run()
"""
    assert _printed(source, capsys) == (
        "404 Not Found 404 True HTTP Error 404: Not Found\n"
        "text/html;charset=utf-8\nTrue HTTPMessage\nHTTPError\n"
    )


def test_a_refused_connection_is_a_url_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: Urllib.request.urlopen("http://127.0.0.1:1/")).except_(
    Urllib.error.URLError, lambda e: e.reason.message().print()
).run()
"""
    assert _printed(source, capsys) == "Connection refused\n"


def test_a_program_raises_and_catches_a_url_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: Urllib.error.URLError("down").raise_()).except_(
    Urllib.error.URLError, lambda e: (e.reason, e.message()).print()
).run()
"""
    assert _printed(source, capsys) == "down <urlopen error down>\n"


def test_urlretrieve_writes_a_file(
    base: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "got.txt"
    source = f"""
seen = []
path, headers = Urllib.request.urlretrieve(
    "{base}/", Path("{target}"), lambda n, size, total: seen.append(total)
)
(path == "{target}").print()
headers.get("Content-Length").print()
seen.at(0).print()
Path(path).read_text().print()
"""
    assert _printed(source, capsys) == "True\n12\n12\nhello\nworld\n\n"


def test_a_robot_file_parser_reads_robots_txt(
    base: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
rp = Urllib.robotparser.RobotFileParser()
rp.set_url("{base}/robots.txt")
rp.read()
rp.can_fetch("poop", "{base}/private/a").print()
rp.can_fetch("poop", "{base}/public").print()
rp.crawl_delay("poop").print()
rate = rp.request_rate("poop")
(rate.requests, rate.seconds).print()
rp.site_maps().print()
(rp.mtime() > 0).print()
"""
    assert _printed(source, capsys) == "False\nTrue\n2\n3 10\nNone\nTrue\n"


def test_a_robot_file_parser_parses_lines(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
rp = Urllib.robotparser.RobotFileParser()
rp.parse(["User-agent: *", "Disallow: /x", "Sitemap: http://x.org/s.xml"])
rp.can_fetch("a", "http://x.org/x").print()
rp.site_maps().print()
rp.modified()
rp.request_rate("a").print()
rp.parse("User-agent: *")
"""
    assert _printed(source, capsys) == "False\nhttp://x.org/s.xml\nNone\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            "Urllib.request.urlopen(1)",
            "#urlopen's url must be a str or a Request, got an int",
        ),
        (
            'Urllib.request.urlopen("http://x.org", "a")',
            "#urlopen's data must be a bytes-like object or none, got a str — encode a query first, as in Urllib.parse.urlencode(d).encode()",
        ),
        (
            'Urllib.request.urlopen("http://x.org", None, "a")',
            "#urlopen's timeout must be an int, a float or none, got a str",
        ),
        (
            'Urllib.request.urlopen("http://x.org", context=1)',
            "#urlopen's context must be an SSLContext or none, got an int — "
            "as in Ssl.create_default_context()",
        ),
        ("Urllib.request.Request(1)", "#Request's url must be a str, got an int"),
        (
            'Urllib.request.Request("http://x.org", headers=1)',
            "#Request's headers must be a dict of str to str, bytes or int, got an int",
        ),
        (
            'Urllib.request.Request("http://x.org", method=1)',
            "#Request's method must be a str, got an int",
        ),
        (
            'Urllib.request.Request("http://x.org").add_header(1, "a")',
            "#add_header's key must be a str, got an int",
        ),
        (
            'Urllib.request.urlretrieve("http://x.org", 1)',
            "#urlretrieve's filename must be a str or a Path, got an int",
        ),
        (
            'Urllib.request.urlretrieve("http://x.org", None, 1)',
            "#urlretrieve's reporthook must be a block, got an int",
        ),
        (
            'Urllib.request.urlopen("data:,a").read("x")',
            "#read's amt must be an int, got a str",
        ),
        (
            "Urllib.robotparser.RobotFileParser().parse(1)",
            "#parse expects a str or a list of strs, got an int",
        ),
        (
            "Urllib.robotparser.RobotFileParser().can_fetch(1, 2)",
            "#can_fetch's useragent must be a str, got an int",
        ),
    ],
)
def test_a_wrong_kind_raises_type_error(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(send, "TypeError", capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ('Urllib.request.urlopen("nope")', "unknown url type: 'nope'"),
        ('Urllib.request.Request("nope")', "unknown url type: 'nope'"),
    ],
)
def test_a_bad_value_raises_value_error(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(send, "ValueError", capsys) == f"{sentence}\n"


def test_a_url_without_a_file_scheme_is_a_url_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    send = 'Urllib.request.url2pathname("a", require_scheme=True)'
    assert _caught(send, "Urllib.error.URLError", capsys) == (
        "<urlopen error URL is missing a 'file:' scheme>\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("Urllib.request()", "Urllib.request has no instances"),
        ("Urllib.error()", "Urllib.error has no instances"),
        ("Urllib.robotparser()", "Urllib.robotparser has no instances"),
        ("Urllib.request.urlopen.class_name()", ""),
    ],
)
def test_the_modules_have_no_instances(source: str, sentence: str) -> None:
    if not sentence:
        Interpreter().run_source(source)
        return
    with pytest.raises(ExecutionError, match=sentence):
        Interpreter().run_source(source)


def test_a_response_has_no_constructor(capsys: pytest.CaptureFixture[str]) -> None:
    send = 'Urllib.request.urlopen("data:,hi").class_()()'
    assert _caught(send, "TypeError", capsys) == (
        "addinfourl has no constructor — urlopen answers one, "
        'as in Urllib.request.urlopen("https://example.com")\n'
    )


def test_getheaders_answers_every_header_as_a_pair(
    base: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
r = Urllib.request.urlopen("{base}/")
headers = r.getheaders()
headers.at(0).class_name().print()
list(headers.filter(lambda h: h.at(0) == "Set-Cookie")).repr().print()
list(headers.filter(lambda h: h.at(0) == "Content-Length")).repr().print()
r.close()
"""
    assert _printed(source, capsys) == (
        "tuple\n[('Set-Cookie', 'a=1'), ('Set-Cookie', 'b=2')]\n"
        "[('Content-Length', '12')]\n"
    )


def test_an_http_error_closes_its_body(
    base: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # Closed, the body reads as empty; unclosed, it reads the error page.
    source = f"""
Try(lambda: Urllib.request.urlopen("{base}/missing")).except_(
    Urllib.error.HTTPError, lambda e: (e.close(), e.read()).print()
).run()
"""
    assert _printed(source, capsys) == "None b''\n"


def test_urlretrieve_takes_a_str_filename(
    base: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "plain.txt"
    source = f"""
path, headers = Urllib.request.urlretrieve("{base}/", "{target}")
path.print()
headers.get_content_type().print()
Path(path).read_bytes().print()
"""
    assert _printed(source, capsys) == (f"{target}\ntext/plain\nb'hello\\nworld\\n'\n")


def test_a_short_body_is_content_too_short_error(
    base: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "short.txt"
    source = f"""
Try(lambda: Urllib.request.urlretrieve("{base}/short", "{target}")).except_(
    Urllib.error.ContentTooShortError,
    lambda e: (e.kind().name(), e.message(), e.is_instance(Urllib.error.URLError)).print(),
).run()
"""
    assert _printed(source, capsys) == (
        "ContentTooShortError "
        "<urlopen error retrieval incomplete: got only 2 out of 10 bytes> True\n"
    )


def test_a_server_that_never_answers_times_out(
    mute_port: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
Try(lambda: Urllib.request.urlopen("http://127.0.0.1:{mute_port}/", timeout=0.2)).except_(
    TimeoutError, lambda e: e.print()
).run()
Try(lambda: Urllib.request.urlopen("http://127.0.0.1:{mute_port}/", timeout=0.2)).except_(
    OSError, lambda e: e.kind().name().print()
).run()
"""
    assert _printed(source, capsys) == "TimeoutError: timed out\nTimeoutError\n"


def test_a_reporthook_of_the_wrong_arity_is_type_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    send = 'Urllib.request.urlretrieve("data:,abc", None, lambda n: n)'
    assert _caught(send, "TypeError", capsys) == "block expects 1 argument, got 3\n"
