"""`Http` and `Http.client`, against a server on loopback."""

import http.client
import http.server
import re
import socket
import threading
lazy from collections.abc import Iterator

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types import mirrors
from poop.types._selectors import is_message
from poop.types.boolean import true
from poop.types.bytes import Bytes
from poop.types.http_client import ClientModule, HTTPConnection
from poop.types.http_errors import client_error
from poop.types.int import Int
from poop.types.none import none
from poop.types.string import Str
from tests._servers import free_port


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/short":
            # Promises ten bytes and sends two: `IncompleteRead`.
            self.send_response(200)
            self.send_header("Content-Length", "10")
            self.end_headers()
            self.wfile.write(b"ab")
            return
        if self.path == "/peer":
            # The client's own address, as the server saw it.
            body = f"{self.client_address[0]}:{self.client_address[1]}".encode()
        else:
            body = (
                f"{self.command} {self.path} {self.headers.get('X-One', '-')}".encode()
            )
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(201, "Made")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args: object) -> None:
        pass


@pytest.fixture(scope="module")
def port() -> Iterator[int]:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server.server_address[1]
    server.shutdown()
    server.server_close()


@pytest.fixture
def silent_port() -> Iterator[int]:
    """A port that accepts and closes at once: `RemoteDisconnected`."""
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()

    def serve() -> None:
        connection, _ = listener.accept()
        connection.recv(1024)
        connection.close()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    yield listener.getsockname()[1]
    thread.join(5)
    listener.close()


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _caught(send: str, kind: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_client_mirrors_every_name_of_http_client() -> None:
    mirrored = {name for name in vars(ClientModule) if is_message(name)}
    assert set(http.client.__all__) <= mirrored


def test_connection_answers_every_method_of_python_s() -> None:
    native = http.client.HTTPConnection
    left_out = {"response_class"}
    methods = {
        n for n in dir(native) if is_message(n) and callable(getattr(native, n))
    } - left_out
    answered = {n for k in ClientModule.HTTPConnection.__mro__ for n in vars(k)}
    assert methods <= answered
    assert not left_out & answered


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Http.name()", "Http"),
        ("Http.client.name()", "Http.client"),
        ("Http.cookies.name()", "Http.cookies"),
        ("Http.HTTPStatus.NOT_FOUND.phrase", "Not Found"),
        ("Http.HTTPMethod.GET.description.class_name()", "str"),
        ("Http.client.HTTP_PORT", "80"),
        ("Http.client.HTTPS_PORT", "443"),
        ("Http.client.responses.at(418)", "I'm a Teapot"),
        ("Http.client.error.is_identical(Http.client.HTTPException)", "True"),
        ('Http.client.HTTPConnection("x.org").host', "x.org"),
        ('Http.client.HTTPConnection("x.org").port', "80"),
        ('Http.client.HTTPConnection("x.org:8080").port', "8080"),
        ('Http.client.HTTPConnection("x.org", 81).port', "81"),
        ('Http.client.HTTPConnection("x.org").timeout', "None"),
        ('Http.client.HTTPConnection("x.org", timeout=2.5).timeout', "2.5"),
        ('Http.client.HTTPConnection("x.org").debuglevel', "0"),
        ('Http.client.HTTPConnection("x.org").default_port', "80"),
        ('Http.client.HTTPSConnection("x.org").port', "443"),
        ('Http.client.HTTPSConnection("x.org").class_name()', "HTTPSConnection"),
        ('Http.client.HTTPConnection("x.org").repr()', "<HTTPConnection x.org:80>"),
        ('Http.client.HTTPConnection("x.org").get_proxy_response_headers()', "None"),
        ('Http.client.HTTPConnection("x.org").close()', "None"),
        (
            'Http.client.HTTPConnection("x.org").set_tunnel("y.org", 8080, {"A": "1"})',
            "None",
        ),
        ('Http.client.HTTPConnection("x.org").set_debuglevel(0)', "None"),
    ],
)
def test_a_message_answers_what_python_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_request_and_its_response(
    port: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
c = Http.client.HTTPConnection("127.0.0.1", {port}, timeout=5)
c.request("GET", "/a?b=1", headers={{"X-One": "1"}})
r = c.getresponse()
r.status.print()
r.reason.print()
r.class_name().print()
r.getheader("Content-Type").print()
r.read().print()
c.request("POST", "/", body="hi")
r = c.getresponse()
r.status.print()
r.reason.print()
r.read().print()
c.request("POST", "/", b"bytes")
c.getresponse().read().print()
c.close()
"""
    assert _printed(source, capsys) == (
        "200\nOK\nHTTPResponse\ntext/plain\nb'GET /a?b=1 1'\n"
        "201\nMade\nb'hi'\nb'bytes'\n"
    )


def test_a_request_sent_a_step_at_a_time(
    port: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
c = Http.client.HTTPConnection("127.0.0.1", {port})
c.connect()
c.putrequest("POST", "/steps")
c.putheader("Content-Length", "4")
c.putheader("X-One", "a", "b")
c.endheaders()
c.send(b"ab")
c.send(b"cd")
c.getresponse().read().print()
c.putrequest("POST", "/", skip_host=True, skip_accept_encoding=True)
c.putheader("Host", "127.0.0.1")
c.putheader("Content-Length", "2")
c.endheaders(b"ok")
c.getresponse().read().print()
c.close()
"""
    assert _printed(source, capsys) == "b'abcd'\nb'ok'\n"


def test_a_failure_raises_http_client_s_class(
    port: int, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _caught(
            f'Http.client.HTTPConnection("127.0.0.1", {port}).getresponse()',
            "Http.client.ResponseNotReady",
            capsys,
        )
        == "Idle\n"
    )
    assert (
        _caught(
            'Http.client.HTTPConnection("x.org:port")',
            "Http.client.InvalidURL",
            capsys,
        )
        == "nonnumeric port: 'port'\n"
    )
    source = f"""
c = Http.client.HTTPConnection("127.0.0.1", {port})
c.request("GET", "/short")
r = c.getresponse()
Try(lambda: r.read()).except_(Http.client.IncompleteRead, lambda e: [e.message().print(), e.partial.print(), e.expected.print()]).run()
"""
    assert _printed(source, capsys) == (
        "IncompleteRead(2 bytes read, 8 more expected)\nb'ab'\n8\n"
    )


def test_a_closed_connection_is_remote_disconnected(
    silent_port: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
c = Http.client.HTTPConnection("127.0.0.1", {silent_port}, timeout=5)
c.request("GET", "/")
Try(lambda: c.getresponse()).except_(Http.client.BadStatusLine, lambda e: e.kind().print()).run()
"""
    assert _printed(source, capsys) == "RemoteDisconnected\n"


def test_a_refused_connection_is_connection_refused(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        free = probe.getsockname()[1]
    assert (
        _caught(
            f'Http.client.HTTPConnection("127.0.0.1", {free}).connect()',
            "OSError",
            capsys,
        )
        != ""
    )


def test_the_mirrors_descend_as_python_s_do(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Http.client.CannotSendRequest.superclass().is_identical(Http.client.ImproperConnectionState).print()
Http.client.RemoteDisconnected.superclass().is_identical(Http.client.BadStatusLine).print()
Http.client.HTTPException.superclass().is_identical(Exception).print()
"""
    assert _printed(source, capsys) == "True\nTrue\nTrue\n"


def test_a_mirror_keeps_python_s_fields() -> None:
    bad = client_error(http.client.BadStatusLine("HTTP/9"))
    assert str(bad) == "HTTP/9"
    unknown = client_error(http.client.UnknownProtocol("HTTP/9"))
    assert str(unknown) == "HTTP/9"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ("Http()", "Http has no instances"),
        ("Http.client()", "Http.client has no instances"),
        ("Http.cookies()", "Http.cookies has no instances"),
        (
            "Http.client.HTTPConnection(1)",
            "#HTTPConnection's host must be a str, got an int",
        ),
        (
            'Http.client.HTTPConnection("x.org", "80")',
            "port",
        ),
        (
            'Http.client.HTTPConnection("x.org", timeout="1")',
            "#HTTPConnection's timeout must be an int, a float or none, got a str",
        ),
        (
            'Http.client.HTTPConnection("x.org", source_address="a")',
            "#HTTPConnection's source_address must be a (str, int) tuple or none, got a str",
        ),
        (
            'Http.client.HTTPConnection("x.org").request("GET", "/", 1)',
            "#request's body must be a str, a bytes or none, got an int",
        ),
        (
            'Http.client.HTTPConnection("x.org").request("GET", "/", headers=1)',
            "#request's headers must be a dict of str to str, bytes or int, got an int",
        ),
        (
            'Http.client.HTTPConnection("x.org").send("a")',
            "#send's data must be a bytes, got a str",
        ),
        (
            'Http.client.HTTPConnection("x.org").endheaders("a")',
            "#endheaders's message_body must be a bytes, got a str",
        ),
        (
            'Http.client.HTTPSConnection("x.org", context=1)',
            "#HTTPSConnection's context must be an SSLContext or none, got an int",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(source: str, refusal: str) -> None:
    with pytest.raises(ExecutionError, match=re.escape(refusal)):
        Interpreter().run_source(source)


def test_a_connection_leaves_from_its_source_address(
    port: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source_port = free_port()
    source = f"""
c = Http.client.HTTPConnection(
    "127.0.0.1", {port}, timeout=5, source_address=("127.0.0.1", {source_port})
)
c.request("GET", "/peer")
c.getresponse().read().decode().print()
c.close()
"""
    assert _printed(source, capsys) == f"127.0.0.1:{source_port}\n"


def test_putheader_takes_a_bytes_name_and_int_values() -> None:
    connection = HTTPConnection(Str("localhost"))
    connection.putrequest(Str("GET"), Str("/"), skip_accept_encoding=true)
    connection.putheader(Str("Content-length"), Int(42))
    connection.putheader(Bytes(b"X-Two"), Bytes(b"a"), Int(5))
    assert connection._native._buffer[2:] == [b"Content-length: 42", b"X-Two: a\r\n\t5"]
    with pytest.raises(mirrors.TypeError, match="value must be a str, a bytes or an"):
        connection.putheader(Str("X"), none)


def test_a_connection_answers_the_sizes_it_was_built_with(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'c = Http.client.HTTPConnection("h", blocksize=5, max_response_headers=7)\n'
        "[c.blocksize, c.max_response_headers].print()\n"
        "c.max_response_headers = None\n"
        "c.max_response_headers.print()\n"
    )
    assert capsys.readouterr().out == "5 7\nNone\n"


def test_parse_headers_reads_a_file_up_to_the_empty_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'f = Io.BytesIO(b"Host: a\\r\\nX-Two: b\\r\\n\\r\\nbody")\n'
        'Http.client.parse_headers(f).get("x-two").print()\n'
        "f.read().print()\n"
    )
    assert capsys.readouterr().out == "b\nb'body'\n"
    with pytest.raises(ExecutionError, match="fp must be a file opened as bytes"):
        Interpreter().run_source('Http.client.parse_headers("Host: a")')
