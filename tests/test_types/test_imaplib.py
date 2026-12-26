import imaplib
import shlex
import sys
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.imaplib_ import Imaplib
from tests._servers import LineServer, Session, free_port

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

# Every name is mirrored since `IMAP4_stream` came in (ADR 225).
_LEFT_OUT: set[str] = set()

_UNTAGGED = {
    "CAPABILITY": [b"* CAPABILITY IMAP4rev1 AUTH=PLAIN\r\n"],
    "SELECT": [b"* 2 EXISTS\r\n", b"* 0 RECENT\r\n"],
    "SEARCH": [b"* SEARCH 1 2\r\n"],
    "FETCH": [b"* 1 FETCH (RFC822 {11}\r\n", b"hello world)\r\n"],
    "STORE": [b"* 1 FETCH (FLAGS (\\Seen))\r\n"],
    "LIST": [b'* LIST (\\HasNoChildren) "/" INBOX\r\n'],
    "UID": [b"* SEARCH 7\r\n"],
    "STATUS": [b"* STATUS INBOX (MESSAGES 2)\r\n"],
    "LOGOUT": [b"* BYE bye\r\n"],
}


def _imap(line: str, session: Session) -> list[bytes] | None:
    tag, _, rest = line.partition(" ")
    command, _, argument = rest.partition(" ")
    done = f"{tag} OK done\r\n".encode()
    if command == "LOGIN" and "secret" not in argument:
        return [f"{tag} NO denied\r\n".encode()]
    if command in {"APPEND", "AUTHENTICATE"}:
        session.handler.wfile.write(b"+ \r\n")
        session.state[command] = session.read_line()
        return [done]
    if command == "XBAD":
        return [f"{tag} BAD unknown\r\n".encode()]
    if command == "SELECT" and "ReadOnly" in argument:
        return [*_UNTAGGED["SELECT"], f"{tag} OK [READ-ONLY] done\r\n".encode()]
    return [*_UNTAGGED.get(command, []), done]


@pytest.fixture
def server() -> Iterator[LineServer]:
    with LineServer(b"* OK ready\r\n", _imap) as running:
        yield running


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _session(server: LineServer) -> str:
    return f'imap = Imaplib.IMAP4("127.0.0.1", {server.port}, timeout=5)\n'


def test_imaplib_mirrors_imaplib_s_all_but_the_stream() -> None:
    mirrored = {name for name in vars(Imaplib) if is_message(name)}
    assert mirrored == {
        *(set(imaplib.__all__) - _LEFT_OUT),
        "IMAP4_PORT",
        "IMAP4_SSL_PORT",
    }


def test_imaplib_is_named_imaplib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Imaplib.name().print()", capsys) == "Imaplib\n"


def test_imaplib_has_no_instances() -> None:
    assert (
        "TypeError: Imaplib has no instances — send its functions to the class, "
        'as in Imaplib.IMAP4("mail.example.com")'
    ) in _refusal("Imaplib()")


def test_imaplib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Imaplib = 1")


def test_the_module_s_functions(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Imaplib.Int2AP(3).print()\n"
        'Imaplib.ParseFlags(b"1 (FLAGS (\\\\Seen \\\\Draft))").print()\n'
        "Imaplib.Internaldate2tuple(b'1 (INTERNALDATE \"01-Jan-2026 10:00:00 +0000\")').tm_year.print()\n"
        "Imaplib.Internaldate2tuple(b'nothing').print()\n"
        "Imaplib.Time2Internaldate(DateTime(2026, 1, 1, 10, 0, tzinfo=TimeZone.utc)).print()\n"
        "Imaplib.Time2Internaldate('\"01-Jan-2026 10:00:00 +0000\"').print()\n"
        "Imaplib.Time2Internaldate(Time.gmtime(0)).len().print()\n"
        "Imaplib.Time2Internaldate((2026, 1, 1, 10, 0, 0, 3, 1, -1)).len().print()\n"
    )
    assert _printed(source, capsys) == (
        "b'D'\n"
        "b'\\\\Seen' b'\\\\Draft'\n"
        "2026\n"
        "None\n"
        '"01-Jan-2026 10:00:00 +0000"\n'
        '"01-Jan-2026 10:00:00 +0000"\n'
        "28\n"
        "28\n"
    )


