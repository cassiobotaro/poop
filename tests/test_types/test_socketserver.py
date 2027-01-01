import os
import socket
import socketserver
import threading
import time
from typing import TYPE_CHECKING, Any, Self

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.socketserver_ import Socketserver
from tests._servers import free_port

if TYPE_CHECKING:
    from pathlib import Path

# The mixin Python composes the threading servers from, which are mirrored
# already composed (ADR 175). The forking servers and `ForkingMixIn` are
# mirrored (ADR 224).
_LEFT_OUT = {"ThreadingMixIn"}

_ECHO = """
class Echo(Socketserver.StreamRequestHandler):
    def handle(self):
        line = self.rfile.readline()
        self.wfile.write(line.upper())
        self.client_address.at(0).print()
        self.server.print()
        self.connection.getpeername().at(0).print()
"""


class Client:
    """Sends `payload` to a server the program is about to start, in a thread."""

    def __init__(self, address: Any, payload: bytes, *, kind: int) -> None:
        self.reply = b""
        self._thread = threading.Thread(
            target=self._run, args=(address, payload, kind), daemon=True
        )

    def _run(self, address: Any, payload: bytes, kind: int) -> None:
        family = socket.AF_UNIX if isinstance(address, str) else socket.AF_INET
        for _ in range(200):
            try:
                with socket.socket(family, kind) as sock:
                    sock.settimeout(5)
                    sock.connect(address)
                    sock.sendall(payload)
                    self.reply = sock.recv(1024)
                    return
            except OSError:
                time.sleep(0.02)

    def __enter__(self) -> Self:
        self._thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._thread.join(5)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_socketserver_mirrors_socketserver_s_all_but_threading_mixin() -> None:
    mirrored = {name for name in vars(Socketserver) if is_message(name)}
    assert mirrored == set(socketserver.__all__) - _LEFT_OUT


