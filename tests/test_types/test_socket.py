import socket

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


_PAIR = """
srv = Socket.create_server(("127.0.0.1", 0))
port = srv.getsockname().at(1)
cli = Socket.create_connection(("127.0.0.1", port))
conn = srv.accept().at(0)
"""


def test_socket_mirrors_every_name_of_python_s_module_but_capi() -> None:
    from poop.types.socket_ import Socket  # noqa: PLC0415 — the class itself, to list it

    assert {n for n in socket.__all__ if not hasattr(Socket, n)} == {"CAPI"}
    for name in ("AddressFamily", "SocketKind", "MsgFlag", "AddressInfo"):
        assert hasattr(Socket, name)


def test_a_connection_sends_and_receives(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        _PAIR
        + """
cli.sendall(b"ping")
conn.recv(16).print()
conn.send(b"pong").print()
cli.recv(16, 0).print()
conn.getpeername().at(0).print()
srv.family.repr().print()
cli.type.print()
cli.proto.print()
cli.timeout.print()
cli.getblocking().print()
cli.close()
conn.close()
srv.close()
"""
    )
    assert _printed(source, capsys) == (
        "b'ping'\n4\nb'pong'\n127.0.0.1\nAddressFamily.AF_INET\n1\n6\nNone\nTrue\n"
    )


def test_recv_into_fills_the_program_s_bytearray(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _PAIR
        + """
buf = bytearray(4)
conn.sendall(b"abcd")
cli.recv_into(buf).print()
buf.print()
"""
    )
    assert _printed(source, capsys) == "4\nbytearray(b'abcd')\n"


def test_makefile_answers_a_file(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        _PAIR
        + """
reader = conn.makefile("rb")
cli.sendall(b"one\\n")
reader.readline().print()
text = conn.makefile()
cli.sendall(b"two\\n")
text.readline().print(end="")
"""
    )
    assert _printed(source, capsys) == "b'one\\n'\ntwo\n"


def test_a_datagram_socket_is_built_and_closed_by_with(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
rx = Socket.socket(Socket.AF_INET, Socket.SOCK_DGRAM)
rx.bind(("127.0.0.1", 0))
With(lambda: Socket.socket(Socket.AF_INET, Socket.SOCK_DGRAM)).do(
    lambda tx: tx.sendto(b"hi", rx.getsockname())
)
rx.recvfrom(16).at(0).print()
rx.print()
rx.close()
"""
    out = _printed(source, capsys)
    assert out.startswith("b'hi'\n<socket.socket fd=")


def test_the_functions_and_constants_are_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Socket.inet_aton("1.2.3.4").print()
Socket.htons(1).print()
Socket.SOL_SOCKET.print()
Socket.has_ipv6.print()
Socket.getaddrinfo("127.0.0.1", 80, Socket.AF_INET, Socket.SOCK_STREAM).at(0).at(1).repr().print()
Socket.socketpair().len().print()
Socket.SocketType.is_identical(Socket.socket).print()
"""
    assert _printed(source, capsys) == (
        f"b'\\x01\\x02\\x03\\x04'\n{socket.htons(1)}\n{socket.SOL_SOCKET}\n"
        f"{socket.has_ipv6}\nSocketKind.SOCK_STREAM\n2\nTrue\n"
    )


def test_a_timeout_and_a_lookup_failure_are_python_s_errors(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _PAIR
        + """
cli.settimeout(0.01)
Try(lambda: cli.recv(1)).except_(Socket.timeout, lambda e: e.message().print()).run()
Try(lambda: Socket.getaddrinfo("no.such.host.invalid", 80)).except_(
    Socket.gaierror, lambda e: e.kind().print()
).run()
Socket.error.is_identical(OSError).print()
"""
    )
    assert _printed(source, capsys) == "timed out\ngaierror\nTrue\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Socket()",
            "Socket has no instances — send its functions to the class, as in Socket.socket()",
        ),
        ("Socket.inet_aton(3)", "#inet_aton cannot take an int"),
        ("Socket.htons()", "#htons cannot be sent without arguments"),
        ('Socket.socket("x")', "#socket cannot take a str"),
        ("Socket.socket().settimeout('x')", "#settimeout cannot take a str"),
        ("Socket.socket().send('x')", "#send's data must be a bytes, got a str"),
        ("Socket.socket().makefile(1)", "#makefile's mode must be a str, got an int"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_a_file_and_a_socket_are_handed_as_python_s(
    tmp_path: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
) -> None:
    sent = tmp_path / "sent.txt"
    sent.write_bytes(b"from a file")
    source = f"""
pair = Socket.socketpair()
left = pair.at(0)
right = pair.at(1)
left.getsockname().repr().print()
With(lambda: Path({str(sent)!r}).open("rb")).do(lambda f: left.sendfile(f).print())
right.recv(64).print()
Socket.send_fds(left, [b"fd"], [right.fileno()]).print()
Socket.recv_fds(right, 16, 1).at(0).print()
"""
    out = _printed(source, capsys)
    assert out.startswith("''\n11\nb'from a file'\n2\nb'fd'\n")


def test_a_unix_datagram_is_sent_to_a_path(
    tmp_path: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "rx.sock")
    source = f"""
rx = Socket.socket(Socket.AF_UNIX, Socket.SOCK_DGRAM)
rx.bind({path!r})
tx = Socket.socket(Socket.AF_UNIX, Socket.SOCK_DGRAM)
tx.sendto(b"hi", {path!r}).print()
rx.recv(8).print()
(rx.getsockname() == {path!r}).print()
hidden = Socket.socket(Socket.AF_UNIX, Socket.SOCK_DGRAM)
hidden.bind(b"\\0poop-test")
hidden.getsockname().print()
"""
    assert _printed(source, capsys) == "2\nb'hi'\nTrue\nb'\\x00poop-test'\n"


def test_an_error_built_from_a_number_reads_as_oserror_does(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'str(Socket.gaierror(-2, "unknown")).print()\nstr(Socket.herror(1, "h")).print()'
    )
    assert capsys.readouterr().out == "[Errno -2] unknown\n[Errno 1] h\n"