def test_a_session_reads_a_mailbox(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        'imap.login("ana", "secret").print()\n'
        "imap.state.print()\n"
        'imap.select("INBOX").print()\n'
        'imap.search(None, "ALL").print()\n'
        'typ, data = imap.fetch("1", "(RFC822)")\n'
        "data.at(0).at(1).print()\n"
        'imap.store("1", "+FLAGS", "\\\\Seen").print()\n'
        'imap.uid("SEARCH", "ALL").print()\n'
        "imap.list().print()\n"
        'imap.status("INBOX", "(MESSAGES)").print()\n'
        "imap.capabilities.print()\n"
        "[imap.host, imap.welcome, imap.PROTOCOL_VERSION, imap.utf8_enabled].print()\n"
        "imap.print()\n"
        "imap.port.is_instance(int).print()\n"
        "imap.logout().print()\n"
    )
    assert _printed(source, capsys) == (
        "OK [b'done']\n"
        "AUTH\n"
        "OK [b'2']\n"
        "OK [b'1 2']\n"
        "b'hello world'\n"
        "OK [b'1 (FLAGS (\\\\Seen))']\n"
        "OK [b'7']\n"
        "OK [b'(\\\\HasNoChildren) \"/\" INBOX']\n"
        "OK [b'INBOX (MESSAGES 2)']\n"
        "IMAP4REV1 AUTH=PLAIN\n"
        "127.0.0.1 b'* OK ready' IMAP4REV1 False\n"
        f"<IMAP4 127.0.0.1:{server.port}>\n"
        "True\n"
        "BYE [b'bye']\n"
    )


def test_every_command_is_a_message(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        'imap.login("ana", "secret")\n'
        'imap.select("INBOX")\n'
        'imap.create("Old").print()\n'
        'imap.rename("Old", "Older").print()\n'
        'imap.subscribe("Older").print()\n'
        'imap.unsubscribe("Older").print()\n'
        'imap.delete("Older").print()\n'
        'imap.copy("1", "Archive").print()\n'
        "imap.check().print()\n"
        "imap.noop().print()\n"
        "imap.expunge().print()\n"
        'imap.response("EXISTS").print()\n'
        'imap.append("INBOX", None, None, b"hello").print()\n'
        'imap.send(b"").print()\n'
        "imap.close().print()\n"
    )
    assert _printed(source, capsys) == (
        "OK [b'done']\n" * 8
        + "OK [None]\n"
        + "EXISTS [b'2']\n"
        + "OK [b'done']\n"
        + "None\n"
        + "OK [b'done']\n"
    )
    assert server.lines[-1].endswith("CLOSE")


def test_authenticate_answers_the_challenge_with_a_block(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        'imap.authenticate("PLAIN", lambda challenge: b"\\0ana\\0secret").print()\n'
        'imap.select("ReadOnly", True).print()\n'
    )
    assert _printed(source, capsys) == "OK [b'done']\nOK [None]\n"


def test_a_session_reads_the_line_and_shuts_it_down(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        'imap.send(b"Z1 NOOP\\r\\n")\n'
        "imap.readline().print()\n"
        "imap.shutdown().print()\n"
        "Try(lambda: imap.noop()).except_(Imaplib.IMAP4.abort, "
        "lambda e: e.kind().name().print()).run()\n"
    )
    assert _printed(source, capsys) == "b'Z1 OK done\\r\\n'\nNone\nabort\n"
    assert server.lines[-1] == "Z1 NOOP"


def test_with_logs_out(server: LineServer, capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        f'With(lambda: Imaplib.IMAP4("127.0.0.1", {server.port})).do('
        'lambda imap: imap.login("ana", "secret")).print()\n'
    )
    assert _printed(source, capsys) == "OK [b'done']\n"
    assert server.lines[-1].endswith("LOGOUT")


def test_a_refusal_is_caught_as_its_mirror(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        'Try(lambda: imap.login("ana", "wrong")).except_(Imaplib.IMAP4.error, '
        "lambda e: [e.kind().name(), e.message()].print()).run()\n"
        'Try(lambda: imap.xatom("XBAD")).except_(Imaplib.IMAP4.error, '
        "lambda e: e.message().print()).run()\n"
        'imap.login("ana", "secret")\n'
        'Try(lambda: imap.select("ReadOnly")).except_(Imaplib.IMAP4.abort, '
        "lambda e: e.kind().name().print()).run()\n"
        "Try(lambda: imap.starttls()).except_(Imaplib.IMAP4.error, "
        "lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "error denied\n"
        "XBAD command error: BAD [b'unknown']\n"
        "readonly\n"
        "TLS not supported by server\n"
    )


def test_a_refused_connection_is_an_os_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f'Try(lambda: Imaplib.IMAP4("127.0.0.1", {free_port()}))'
        ".except_(OSError, lambda e: e.kind().name().print()).run()\n"
    )
    assert _printed(source, capsys) == "ConnectionRefusedError\n"