def test_socketserver_is_named_socketserver(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Socketserver.name().print()", capsys) == "Socketserver\n"


def test_socketserver_has_no_instances() -> None:
    assert (
        "TypeError: Socketserver has no instances — subclass its handler, "
        "as in class Echo(Socketserver.StreamRequestHandler)"
    ) in _refusal("Socketserver()")


def test_socketserver_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Socketserver = 1")


def test_a_tcp_server_answers_through_the_program_s_handler(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = _ECHO + (
        f'server = Socketserver.TCPServer(("127.0.0.1", {port}), Echo)\n'
        "server.handle_request()\n"
        "server.server_address.at(1).print()\n"
        "server.fileno().is_instance(int).print()\n"
        "server.server_close()\n"
    )
    with Client(("127.0.0.1", port), b"hello\n", kind=socket.SOCK_STREAM) as client:
        printed = _printed(source, capsys)
    assert client.reply == b"HELLO\n"
    assert printed == (
        f"127.0.0.1\n<TCPServer 127.0.0.1:{port}>\n127.0.0.1\n{port}\nTrue\n"
    )


def test_a_base_handler_answers_on_its_request(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = (
        "class Shout(Socketserver.BaseRequestHandler):\n"
        "    def setup(self):\n"
        '        "setup".print()\n'
        "    def handle(self):\n"
        "        self.request.sendall(self.request.recv(1024).upper())\n"
        "        self.request.getsockname().at(1).is_instance(int).print()\n"
        "        self.request.send(b'!').print()\n"
        "    def finish(self):\n"
        '        "finish".print()\n'
        "class Server(Socketserver.ThreadingTCPServer):\n"
        "    allow_reuse_address = True\n"
        "    request_queue_size = 5\n"
        f'With(lambda: Server(("127.0.0.1", {port}), Shout)).do(lambda s: s.handle_request())\n'
    )
    with Client(("127.0.0.1", port), b"hi", kind=socket.SOCK_STREAM) as client:
        printed = _printed(source, capsys)
    assert client.reply.startswith(b"HI")
    assert set(printed.split()) == {"setup", "True", "1", "finish"}


def test_a_threading_server_serves_on_a_thread_until_shut_down(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = (
        "served = Queue.Queue()\n"
        "class Up(Socketserver.StreamRequestHandler):\n"
        "    def handle(self):\n"
        "        self.wfile.write(self.rfile.readline().upper())\n"
        "        served.put(Threading.current_thread().name)\n"
        f'server = Socketserver.ThreadingTCPServer(("127.0.0.1", {port}), Up)\n'
        "loop = Threading.Thread(target=lambda: server.serve_forever(0.01), name='loop')\n"
        "loop.start()\n"
        "(served.get(timeout=10) != 'loop').print()\n"
        "server.shutdown()\n"
        "loop.join(5)\n"
        "loop.is_alive().print()\n"
        "server.server_close()\n"
    )
    with Client(("127.0.0.1", port), b"hi\n", kind=socket.SOCK_STREAM) as client:
        printed = _printed(source, capsys)
    assert client.reply == b"HI\n"
    assert printed == "True\nFalse\n"


def test_a_udp_server_answers_a_datagram(capsys: pytest.CaptureFixture[str]) -> None:
    port = free_port()
    source = (
        "class Reverse(Socketserver.DatagramRequestHandler):\n"
        "    def handle(self):\n"
        "        self.wfile.write(self.rfile.read().upper())\n"
        "        self.packet.print()\n"
        "        self.socket.print()\n"
        f'server = Socketserver.UDPServer(("127.0.0.1", {port}), Reverse)\n'
        "server.timeout = 5\n"
        "server.timeout.print()\n"
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    with Client(("127.0.0.1", port), b"abc", kind=socket.SOCK_DGRAM) as client:
        printed = _printed(source, capsys)
    assert client.reply == b"ABC"
    assert printed.startswith("5\nb'abc'\n<socket.socket fd=")


# A synchronous server: a threaded one closes the shared UDP socket in
# `server_close` before its handler thread has answered, as in Python.
def test_a_datagram_request_is_its_data_and_socket() -> None:
    port = free_port()
    source = (
        "class Raw(Socketserver.BaseRequestHandler):\n"
        "    def handle(self):\n"
        "        data, sock = self.request\n"
        "        sock.sendto(data + b'!', self.client_address)\n"
        f'server = Socketserver.UDPServer(("127.0.0.1", {port}), Raw)\n'
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    with Client(("127.0.0.1", port), b"abc", kind=socket.SOCK_DGRAM) as client:
        Interpreter().run_source(source)
    assert client.reply == b"abc!"


@pytest.mark.parametrize("server", ["UnixStreamServer", "ThreadingUnixStreamServer"])
def test_a_unix_server_answers_on_its_path(
    server: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "echo.sock")
    source = _ECHO.replace("self.client_address.at(0).print()", "") + (
        f"server = Socketserver.{server}(Path({path!r}), Echo)\n"
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    with Client(path, b"unix\n", kind=socket.SOCK_STREAM) as client:
        printed = _printed(source, capsys)
    assert client.reply == b"UNIX\n"
    assert printed.startswith(f"<{server} {path}>\n")


def test_a_unix_datagram_server_binds_its_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "dgram.sock")
    source = (
        "class Noop(Socketserver.DatagramRequestHandler):\n"
        "    def handle(self):\n"
        "        1\n"
        f"first = Socketserver.UnixDatagramServer({path!r}, Noop)\n"
        f"second = Socketserver.ThreadingUnixDatagramServer({path!r} + '2', Noop)\n"
        "[first.server_address, second.server_address].print()\n"
        "first.server_close()\n"
        "second.server_close()\n"
    )
    assert _printed(source, capsys) == f"{path} {path}2\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        (
            'Socketserver.TCPServer(("127.0.0.1", 0), 5)',
            "#TCPServer's RequestHandlerClass must be a subclass of "
            "BaseRequestHandler, got an int",
        ),
        (
            "Socketserver.TCPServer(5, Socketserver.BaseRequestHandler)",
            "#TCPServer's server_address must be a (str, int) tuple, got an int",
        ),
        (
            "Socketserver.UnixStreamServer(5, Socketserver.BaseRequestHandler)",
            "#UnixStreamServer's server_address must be a str or a bytes, got an int",
        ),
        (
            'Socketserver.BaseServer(("127.0.0.1", 0), Socketserver.BaseRequestHandler)',
            "BaseServer has no constructor — build one of its subclasses",
        ),
        (
            "Socketserver.StreamRequestHandler()",
            "StreamRequestHandler has no constructor — a server builds one per request",
        ),
        (
            'Socketserver.TCPServer(("127.0.0.1", 0), Socketserver.BaseRequestHandler)'
            '.serve_forever("x")',
            "#serve_forever's poll_interval must be an int or a float, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert message in _refusal(send)


def test_a_server_s_timeout_refuses_a_wrong_kind() -> None:
    assert "#timeout must be an int, a float or none, got a str" in _refusal(
        'server = Socketserver.TCPServer(("127.0.0.1", 0), Socketserver.BaseRequestHandler)\n'
        'server.timeout = "x"\n'
    )


def test_a_server_binds_later_and_shuts_down(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'server = Socketserver.TCPServer(("127.0.0.1", 0), '
        "Socketserver.BaseRequestHandler, False)\n"
        "server.server_bind().print()\n"
        "server.server_activate().print()\n"
        "server.shutdown\n"
        "server.server_close().print()\n"
    )
    assert _printed(source, capsys) == "None\nNone\nNone\n"


def test_an_address_in_use_is_an_os_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'first = Socketserver.TCPServer(("127.0.0.1", 0), Socketserver.BaseRequestHandler)\n'
        "Try(lambda: Socketserver.TCPServer(first.server_address, "
        "Socketserver.BaseRequestHandler)).except_(OSError, "
        "lambda e: e.kind().name().print()).run()\n"
    )
    assert _printed(source, capsys) == "OSError\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("self.request.recv('x')", "#recv's bufsize must be an int"),
        ("self.request.sendall('x')", "#sendall's data must be a bytes, got a str"),
        (
            "self.request.sendto(b'x', 5)",
            "#sendto's address must be a (str, int) tuple",
        ),
    ],
)
def test_a_socket_refuses_a_wrong_kind(
    send: str, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    port = free_port()
    source = (
        "class Bad(Socketserver.BaseRequestHandler):\n"
        "    def handle(self):\n"
        f"        Try(lambda: {send}).except_(TypeError, lambda e: e.message().print()).run()\n"
        f'server = Socketserver.TCPServer(("127.0.0.1", {port}), Bad)\n'
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    with Client(("127.0.0.1", port), b"x", kind=socket.SOCK_STREAM):
        printed = _printed(source, capsys)
    assert message in printed


# The handler runs in a child the server forks, so what it prints is lost to
# `capsys`; the reply is what the test reads. The server reaps the child in
# `server_close`, as `block_on_close` asks.
_SHOUT = """
class Shout(Socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(self.rfile.readline().upper() + str(Os.getpid()).encode())
"""


# The client is a thread of this process, which a fork copies, as Python warns.
_FORK_WITH_A_THREAD = pytest.mark.filterwarnings(
    "ignore:This process .* is multi-threaded:DeprecationWarning"
)


@_FORK_WITH_A_THREAD
@pytest.mark.parametrize(
    "server",
    [
        "Socketserver.ForkingTCPServer",
        "Forking",
    ],
)
def test_a_forking_server_handles_a_request_in_a_child(
    server: str, capsys: pytest.CaptureFixture[str]
) -> None:
    port = free_port()
    source = _SHOUT + (
        "class Forking(Socketserver.ForkingMixIn, Socketserver.TCPServer):\n"
        "    max_children = 2\n"
        f'server = {server}(("127.0.0.1", {port}), Shout)\n'
        "server.handle_request()\n"
        "server.server_close()\n"
        "server.is_instance(Socketserver.ForkingMixIn).print()\n"
        "server.is_instance(Socketserver.TCPServer).print()\n"
    )
    with Client(("127.0.0.1", port), b"fork\n", kind=socket.SOCK_STREAM) as client:
        printed = _printed(source, capsys)
    line, _, child = client.reply.partition(b"\n")
    assert line == b"FORK"
    assert int(child) != os.getpid()
    assert printed == "True\nTrue\n"


@_FORK_WITH_A_THREAD
def test_a_forking_udp_server_answers_a_datagram(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = (
        "class Upper(Socketserver.DatagramRequestHandler):\n"
        "    def handle(self):\n"
        "        self.wfile.write(self.rfile.read().upper())\n"
        f'server = Socketserver.ForkingUDPServer(("127.0.0.1", {port}), Upper)\n'
        "server.handle_request()\n"
        "server.server_close()\n"
        "server.print()\n"
    )
    with Client(("127.0.0.1", port), b"abc", kind=socket.SOCK_DGRAM) as client:
        printed = _printed(source, capsys)
    assert client.reply == b"ABC"
    assert printed == f"<ForkingUDPServer 127.0.0.1:{port}>\n"


@_FORK_WITH_A_THREAD
def test_the_forking_unix_servers_bind_their_paths(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "fork.sock")
    source = _SHOUT + (
        f"server = Socketserver.ForkingUnixStreamServer({path!r}, Shout)\n"
        "server.handle_request()\n"
        "server.server_close()\n"
        "class Noop(Socketserver.DatagramRequestHandler):\n"
        "    def handle(self):\n"
        "        1\n"
        f"dgram = Socketserver.ForkingUnixDatagramServer({path!r} + '2', Noop)\n"
        "dgram.server_address.print()\n"
        "dgram.server_close()\n"
    )
    with Client(path, b"unix\n", kind=socket.SOCK_STREAM) as client:
        printed = _printed(source, capsys)
    assert client.reply.startswith(b"UNIX\n")
    assert printed == f"{path}2\n"


# --- a server's hooks, which the native server sends to the program's (ADR 240) ---


def test_a_server_s_overridden_hooks_are_the_ones_called(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = (
        "class Echo(Socketserver.StreamRequestHandler):\n"
        "    def handle(self):\n"
        "        self.wfile.write(self.rfile.readline().upper())\n"
        "class Picky(Socketserver.TCPServer):\n"
        "    def server_bind(self):\n"
        '        "binding".print()\n'
        "        super().server_bind()\n"
        "    def verify_request(self, request, client_address):\n"
        "        request.getsockname().at(0).print()\n"
        "        client_address.at(0).print()\n"
        "        return super().verify_request(request, client_address)\n"
        "    def process_request(self, request, client_address):\n"
        '        "processing".print()\n'
        "        super().process_request(request, client_address)\n"
        "    def close_request(self, request):\n"
        '        "closing".print()\n'
        "        super().close_request(request)\n"
        f'server = Picky(("127.0.0.1", {port}), Echo)\n'
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    with Client(("127.0.0.1", port), b"hi\n", kind=socket.SOCK_STREAM) as client:
        printed = _printed(source, capsys)
    assert client.reply == b"HI\n"
    assert printed == "binding\n127.0.0.1\n127.0.0.1\nprocessing\nclosing\n"


def test_a_refused_request_is_never_handled(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = (
        "class Said(Socketserver.BaseRequestHandler):\n"
        "    def handle(self):\n"
        '        "handled".print()\n'
        "class Closed(Socketserver.TCPServer):\n"
        "    def verify_request(self, request, client_address):\n"
        '        "refused".print()\n'
        "        return False\n"
        f'server = Closed(("127.0.0.1", {port}), Said)\n'
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    with Client(("127.0.0.1", port), b"hi\n", kind=socket.SOCK_STREAM) as client:
        printed = _printed(source, capsys)
    assert client.reply == b""
    assert printed == "refused\n"


def test_a_handler_s_error_reaches_the_server_s_handle_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = (
        "class Boom(Socketserver.BaseRequestHandler):\n"
        "    def handle(self):\n"
        "        1 / 0\n"
        "class Loud(Socketserver.TCPServer):\n"
        "    def handle_error(self, request, client_address):\n"
        '        "handled".print()\n'
        "        client_address.at(0).print()\n"
        f'server = Loud(("127.0.0.1", {port}), Boom)\n'
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    with Client(("127.0.0.1", port), b"hi\n", kind=socket.SOCK_STREAM):
        printed = _printed(source, capsys)
    assert printed == "handled\n127.0.0.1\n"


def test_a_handler_s_error_is_printed_with_the_program_s_frames(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = (
        "class Boom(Socketserver.BaseRequestHandler):\n"
        "    def handle(self):\n"
        "        1 / 0\n"
        f'server = Socketserver.TCPServer(("127.0.0.1", {port}), Boom)\n'
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    with Client(("127.0.0.1", port), b"hi\n", kind=socket.SOCK_STREAM):
        Interpreter().run_source(source, "boom.poop.py")
    rule = "-" * 40
    lines = capsys.readouterr().err.splitlines()
    assert lines[0] == lines[-1] == rule
    assert lines[1].startswith(
        "Exception occurred during processing of request from ('127.0.0.1', "
    )
    assert lines[2:-1] == [
        "Traceback (most recent call last):",
        '  File "boom.poop.py", line 3, in handle',
        "    1 / 0",
        "    ~~^~~",
        "ZeroDivisionError: division by zero",
    ]


def test_a_server_s_timeout_reaches_its_handle_timeout(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Waiting(Socketserver.TCPServer):\n"
        "    timeout = 0.01\n"
        "    def handle_timeout(self):\n"
        '        "timed out".print()\n'
        "        super().handle_timeout()\n"
        'server = Waiting(("127.0.0.1", 0), Socketserver.BaseRequestHandler)\n'
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    assert _printed(source, capsys) == "timed out\n"


def test_a_failed_bind_closes_the_server(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class Broken(Socketserver.TCPServer):\n"
        "    def server_bind(self):\n"
        '        ValueError.raise_("no")\n'
        "    def server_close(self):\n"
        '        "closed".print()\n'
        "        super().server_close()\n"
        'Try(lambda: Broken(("127.0.0.1", 0), Socketserver.BaseRequestHandler))'
        ".except_(ValueError, lambda e: e.print()).run()\n"
    )
    assert _printed(source, capsys) == "closed\nValueError: no\n"


def test_a_hook_s_request_must_be_the_one_handed() -> None:
    assert "#close_request's request must be the one the server handed, got a str" in (
        _refusal(
            'server = Socketserver.TCPServer(("127.0.0.1", 0), '
            "Socketserver.BaseRequestHandler)\n"
            'server.close_request("x")\n'
        )
    )


def test_the_base_handle_answers_nothing_and_the_request_closes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = (
        "class Silent(Socketserver.BaseRequestHandler):\n"
        "    def handle(self):\n"
        "        super().handle().print()\n"
        f'server = Socketserver.TCPServer(("127.0.0.1", {port}), Silent)\n'
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    with Client(("127.0.0.1", port), b"hi", kind=socket.SOCK_STREAM) as client:
        printed = _printed(source, capsys)
    assert printed == "None\n"
    assert client.reply == b""


def test_a_hook_s_datagram_request_must_hold_the_socket_handed() -> None:
    assert (
        "#close_request's request must be the one the server handed, got a tuple"
    ) in _refusal(
        'server = Socketserver.UDPServer(("127.0.0.1", 0), '
        "Socketserver.BaseRequestHandler)\n"
        'server.close_request((b"x", 1))\n'
    )


def test_a_server_s_override_may_send_super_the_same_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = f"""
class Boom(Socketserver.BaseRequestHandler):
    def handle(self):
        1 / 0
class Passing(Socketserver.TCPServer):
    def handle_error(self, request, client_address):
        "error".print()
        super().handle_error(request, client_address)
    def shutdown_request(self, request):
        "shutdown".print()
        super().shutdown_request(request)
    def close_request(self, request):
        "close".print()
        super().close_request(request)
    def service_actions(self):
        super().service_actions()
server = Passing(("127.0.0.1", {port}), Boom)
server.handle_request()
server.service_actions()
server.server_close()
"""
    with Client(("127.0.0.1", port), b"hi\n", kind=socket.SOCK_STREAM):
        Interpreter().run_source(source)
    captured = capsys.readouterr()
    assert captured.out == "error\nshutdown\nclose\n"
    assert "ZeroDivisionError" in captured.err


def test_a_datagram_server_s_handle_error_is_handed_the_datagram(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = f"""
class Boom(Socketserver.BaseRequestHandler):
    def handle(self):
        1 / 0
class Passing(Socketserver.UDPServer):
    def handle_error(self, request, client_address):
        request.at(0).print()
        super().handle_error(request, client_address)
server = Passing(("127.0.0.1", {port}), Boom)
client = Socket.socket(Socket.AF_INET, Socket.SOCK_DGRAM)
client.sendto(b"hi", ("127.0.0.1", {port}))
server.handle_request()
client.close()
server.server_close()
"""
    Interpreter().run_source(source)
    captured = capsys.readouterr()
    assert captured.out == "b'hi'\n"
    assert "ZeroDivisionError" in captured.err


def test_a_server_s_settings_are_read_and_written_as_python_s(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    source = """
class H(Socketserver.BaseRequestHandler):
    pass
class Local(Socketserver.TCPServer):
    address_family = Socket.AF_UNIX
    request_queue_size = 2
s = Local("sock", H)
"{} {} {}".format(s.server_address, s.address_family.repr(), s.request_queue_size).print()
s.server_close()
t = Socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
t.daemon_threads.print()
t.daemon_threads = True
"{} {}".format(t.daemon_threads, t.socket_type.repr()).print()
t.server_close()
Socketserver.UDPServer.max_packet_size.print()
"""
    Interpreter().run_source(source)
    out = capsys.readouterr().out
    assert out == (
        "sock AddressFamily.AF_UNIX 2\nFalse\nTrue SocketKind.SOCK_STREAM\n8192\n"
    )


def test_a_setting_of_a_wrong_kind_is_refused() -> None:
    source = (
        "class H(Socketserver.BaseRequestHandler):\n    pass\n"
        "class S(Socketserver.TCPServer):\n    request_queue_size = 'x'\n"
        "S(('127.0.0.1', 0), H)"
    )
    sentence = "#request_queue_size must be an int or a bool, got a str"
    with pytest.raises(ExecutionError, match=sentence):
        Interpreter().run_source(source)


def test_a_server_answers_its_socket_and_its_handler_class(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class First(Socketserver.BaseRequestHandler):\n"
        "    def handle(self):\n"
        '        self.request.sendall(b"first")\n'
        "class Second(Socketserver.BaseRequestHandler):\n"
        "    def handle(self):\n"
        '        self.request.sendall(b"second")\n'
        'server = Socketserver.TCPServer(("127.0.0.1", 0), First)\n'
        "(server.socket.getsockname() == server.server_address).print()\n"
        "server.RequestHandlerClass.is_identical(First).print()\n"
        "server.RequestHandlerClass = Second\n"
        "server.socket = server.socket.dup()\n"
        "client = Socket.create_connection(server.server_address)\n"
        "server.handle_request()\n"
        "client.recv(10).print()\n"
        "client.close()\n"
        "server.server_close()\n"
    )
    assert _printed(source, capsys) == "True\nTrue\nb'second'\n"


def test_a_servers_socket_is_a_socket() -> None:
    source = (
        "class First(Socketserver.BaseRequestHandler):\n"
        "    def handle(self):\n"
        "        None\n"
        "class Main:\n"
        "    def go(self, server):\n"
        "        server.socket = 5\n"
        'With(lambda: Socketserver.TCPServer(("127.0.0.1", 0), First)).do(\n'
        "    lambda s: Main().go(s)\n"
        ")\n"
    )
    assert "#socket must be a socket, got an int" in _refusal(source)


def test_an_xmlrpc_server_has_a_handler_class_of_its_own(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'server = Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0))\n'
        "server.RequestHandlerClass.is_identical(\n"
        "    Xmlrpc.server.SimpleXMLRPCRequestHandler\n"
        ").print()\n"
        "server.server_close()\n"
    )
    assert _printed(source, capsys) == "True\n"
