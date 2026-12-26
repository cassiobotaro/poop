"""`Async.open_connection`, `Async.start_server` and their streams (ADR 271)."""

import socket
from typing import Any, cast
lazy from pathlib import Path

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from tests._servers import TLS, LineServer, Reply, Session, server_context

_MAIN = """
class Main(Object):
    async def echo(self, reader, writer):
        line = reader.readline().await_()
        writer.write(line.upper())
        writer.drain().await_()
        writer.close()
        writer.wait_closed().await_()

    async def silent(self, reader, writer):
        writer.write(b"abc")
        writer.drain().await_()
        writer.close()

    async def lines(self, reader, writer):
        writer.writelines([b"one\\n", b"two\\n", bytearray(b"three\\n")])
        writer.can_write_eof().print()
        writer.write_eof()
        writer.drain().await_()
        writer.close()

    def plain(self, reader, writer):
        writer.close()

    async def serve(self, handler):
        self.server = Async.start_server(handler, "127.0.0.1", 0).await_()
        port = self.server.sockets.at(0).at(1)
        pair = Async.open_connection("127.0.0.1", port).await_()
        self.reader = pair.at(0)
        self.writer = pair.at(1)

    async def shut(self):
        self.writer.close()
        self.writer.wait_closed().await_()
        self.server.close()
        self.server.wait_closed().await_()

    async def main(self):
{body}

Async.run(Main().main())
"""


def _source(body: str) -> str:
    return _MAIN.replace(
        "{body}", "\n".join(f"        {line}" for line in body.splitlines())
    )


def _printed(body: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_source(body))
    return capsys.readouterr().out


def _refusal(body: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_source(body))
    return exc_info.value.message


def test_a_client_and_a_server_talk_over_streams(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "self.serve(self.echo).await_()\n"
        'self.writer.write(b"hello\\n")\n'
        "self.writer.drain().await_()\n"
        "self.reader.readline().await_().print()\n"
        "self.reader.read().await_().print()\n"
        "self.reader.at_eof().print()\n"
        "self.server.is_serving().print()\n"
        "self.writer.is_closing().print()\n"
        "self.shut().await_()\n"
        "self.writer.is_closing().print()\n"
        "self.server.is_serving().print()"
    )
    assert _printed(body, capsys) == (
        "b'HELLO\\n'\nb''\nTrue\nTrue\nFalse\nTrue\nFalse\n"
    )


def test_readexactly_raises_incomplete_read_error_with_what_came(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "self.serve(self.silent).await_()\n"
        "Try(lambda: self.reader.readexactly(5)).except_("
        "Async.IncompleteReadError, lambda e: [e.partial, e.expected].print()"
        ").await_()\n"
        "self.shut().await_()"
    )
    assert _printed(body, capsys) == "b'abc' 5\n"


def test_an_incomplete_read_is_an_eof_error(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "self.serve(self.silent).await_()\n"
        "Try(lambda: self.reader.readexactly(9))"
        ".except_(EOFError, lambda e: e.kind().print()).await_()\n"
        "self.shut().await_()"
    )
    assert _printed(body, capsys) == "IncompleteReadError\n"


def test_readuntil_and_readexactly_read_what_was_sent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "self.serve(self.lines).await_()\n"
        "self.reader.readuntil().await_().print()\n"
        'self.reader.readuntil(b"o\\n").await_().print()\n'
        "self.reader.readexactly(3).await_().print()\n"
        "self.reader.read(2).await_().print()\n"
        "self.shut().await_()"
    )
    assert _printed(body, capsys) == "True\nb'one\\n'\nb'two\\n'\nb'thr'\nb'ee'\n"


def test_a_reader_walks_its_lines(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "self.serve(self.lines).await_()\n"
        "self.reader.do(lambda line: line.print()).await_()\n"
        "self.shut().await_()"
    )
    assert _printed(body, capsys) == "True\nb'one\\n'\nb'two\\n'\nb'three\\n'\n"


