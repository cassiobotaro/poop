"""`Http.server`: a program's handler class answers requests on loopback.

Every request is served by `handle_request` in the program itself: the
server listens when it is built, so the client's request waits in the
socket's queue until the program serves it.
"""

import http.server
import re
lazy from pathlib import Path

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.http_server import (
    BaseHTTPRequestHandler,
    ServerModule,
    SimpleHTTPRequestHandler,
)

_HANDLER = """
class Echo(Http.server.BaseHTTPRequestHandler):
    server_version = "Poop/1"
    protocol_version = "HTTP/1.0"

    def do_GET(self):
        body = (self.command + " " + self.path + " " + self.headers.get("X-One", "-")).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", body.len())
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        data = self.rfile.read(int(self.headers.at("Content-Length")))
        self.send_response(201, "Made")
        self.send_header("Content-Length", data.len())
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        ("log " + args.repr()).print()

server = Http.server.HTTPServer(("127.0.0.1", 0), Echo)
conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)

serve = lambda method, path, body=None: (
    conn.request(method, path, body, {"X-One": "1"}),
    server.handle_request(),
    conn.getresponse(),
).at(2)
"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def test_server_mirrors_http_server() -> None:
    mirrored = {name for name in vars(ServerModule) if is_message(name)}
    assert mirrored == set(http.server.__all__)


def test_the_handler_answers_every_method_a_program_sends_python_s() -> None:
    for native, ours in (
        (http.server.BaseHTTPRequestHandler, BaseHTTPRequestHandler),
        (http.server.SimpleHTTPRequestHandler, SimpleHTTPRequestHandler),
    ):
        methods = {
            n for n in vars(native) if is_message(n) and callable(vars(native)[n])
        } - {"MessageClass"}
        assert methods <= set(vars(ours))
        # Each is one a program may override, and the server then calls its own.
        assert {n for n in methods if not n.startswith("do_")} <= set(ours._sent)


def test_a_program_s_handler_answers_a_request(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _HANDLER
        + """
r = serve("GET", "/a?b=1")
r.status.print()
r.getheader("Server").split(" ").at(0).print()
r.read().print()
r = serve("POST", "/", b"echo")
r.status.print()
r.reason.print()
r.read().print()
"""
    )
    out = _printed(source, capsys)
    assert re.sub(r"log .*\n", "", out) == (
        "200\nPoop/1\nb'GET /a?b=1 1'\n201\nMade\nb'echo'\n"
    )
    assert re.findall(r"log (.*)\n", out) == [
        "('GET /a?b=1 HTTP/1.1', '200', '-')",
        "('POST / HTTP/1.1', '201', '-')",
    ]


def test_a_method_the_handler_lacks_answers_501(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _HANDLER + 'serve("PUT", "/").status.print()\n'
    assert _printed(source, capsys).splitlines()[-1] == "501"


def test_the_handler_reads_the_request_as_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Look(Http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.requestline.print()
        self.request_version.print()
        self.client_address.at(0).print()
        self.close_connection.print()
        self.close_connection = True
        self.address_string().print()
        self.version_string().split(" ").at(0).split("/").at(0).print()
        self.date_time_string(0).print()
        (self.log_date_time_string().len() > 0).print()
        self.handle_expect_100().print()
        self.send_response_only(204)
        self.flush_headers()

    def log_message(self, fmt, *args):
        pass

server = Http.server.ThreadingHTTPServer(("127.0.0.1", 0), Look)
server.server_address.at(0).print()
server.server_name.class_name().print()
server.timeout.print()
server.timeout = 5
server.timeout.print()
(server.fileno() > 0).print()
conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
conn.request("GET", "/x")
server.handle_request()
conn.getresponse().status.print()
server.server_close()
"""
    assert _printed(source, capsys) == (
        "127.0.0.1\nstr\nNone\n5\nTrue\n"
        "GET /x HTTP/1.1\nHTTP/1.1\n127.0.0.1\nTrue\n127.0.0.1\nBaseHTTP\n"
        "Thu, 01 Jan 1970 00:00:00 GMT\nTrue\n"
        "True\n204\n"
    )


