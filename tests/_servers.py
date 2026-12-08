"""Servers on the loopback address that speak a line protocol from a script.

The mail and file transfer clients are tested against these, so the suite
never leaves the machine. Each connection is served in a thread of its own:
the client runs in the test's thread, inside a POOP program.
"""

import socket
import socketserver
import threading
from collections.abc import Callable
from typing import Self

# What a server answers a command line with: the bytes to send back, or a
# list of them sent in order. `None` closes the connection.
type Reply = bytes | list[bytes] | None
type Script = Callable[[str, "Session"], Reply]


class Session:
    """One client's connection, with what the script remembers about it."""

    def __init__(self, handler: socketserver.StreamRequestHandler) -> None:
        self.handler = handler
        self.state: dict[str, object] = {}

    def read_line(self) -> str:
        return self.handler.rfile.readline().decode("utf-8").rstrip("\r\n")

    def read_until(self, terminator: str) -> list[str]:
        lines = []
        while (line := self.read_line()) != terminator:
            lines.append(line)
        return lines


class LineServer:
    """A threaded TCP server that greets, then answers each line by `script`."""

    def __init__(self, greeting: bytes, script: Script) -> None:
        outer = self

        class Handler(socketserver.StreamRequestHandler):
            def handle(self) -> None:
                # Urgent data stays in the stream, as `ftplib`'s `abort` sends it.
                self.request.setsockopt(socket.SOL_SOCKET, socket.SO_OOBINLINE, 1)
                session = Session(self)
                self.wfile.write(greeting)
                while True:
                    line = self.rfile.readline()
                    if not line:
                        return
                    reply = script(line.decode("latin-1").rstrip("\r\n"), session)
                    outer.lines.append(line.decode("latin-1").rstrip("\r\n"))
                    if reply is None:
                        return
                    for chunk in reply if isinstance(reply, list) else [reply]:
                        self.wfile.write(chunk)

        self.lines: list[str] = []
        self._server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(
            target=self._server.serve_forever, args=(0.01,), daemon=True
        )

    @property
    def port(self) -> int:
        return self._server.server_address[1]

    def __enter__(self) -> Self:
        self._thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._server.shutdown()
        self._server.server_close()


def free_port() -> int:
    """A port nothing listens on, for a connection that must be refused."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]