def test_for_each_walks_a_reader(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "self.serve(self.lines).await_()\n"
        "Async.for_each(self.reader, lambda line: line.strip().print()).await_()\n"
        "self.shut().await_()"
    )
    assert _printed(body, capsys) == "True\nb'one'\nb'two'\nb'three'\n"


def test_a_line_past_the_limit_raises_limit_overrun_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "self.server = Async.start_server(self.lines, '127.0.0.1', 0).await_()\n"
        "port = self.server.sockets.at(0).at(1)\n"
        "pair = Async.open_connection('127.0.0.1', port, limit=2).await_()\n"
        "self.reader = pair.at(0)\n"
        "self.writer = pair.at(1)\n"
        "Try(lambda: self.reader.readuntil()).except_("
        "Async.LimitOverrunError, lambda e: e.consumed.print()).await_()\n"
        "self.shut().await_()"
    )
    out = _printed(body, capsys)
    assert out.startswith("True\n")
    assert int(out.splitlines()[1]) >= 0


def test_a_plain_block_handles_a_client(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "self.serve(self.plain).await_()\n"
        "self.reader.read().await_().print()\n"
        "self.shut().await_()"
    )
    assert _printed(body, capsys) == "b''\n"


def test_a_server_is_entered_with_async_with(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "self.server = Async.start_server(self.echo, '127.0.0.1', 0).await_()\n"
        "AsyncWith(lambda: self.server).do(lambda s: self.inside(s)).await_()\n"
        "self.server.is_serving().print()"
    )
    source = _source(body).replace(
        "    async def main(self):",
        "    async def inside(self, server):\n"
        "        server.is_serving().print()\n"
        "        server.print()\n\n"
        "    async def main(self):",
    )
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "True\n<Server>\nFalse\n"


def test_serving_starts_late_and_clients_can_be_closed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = (
        "self.server = Async.start_server(self.echo, port=0).await_()\n"
        "self.server.start_serving().await_()\n"
        "self.server.close_clients()\n"
        "self.server.abort_clients()\n"
        "task = Async.create_task(self.server.serve_forever())\n"
        "Async.sleep(0).await_()\n"
        "task.cancel()\n"
        "Try(lambda: task).except_(Async.CancelledError, lambda e: 'stopped'.print())"
        ".await_()\n"
        "self.server.close()\n"
        "self.server.wait_closed().await_()"
    )
    assert _printed(body, capsys) == "stopped\n"


def test_get_extra_info_answers_addresses(capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "self.serve(self.echo).await_()\n"
        "self.writer.get_extra_info('peername').at(0).print()\n"
        "self.writer.get_extra_info('nothing', 'none here').print()\n"
        "self.writer.get_extra_info('nothing').print()\n"
        "self.writer.print()\n"
        "self.reader.print()\n"
        "self.shut().await_()"
    )
    assert _printed(body, capsys) == (
        "127.0.0.1\nnone here\nNone\n<StreamWriter>\n<StreamReader>\n"
    )


