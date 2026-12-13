import poplib
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.poplib_ import Poplib
from tests._servers import LineServer, Session, free_port

if TYPE_CHECKING:
    from collections.abc import Iterator

_MESSAGE = [b"Subject: hi", b"", b"hello", b".dot"]


def _pop3(line: str, session: Session) -> bytes | list[bytes] | None:  # noqa: C901, PLR0911 — one branch per command
    command, _, argument = line.partition(" ")
    match command:
        case "USER":
            return b"+OK user\r\n"
        case "PASS":
            return b"+OK pass\r\n" if argument == "secret" else b"-ERR denied\r\n"
        case "APOP" | "RPOP" | "NOOP" | "RSET" | "DELE":
            return b"+OK " + command.lower().encode() + b"\r\n"
        case "STAT":
            return b"+OK 2 320\r\n"
        case "LIST" | "UIDL" if argument:
            return b"+OK " + argument.encode() + b" 120\r\n"
        case "LIST" | "UIDL":
            return [b"+OK\r\n", b"1 120\r\n", b"2 200\r\n", b".\r\n"]
        case "RETR" | "TOP":
            body = [line + b"\r\n" for line in _MESSAGE]
            return [b"+OK\r\n", *body[:-1], b"..dot\r\n", b".\r\n"]
        case "CAPA":
            return [b"+OK\r\n", b"USER\r\n", b"SASL PLAIN\r\n", b".\r\n"]
        case "UTF8":
            return b"+OK utf8\r\n"
        case "STLS":
            return b"-ERR no tls\r\n"
        case "QUIT":
            session.state["quit"] = True
            return [b"+OK bye\r\n"]
    return b"-ERR unknown\r\n"


@pytest.fixture
def server() -> Iterator[LineServer]:
    with LineServer(b"+OK POP3 ready <1.2@host>\r\n", _pop3) as running:
        yield running


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _session(server: LineServer) -> str:
    return f'pop = Poplib.POP3("127.0.0.1", {server.port}, timeout=5)\n'


def test_poplib_mirrors_poplib_s_all() -> None:
    mirrored = {name for name in vars(Poplib) if is_message(name)}
    assert mirrored == {*poplib.__all__, "POP3_PORT", "POP3_SSL_PORT"}


def test_poplib_is_named_poplib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Poplib.name().print()", capsys) == "Poplib\n"


def test_poplib_has_no_instances() -> None:
    assert (
        "TypeError: Poplib has no instances — send its functions to the class, "
        'as in Poplib.POP3("mail.example.com")'
    ) in _refusal("Poplib()")


def test_poplib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Poplib = 1")


def test_a_session_logs_in_and_counts(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        "pop.getwelcome().print()\n"
        "pop.welcome.print()\n"
        'pop.user("ana").print()\n'
        'pop.pass_("secret").print()\n'
        "pop.stat().print()\n"
        "[pop.host, pop.port.is_instance(int)].print()\n"
        "pop.print()\n"
    )
    assert _printed(source, capsys) == (
        "b'+OK POP3 ready <1.2@host>'\n"
        "b'+OK POP3 ready <1.2@host>'\n"
        "b'+OK user'\n"
        "b'+OK pass'\n"
        "2 320\n"
        "127.0.0.1 True\n"
        f"<POP3 127.0.0.1:{server.port}>\n"
    )


def test_a_session_lists_and_reads_messages(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        "pop.list().print()\n"
        "pop.list(2).print()\n"
        "pop.uidl().at(1).len().print()\n"
        "pop.uidl(1).print()\n"
        "response, lines, octets = pop.retr(1)\n"
        "lines.print()\n"
        "pop.top(1, 0).at(1).len().print()\n"
        "pop.capa().print()\n"
    )
    assert _printed(source, capsys) == (
        "b'+OK' [b'1 120', b'2 200'] 14\n"
        "b'+OK 2 120'\n"
        "2\n"
        "b'+OK 1 120'\n"
        "b'Subject: hi' b'' b'hello' b'.dot'\n"
        "4\n"
        "{'USER': [], 'SASL': ['PLAIN']}\n"
    )


def test_every_command_is_a_message(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        'pop.apop("ana", "secret").print()\n'
        'pop.rpop("ana").print()\n'
        "pop.dele(1).print()\n"
        "pop.noop().print()\n"
        "pop.rset().print()\n"
        "pop.utf8().print()\n"
        "pop.set_debuglevel(0).print()\n"
        "pop.quit().print()\n"
        "pop.close().print()\n"
    )
    assert _printed(source, capsys) == (
        "b'+OK apop'\nb'+OK rpop'\nb'+OK dele'\nb'+OK noop'\nb'+OK rset'\n"
        "b'+OK utf8'\nNone\nb'+OK bye'\nNone\n"
    )


def test_a_server_refusal_is_error_proto(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        'Try(lambda: pop.pass_("wrong")).except_(Poplib.error_proto, '
        "lambda e: [e.kind().name(), e.message()].print()).run()\n"
        "Try(lambda: pop.stls()).except_(Exception, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "error_proto b'-ERR denied'\n-ERR STLS not supported by server\n"
    )


def test_a_refused_connection_is_connection_refused_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f'Try(lambda: Poplib.POP3("127.0.0.1", {free_port()}))'
        ".except_(OSError, lambda e: e.kind().name().print()).run()\n"
    )
    assert _printed(source, capsys) == "ConnectionRefusedError\n"


def test_tls_is_spoken_to_a_server_that_does_not(server: LineServer) -> None:
    message = _refusal(f'Poplib.POP3_SSL("127.0.0.1", {server.port}, timeout=5)')
    assert "SSL" in message


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("Poplib.POP3(5)", "#POP3's host must be a str, got an int"),
        ('Poplib.POP3("h", "x")', "#POP3's port must be an int"),
        ('Poplib.POP3("h", 1, timeout="x")', "#POP3's timeout must be an int, a float"),
        (
            'Poplib.POP3_SSL("h", context=1)',
            "#POP3_SSL's context must be an SSLContext or none, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert message in _refusal(send)


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("pop.user(1)", "#user's user must be a str, got an int"),
        ("pop.pass_(1)", "#pass_'s pswd must be a str, got an int"),
        ('pop.apop(1, "p")', "#apop's user must be a str, got an int"),
        ("pop.rpop(1)", "#rpop's user must be a str, got an int"),
        ('pop.list("x")', "#list's which must be an int"),
        ('pop.retr("x")', "#retr's which must be an int"),
        ('pop.dele("x")', "#dele's which must be an int"),
        ('pop.top(1, "x")', "#top's howmuch must be an int"),
        ('pop.uidl("x")', "#uidl's which must be an int"),
        ('pop.set_debuglevel("x")', "#set_debuglevel's level must be an int"),
        ("pop.stls(1)", "#stls's context must be an SSLContext or none, got an int"),
    ],
)
def test_a_session_refuses_a_wrong_kind(
    server: LineServer, send: str, message: str
) -> None:
    assert message in _refusal(_session(server) + send)