def test_send_error_and_the_logs(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Gone(Http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.log_request(410, 0)
        self.log_error("%s", "gone")
        self.send_error(410, "Gone away", "Moved on")

    def log_message(self, fmt, *args):
        args.repr().print()

    def version_string(self):
        return "Mine"

server = Http.server.HTTPServer(("127.0.0.1", 0), Gone)
conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
conn.request("GET", "/")
server.handle_request()
r = conn.getresponse()
r.status.print()
r.reason.print()
r.getheader("Server").print()
r.read().includes(b"Moved on").print()
server.server_close()
"""
    assert _printed(source, capsys) == (
        "('GET / HTTP/1.1', '410', '0')\n('gone',)\n(410, 'Gone away')\n"
        "('GET / HTTP/1.1', '410', '-')\n410\nGone away\nMine\nTrue\n"
    )


def test_the_default_logs_reach_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Quiet(Http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.log_message("%s %d", "seen", 1)
        self.send_response(200)
        self.end_headers()

server = Http.server.HTTPServer(("127.0.0.1", 0), Quiet)
with_conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
with_conn.request("GET", "/")
server.handle_request()
with_conn.getresponse().status.print()
server.server_close()
"""
    Interpreter().run_source(source)
    captured = capsys.readouterr()
    assert captured.out == "200\n"
    assert "seen 1" in captured.err


def test_a_simple_handler_serves_a_directory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.txt").write_text("file body\n")
    source = f"""
class Files(Http.server.SimpleHTTPRequestHandler):
    directory = {str(tmp_path)!r}

    def log_message(self, fmt, *args):
        pass

server = Http.server.HTTPServer(("127.0.0.1", 0), Files)
conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
conn.request("GET", "/a.txt")
server.handle_request()
r = conn.getresponse()
r.status.print()
r.getheader("Content-Type").print()
r.read().print()
conn.request("HEAD", "/a.txt")
server.handle_request()
conn.getresponse().getheader("Content-Length").print()
With(lambda: server).do(lambda s: s.server_name.class_name().print())
"""
    assert _printed(source, capsys) == "200\ntext/plain\nb'file body\\n'\n10\nstr\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ("Http.server()", "Http.server has no instances"),
        (
            "Http.server.BaseHTTPRequestHandler()",
            "BaseHTTPRequestHandler has no constructor",
        ),
        (
            'Http.server.HTTPServer("x", Http.server.BaseHTTPRequestHandler)',
            "#HTTPServer's server_address must be a (str, int) tuple, got a str",
        ),
        (
            'Http.server.HTTPServer(("127.0.0.1", 0), 1)',
            "#HTTPServer's RequestHandlerClass must be a subclass of "
            "BaseRequestHandler, got an int",
        ),
        (
            'Http.server.HTTPServer(("127.0.0.1", 0), Http.server.BaseHTTPRequestHandler, False).serve_forever("a")',
            "#serve_forever's poll_interval must be an int or a float, got a str",
        ),
        (
            's = Http.server.HTTPServer(("127.0.0.1", 0), Http.server.BaseHTTPRequestHandler, False)\n'
            's.timeout = "a"',
            "#timeout must be an int, a float or none, got a str",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(source: str, refusal: str) -> None:
    with pytest.raises(ExecutionError, match=re.escape(refusal)):
        Interpreter().run_source(source)


@pytest.mark.parametrize(
    "server",
    [
        'Http.server.HTTPServer(("127.0.0.1", 0), Http.server.BaseHTTPRequestHandler)',
        'Http.server.ThreadingHTTPServer(("127.0.0.1", 0), Http.server.BaseHTTPRequestHandler)',
        'Socketserver.TCPServer(("127.0.0.1", 0), Socketserver.BaseRequestHandler)',
        'Socketserver.ThreadingTCPServer(("127.0.0.1", 0), Socketserver.BaseRequestHandler)',
        'Socketserver.ThreadingUDPServer(("127.0.0.1", 0), Socketserver.BaseRequestHandler)',
        'Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0), logRequests=False)',
    ],
)
def test_shutdown_stops_serve_forever_on_another_thread(
    server: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # Sent before the loop has started, too: Python's loop then stops at once.
    source = (
        f"server = {server}\n"
        "loop = Threading.Thread(target=lambda: server.serve_forever(0.01))\n"
        "loop.start()\n"
        "server.shutdown().print()\n"
        "loop.join(5)\n"
        "loop.is_alive().print()\n"
        "server.server_close()\n"
    )
    assert _printed(source, capsys) == "None\nFalse\n"


def test_a_threading_server_answers_requests_made_at_once(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Hello(Http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, fmt, *args):
        pass

server = Http.server.ThreadingHTTPServer(("127.0.0.1", 0), Hello)
loop = Threading.Thread(target=lambda: server.serve_forever(0.01))
loop.start()
answers = Queue.Queue()

class Asker(Threading.Thread):
    def run(self):
        conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        conn.request("GET", "/")
        answers.put(conn.getresponse().read())
        conn.close()

askers = [Asker(), Asker(), Asker(), Asker()]
askers.do(lambda a: a.start())
askers.do(lambda a: a.join())
server.shutdown()
loop.join(5)
server.server_close()
answers.qsize().print()
answers.get().print()
loop.is_alive().print()
"""
    assert _printed(source, capsys) == "4\nb'ok'\nFalse\n"


def test_a_wrong_header_value_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Bad(Http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        Try(lambda: self.send_header("A", 1.5)).except_(TypeError, lambda e: e.message().print()).run()
        self.send_response(200)
        self.end_headers()

    def log_message(self, fmt, *args):
        pass

server = Http.server.HTTPServer(("127.0.0.1", 0), Bad)
conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
conn.request("GET", "/")
server.handle_request()
conn.getresponse().status.print()
server.server_close()
"""
    assert _printed(source, capsys) == (
        "#send_header's value must be a str or an int, got a float\n200\n"
    )


def test_a_bound_port_raises_os_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
a = Http.server.HTTPServer(("127.0.0.1", 0), Http.server.BaseHTTPRequestHandler)
Try(lambda: Http.server.HTTPServer(a.server_address, Http.server.BaseHTTPRequestHandler)).except_(OSError, lambda e: e.kind().print()).run()
a.repr().startswith("<HTTPServer 127.0.0.1:").print()
a.shutdown_ready = None
"""
    out = _printed(
        source.replace("a.shutdown_ready = None\n", "a.server_close()\n"), capsys
    )
    assert out.splitlines()[-1] == "True"


def test_a_simple_handler_maps_a_path_and_guesses_its_type(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
class Look(Http.server.SimpleHTTPRequestHandler):
    directory = {str(tmp_path)!r}

    def do_GET(self):
        self.translate_path("/sub/a.txt?q=1").print()
        self.guess_type("page.html").print()
        self.guess_type("data.json").print()
        self.send_response(204)
        self.end_headers()

    def log_message(self, fmt, *args):
        pass

server = Http.server.HTTPServer(("127.0.0.1", 0), Look)
conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
conn.request("GET", "/")
server.handle_request()
conn.getresponse().status.print()
server.server_close()
"""
    assert _printed(source, capsys) == (
        f"{tmp_path}/sub/a.txt\ntext/html\napplication/json\n204\n"
    )


def test_a_server_built_unbound_binds_and_listens_when_told(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Ok(Http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, fmt, *args):
        pass

server = Http.server.HTTPServer(("127.0.0.1", 0), Ok, False)
server.server_bind().print()
server.server_activate().print()
conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
conn.request("GET", "/")
server.handle_request()
conn.getresponse().read().print()
server.server_close()
"""
    assert _printed(source, capsys) == "None\nNone\nb'ok'\n"


def test_binding_a_port_in_use_later_raises_os_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
a = Http.server.HTTPServer(("127.0.0.1", 0), Http.server.BaseHTTPRequestHandler)
b = Http.server.HTTPServer(a.server_address, Http.server.BaseHTTPRequestHandler, False)
Try(lambda: b.server_bind()).except_(OSError, lambda e: e.kind().name().print()).run()
b.server_close()
a.server_close()
"""
    assert _printed(source, capsys) == "OSError\n"


def test_a_file_handler_s_every_step_may_be_overridden(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.txt").write_text("body")
    source = f"""
class Files(Http.server.SimpleHTTPRequestHandler):
    directory = {str(tmp_path)!r}

    def handle(self):
        super().handle()

    def handle_one_request(self):
        super().handle_one_request()

    def parse_request(self):
        parsed = super().parse_request()
        self.path = self.path.replace("old", "a")
        self.command = self.command
        self.close_connection = self.close_connection
        self.request_version = self.request_version
        self.requestline = "asked " + self.path
        return parsed

    def do_GET(self):
        super().do_GET()

    def do_HEAD(self):
        super().do_HEAD()

    def send_head(self):
        return super().send_head()

    def list_directory(self, path):
        "listing".print()
        return super().list_directory(path)

    def copyfile(self, source, outputfile):
        "copying".print()
        super().copyfile(source, outputfile)

    def send_response(self, code, message=None):
        code.print()
        super().send_response(code, message)

    def log_message(self, fmt, *args):
        self.requestline.print()

server = Http.server.HTTPServer(("127.0.0.1", 0), Files)
conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
ask = lambda method, path: (
    conn.request(method, path), server.handle_request(), conn.getresponse().read()
).at(2)
ask("GET", "/old.txt").print()
ask("HEAD", "/old.txt").print()
ask("GET", "/").includes(b"a.txt").print()
ask("GET", "/none").includes(b"404").print()
server.server_close()
"""
    assert _printed(source, capsys) == (
        "200\nasked /a.txt\ncopying\nb'body'\n"
        "200\nasked /a.txt\nb''\n"
        "listing\n200\nasked /\ncopying\nTrue\n"
        "asked /none\n404\nasked /none\nTrue\n"
    )


def test_a_request_that_never_comes_is_logged_as_a_timeout(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Slow(Http.server.BaseHTTPRequestHandler):
    timeout = 0.01

    def log_error(self, fmt, *args):
        (fmt, args.at(0).class_().name()).print()

server = Http.server.HTTPServer(("127.0.0.1", 0), Slow)
client = Socket.create_connection(("127.0.0.1", server.server_port))
server.handle_request()
client.close()
server.server_close()
"""
    assert _printed(source, capsys) == "Request timed out: %r TimeoutError\n"


@pytest.mark.parametrize(
    ("step", "refusal"),
    [
        ("self.path = 5", "#path must be a str, got an int"),
        (
            "self.copyfile(1, self.wfile)",
            "#copyfile's source must be a file, got an int",
        ),
    ],
)
def test_a_handler_s_wrong_step_is_refused(
    step: str, refusal: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
class Wrong(Http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        Try(lambda: self.step()).except_(TypeError, lambda e: e.message().print()).run()

    def step(self):
        {step}

server = Http.server.HTTPServer(("127.0.0.1", 0), Wrong)
conn = Http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
conn.request("GET", "/")
server.handle_request()
server.server_close()
"""
    assert _printed(source, capsys) == refusal + "\n"


def test_a_handlers_responses_word_each_code(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Plain(Http.server.BaseHTTPRequestHandler):\n"
        "    def log_message(self, *args):\n"
        "        None\n"
        "class Gone(Plain):\n"
        "    def do_GET(self):\n"
        "        self.responses.at(404).at(0).print()\n"
        "        self.send_error(404)\n"
        "class Fishing(Gone):\n"
        '    responses = {404: ("Gone Fishing", "Back at noon")}\n'
        "class Main:\n"
        "    def ask(self, server):\n"
        "        client = Socket.create_connection(server.server_address)\n"
        '        client.sendall(b"GET / HTTP/1.0\\r\\n\\r\\n")\n'
        "        server.handle_request()\n"
        "        client.recv(26).print()\n"
        "        client.close()\n"
        "[Gone, Fishing].do(lambda kind: With(\n"
        '    lambda: Http.server.HTTPServer(("127.0.0.1", 0), kind)\n'
        ").do(lambda server: Main().ask(server)))\n"
    )
    Interpreter().run_source(source)
    assert capsys.readouterr().out == (
        "Not Found\nb'HTTP/1.0 404 Not Found\\r\\nSe'\n"
        "Gone Fishing\nb'HTTP/1.0 404 Gone Fishing\\r'\n"
    )


def test_a_file_handler_sends_the_extra_headers_of_its_class(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.txt").write_text("hi")
    source = (
        "class Files(Http.server.SimpleHTTPRequestHandler):\n"
        f"    directory = {str(tmp_path)!r}\n"
        '    extra_response_headers = [("X-Kind", "file")]\n'
        "    def log_message(self, *args):\n"
        "        None\n"
        "    def send_header(self, keyword, value):\n"
        "        super().send_header(keyword, value)\n"
        "class Main:\n"
        "    def ask(self, server):\n"
        "        client = Socket.create_connection(server.server_address)\n"
        '        client.sendall(b"GET /a.txt HTTP/1.0\\r\\n\\r\\n")\n'
        "        server.handle_request()\n"
        '        client.recv(1000).includes(b"X-Kind: file\\r\\n").print()\n'
        "        client.close()\n"
        'With(lambda: Http.server.HTTPServer(("127.0.0.1", 0), Files)).do(\n'
        "    lambda server: Main().ask(server)\n"
        ")\n"
    )
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "True\n"