def test_a_refused_connection_raises_its_mirror(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    body = (
        f"Try(lambda: Async.open_connection('127.0.0.1', {port}))"
        ".except_(ConnectionRefusedError, lambda e: e.kind().print()).await_()"
    )
    assert _printed(body, capsys) == "ConnectionRefusedError\n"


def test_unix_streams_talk_over_a_socket_file(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    sock = tmp_path / "s.sock"
    body = (
        f"self.server = Async.start_unix_server(self.echo, '{sock}').await_()\n"
        f"pair = Async.open_unix_connection(Path('{sock}')).await_()\n"
        "self.reader = pair.at(0)\n"
        "self.writer = pair.at(1)\n"
        'self.writer.write(b"unix\\n")\n'
        "self.reader.readline().await_().print()\n"
        "self.shut().await_()"
    )
    assert _printed(body, capsys) == "b'UNIX\\n'\n"


@pytest.mark.parametrize(
    "name", ["StreamReader", "StreamWriter", "Server"], ids=str.lower
)
def test_streams_are_made_by_async_only(name: str) -> None:
    sender = "start_server" if name == "Server" else "open_connection"
    assert _refusal(f"Async.{name}()") == (
        f"TypeError: cannot create '{name}' instances — send #{sender} to Async"
    )


@pytest.mark.parametrize(
    ("body", "refusal"),
    [
        (
            "Async.open_connection(5, 80)",
            "TypeError: #open_connection's host must be a str or none, got an int",
        ),
        (
            "Async.open_connection('h', 'x')",
            "TypeError: #open_connection's port must be an int, got a str",
        ),
        (
            "Async.open_connection('h', 80, ssl=5)",
            "TypeError: #open_connection's ssl must be an SSLContext or none, got an "
            "int — as in Ssl.create_default_context()",
        ),
        (
            "Async.start_server(5, '127.0.0.1', 0)",
            "TypeError: #start_server's client_connected_cb must be a block over a "
            "reader and a writer, got an int",
        ),
        (
            "Async.open_unix_connection(5)",
            "TypeError: #open_unix_connection's path must be a str or a Path, got an int",
        ),
    ],
    ids=["host", "port", "ssl", "callback", "unix-path"],
)
def test_streams_refuse_in_poop_s_words(body: str, refusal: str) -> None:
    assert _refusal(body) == refusal


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        (
            "self.writer.write('text')",
            "TypeError: #write takes a bytes, a bytearray or a memoryview, got a str",
        ),
        (
            "self.writer.writelines(b'x')",
            "TypeError: #writelines takes a bytes, a bytearray or a memoryview, got an int",
        ),
        (
            "self.writer.get_extra_info(5)",
            "TypeError: #get_extra_info's name must be a str, got an int",
        ),
        (
            "self.writer.get_extra_info('socket')",
            "ValueError: #get_extra_info answers addresses and the peer's certificate,"
            " not the transport's socket",
        ),
        (
            "self.reader.do()",
            "TypeError: #do takes a block, got nothing — write .do(lambda line: …)",
        ),
        (
            "self.reader.readuntil('x')",
            "TypeError: #readuntil takes a bytes, a bytearray or a memoryview, got a str",
        ),
    ],
    ids=[
        "write",
        "writelines",
        "extra-name",
        "extra-socket",
        "do-nothing",
        "readuntil",
    ],
)
def test_a_connection_s_streams_refuse_in_poop_s_words(
    send: str, refusal: str, capsys: pytest.CaptureFixture[str]
) -> None:
    body = (
        "self.serve(self.echo).await_()\n"
        f"Try(lambda: {send}).except_(Exception, lambda e: e.print()).run()\n"
        "self.shut().await_()"
    )
    assert _printed(body, capsys) == refusal + "\n"


def test_a_stream_turns_into_a_tls_one(capsys: pytest.CaptureFixture[str]) -> None:
    def script(line: str, session: Session) -> Reply:
        if line != "STARTTLS":
            return line.encode() + b"\n"
        handler = session.handler
        handler.wfile.write(b"ready\n")
        secure = server_context().wrap_socket(handler.request, server_side=True)
        handler.rfile = secure.makefile("rb")
        handler.wfile = cast("Any", secure.makefile("wb", 0))
        return []

    with LineServer(b"hi\n", script) as server:
        body = (
            f"pair = Async.open_connection('127.0.0.1', {server.port}).await_()\n"
            "self.reader = pair.at(0)\n"
            "self.writer = pair.at(1)\n"
            "self.reader.readline().await_().print()\n"
            "self.writer.write(b'STARTTLS\\n')\n"
            "self.reader.readline().await_().print()\n"
            f"context = Ssl.create_default_context(cafile='{TLS / 'ca.pem'}')\n"
            "self.writer.start_tls(context, server_hostname='localhost').await_()\n"
            "self.writer.write(b'secret\\n')\n"
            "self.reader.readline().await_().print()\n"
            "self.writer.close()\n"
        )
        assert _printed(body, capsys) == "b'hi\\n'\nb'ready\\n'\nb'secret\\n'\n"