def test_tls_is_spoken_to_a_server_that_does_not(server: LineServer) -> None:
    assert "SSL" in _refusal(
        f'Imaplib.IMAP4_SSL("127.0.0.1", {server.port}, timeout=5)'
    )


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("Imaplib.IMAP4(5)", "#IMAP4's host must be a str, got an int"),
        ('Imaplib.IMAP4("h", "x")', "#IMAP4's port must be an int"),
        (
            "Imaplib.IMAP4_SSL(ssl_context=1)",
            "#IMAP4_SSL's ssl_context must be an SSLContext or none, got an int",
        ),
        ("Imaplib.Int2AP('x')", "#Int2AP's num must be an int"),
        ("Imaplib.ParseFlags('x')", "#ParseFlags's resp must be a bytes, got a str"),
        ("Imaplib.Internaldate2tuple(1)", "#Internaldate2tuple's resp must be a bytes"),
        (
            "Imaplib.Time2Internaldate([1])",
            "#Time2Internaldate's date_time must be a number, a struct_time",
        ),
        (
            "Imaplib.Time2Internaldate('x')",
            "#Time2Internaldate's date_time str must already be quoted, as in "
            "'\"01-Jan-2026 10:00:00 +0000\"', got 'x'",
        ),
        (
            "Imaplib.Time2Internaldate('')",
            "#Time2Internaldate's date_time str must already be quoted",
        ),
        (
            "Imaplib.Time2Internaldate('\"')",
            "#Time2Internaldate's date_time str must already be quoted",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert message in _refusal(send)


@pytest.mark.parametrize(
    ("send", "message"),
    [
        (
            "imap.select([1])",
            "#select's arguments must be a str, a bytes, an int, a bool or none",
        ),
        ('imap.append("INBOX", None, None, "x")', "#append's message must be a bytes"),
        (
            'imap.authenticate("PLAIN", 5)',
            "#authenticate expects a block over a challenge",
        ),
        ("imap.uid(1)", "#uid's command must be a str, got an int"),
        (
            "imap.starttls(1)",
            "#starttls's ssl_context must be an SSLContext or none, got an int",
        ),
        ("imap.response(1)", "#response's code must be a str"),
        ('imap.read("x")', "#read's size must be an int"),
        ('imap.send("x")', "#send's data must be a bytes, got a str"),
    ],
)
def test_a_session_refuses_a_wrong_kind(
    server: LineServer, send: str, message: str
) -> None:
    assert message in _refusal(_session(server) + send)


# A server on standard input and output: the greeting, then `OK` to each
# command, and `BYE` to `LOGOUT`, after which it ends.
_STREAM_SERVER = """
import sys
out = sys.stdout.buffer
out.write(b"* OK ready\\r\\n")
out.flush()
for line in sys.stdin.buffer:
    tag, _, rest = line.decode().strip().partition(" ")
    command = rest.split(" ")[0].upper()
    if command == "CAPABILITY":
        out.write(b"* CAPABILITY IMAP4rev1\\r\\n")
    if command == "LOGOUT":
        out.write(b"* BYE bye\\r\\n")
    out.write(tag.encode() + b" OK done\\r\\n")
    out.flush()
    if command == "LOGOUT":
        break
"""


def test_imap4_stream_speaks_to_a_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    script = tmp_path / "server.py"
    script.write_text(_STREAM_SERVER)
    command = f"{shlex.quote(sys.executable)} {shlex.quote(str(script))}"
    source = f"""
imap = Imaplib.IMAP4_stream({command!r})
imap.welcome.print()
imap.capabilities.print()
imap.noop().repr().print()
imap.command.print()
imap.is_instance(Imaplib.IMAP4).print()
imap.print()
imap.logout().repr().print()
"""
    assert _printed(source, capsys) == (
        "b'* OK ready'\n"
        "IMAP4REV1\n"
        "('OK', [b'done'])\n"
        f"{command}\n"
        "True\n"
        f"<IMAP4_stream {command}>\n"
        "('BYE', [b'bye'])\n"
    )


def test_imap4_stream_refuses_a_command_that_is_not_a_str() -> None:
    assert "#IMAP4_stream's command must be a str, got a list" in _refusal(
        'Imaplib.IMAP4_stream(["imapd"])'
    )


def test_a_command_refuses_an_argument_it_has_not(server: LineServer) -> None:
    refusal = _refusal(_session(server) + 'imap.select("INBOX", writable=True)')
    assert "IMAP4.select() got an unexpected keyword argument 'writable'" in refusal


def test_a_message_is_appended_from_a_bytearray(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        'imap.login("ana", "secret")\n'
        'imap.append("INBOX", None, None, bytearray(b"hi")).at(0).print()\n'
    )
    assert _printed(source, capsys) == "OK\n"
