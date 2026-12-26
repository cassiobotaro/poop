import ftplib
import socket
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.ftplib_ import Ftplib
from tests._servers import LineServer, Session, free_port

if TYPE_CHECKING:
    from collections.abc import Iterator

_FILES = {"a.txt": b"one\r\ntwo\r\n", "b.bin": b"\x00\x01"}


def _passive(session: Session) -> bytes:
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    session.state["listener"] = listener
    port = listener.getsockname()[1]
    return (
        f"227 Entering Passive Mode (127,0,0,1,{port >> 8},{port & 255})\r\n".encode()
    )


def _transfer(session: Session, send: bytes | None) -> bytes:
    """Serve one transfer on the passive line: send `send`, or receive into `stored`."""
    session.handler.wfile.write(b"150 opening\r\n")
    listener = session.state.pop("listener")
    assert isinstance(listener, socket.socket)
    data, _ = listener.accept()
    with data, listener:
        if send is None:
            chunks = []
            while chunk := data.recv(4096):
                chunks.append(chunk)
            session.state["stored"] = b"".join(chunks)
            _STORED.append(session.state["stored"])
        else:
            data.sendall(send)
    return b"226 done\r\n"


_STORED: list[object] = []


def _ftp(line: str, session: Session) -> bytes | None:  # noqa: C901, PLR0911, PLR0912 — one branch per command
    command, _, argument = line.partition(" ")
    # `abort` sends Telnet's interrupt before its command, as urgent data.
    match command.lstrip("\xff\xf4\xf2"):
        case "USER":
            return b"331 password please\r\n"
        case "PASS":
            return b"230 logged in\r\n" if argument == "secret" else b"530 denied\r\n"
        case "ACCT":
            return b"230 account ok\r\n"
        case "TYPE" | "NOOP" | "DELE" | "RMD" | "CWD":
            return f"250 {command.lower()} ok\r\n".encode()
        case "PWD" | "MKD":
            return b'257 "/home/ana" is here\r\n'
        case "SIZE":
            return b"213 10\r\n" if argument in _FILES else b"550 no such file\r\n"
        case "OPTS":
            return b"200 ok\r\n"
        case "REST":
            return b"350 restarting\r\n"
        case "RNFR":
            return b"350 ready\r\n"
        case "RNTO":
            return b"250 renamed\r\n"
        case "PASV":
            return _passive(session)
        case "RETR":
            return _transfer(session, _FILES[argument])
        case "NLST":
            return _transfer(session, b"a.txt\r\nb.bin\r\n")
        case "LIST":
            return _transfer(session, b"-rw-r--r-- 1 ana ana 10 a.txt\r\n")
        case "MLSD":
            return _transfer(session, b"type=file;size=10; a.txt\r\n")
        case "STOR" | "APPE":
            return _transfer(session, None)
        case "ABOR":
            return b"226 aborted\r\n"
        case "BUSY":
            return b"421 try later\r\n"
        case "WEIRD":
            return b"999 what\r\n"
        case "QUIT":
            return b"221 bye\r\n"
    return b"500 unknown\r\n"


@pytest.fixture
def server() -> Iterator[LineServer]:
    _STORED.clear()
    with LineServer(b"220 ftp ready\r\n", _ftp) as running:
        yield running


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _session(server: LineServer) -> str:
    return (
        "ftp = Ftplib.FTP()\n"
        f'ftp.connect("127.0.0.1", {server.port}, timeout=5)\n'
        'ftp.login("ana", "secret")\n'
    )


def test_ftplib_mirrors_ftplib_s_all() -> None:
    mirrored = {name for name in vars(Ftplib) if is_message(name)}
    assert mirrored == {*ftplib.__all__, "Error", "FTP_PORT"}


def test_ftplib_is_named_ftplib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Ftplib.name().print()", capsys) == "Ftplib\n"


def test_ftplib_has_no_instances() -> None:
    assert (
        "TypeError: Ftplib has no instances — send its functions to the class, "
        'as in Ftplib.FTP("ftp.example.com")'
    ) in _refusal("Ftplib()")


def test_ftplib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Ftplib = 1")


def test_a_session_walks_the_server(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        "ftp.getwelcome().print()\n"
        "ftp.welcome.print()\n"
        "ftp.pwd().print()\n"
        'ftp.cwd("docs").print()\n'
        "ftp.nlst().print()\n"
        'ftp.size("a.txt").print()\n'
        'ftp.mkd("new").print()\n'
        'ftp.rmd("new").print()\n'
        'ftp.rename("a.txt", "c.txt").print()\n'
        'ftp.delete("c.txt").print()\n'
        'ftp.mlsd("", ["type", "size"]).print()\n'
        'ftp.dir("docs", lambda line: line.split().at(-1).print()).print()\n'
        "[ftp.host, ftp.encoding, ftp.passiveserver].print()\n"
        "ftp.port.is_instance(int).print()\n"
        "ftp.print()\n"
        "ftp.quit().print()\n"
    )
    assert _printed(source, capsys) == (
        "220 ftp ready\n"
        "220 ftp ready\n"
        "/home/ana\n"
        "250 cwd ok\n"
        "a.txt b.bin\n"
        "10\n"
        "/home/ana\n"
        "250 rmd ok\n"
        "250 renamed\n"
        "250 dele ok\n"
        "('a.txt', {'type': 'file', 'size': '10'})\n"
        "a.txt\n"
        "None\n"
        "127.0.0.1 utf-8 True\n"
        "True\n"
        "<FTP>\n"
        "221 bye\n"
    )


def test_a_transfer_reads_and_writes_files(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        "out = Io.BytesIO()\n"
        'ftp.retrbinary("RETR b.bin", lambda data: out.write(data)).print()\n'
        "out.getvalue().print()\n"
        'ftp.retrlines("RETR a.txt", lambda line: line.upper().print()).print()\n'
        'ftp.storbinary("STOR up.bin", Io.BytesIO(b"abc"), 2, lambda block: block.print()).print()\n'
        'ftp.storlines("STOR up.txt", Io.BytesIO(b"x\\ny\\n")).print()\n'
        'ftp.retrbinary("RETR b.bin", None, rest=0).print()\n'
    )
    assert _printed(source, capsys) == (
        "226 done\n"
        "b'\\x00\\x01'\n"
        "ONE\n"
        "TWO\n"
        "226 done\n"
        "b'ab'\n"
        "b'c'\n"
        "226 done\n"
        "226 done\n"
        "226 done\n"
    )
    assert _STORED == [b"abc", b"x\r\ny\r\n"]


def test_every_command_is_a_message(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        'ftp.acct("x").print()\n'
        'ftp.sendcmd("NOOP").print()\n'
        'ftp.voidcmd("NOOP").print()\n'
        "ftp.abort().print()\n"
        "ftp.set_debuglevel(0).print()\n"
        "ftp.set_pasv(True).print()\n"
        "ftp.close().print()\n"
    )
    assert _printed(source, capsys) == (
        "230 account ok\n250 noop ok\n250 noop ok\n226 aborted\nNone\nNone\nNone\n"
    )


def test_with_quits(server: LineServer, capsys: pytest.CaptureFixture[str]) -> None:
    # The scripted server is not on port 21: the session connects by hand.
    source = (
        "class Session(object):\n"
        "    def run(self, ftp):\n"
        f'        ftp.connect("127.0.0.1", {server.port})\n'
        '        ftp.login("ana", "secret")\n'
        "        return ftp.pwd()\n"
        "With(lambda: Ftplib.FTP()).do(lambda ftp: Session().run(ftp)).print()\n"
    )
    assert _printed(source, capsys) == "/home/ana\n"
    assert server.lines[-1] == "QUIT"


@pytest.mark.parametrize(
    ("send", "caught", "printed"),
    [
        ('ftp.login("ana", "wrong")', "Ftplib.error_perm", "error_perm 530 denied"),
        ('ftp.size("nope")', "Ftplib.Error", "error_perm 550 no such file"),
        ('ftp.sendcmd("BUSY")', "Ftplib.error_temp", "error_temp 421 try later"),
        ('ftp.sendcmd("WEIRD")', "Ftplib.all_errors", "error_proto 999 what"),
        ('ftp.voidcmd("RNFR x")', "Ftplib.error_reply", "error_reply 350 ready"),
    ],
)
def test_a_refusal_is_caught_as_its_mirror(
    server: LineServer,
    capsys: pytest.CaptureFixture[str],
    send: str,
    caught: str,
    printed: str,
) -> None:
    source = (
        "ftp = Ftplib.FTP()\n"
        f'ftp.connect("127.0.0.1", {server.port}, timeout=5)\n'
        f"Try(lambda: {send}).except_({caught}, "
        "lambda e: [e.kind().name(), e.message()].print()).run()\n"
    )
    assert _printed(source, capsys) == printed + "\n"


def test_a_refused_connection_is_an_os_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "ftp = Ftplib.FTP()\n"
        f'Try(lambda: ftp.connect("127.0.0.1", {free_port()}))'
        ".except_(Ftplib.all_errors, lambda e: e.kind().name().print()).run()\n"
    )
    assert _printed(source, capsys) == "ConnectionRefusedError\n"


def test_ftp_tls_asks_for_tls(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        "ftp = Ftplib.FTP_TLS(timeout=5)\n"
        f'ftp.connect("127.0.0.1", {server.port})\n'
        "Try(lambda: ftp.auth()).except_(Ftplib.error_perm, "
        "lambda e: e.message().print()).run()\n"
        "Try(lambda: ftp.prot_p()).except_(Ftplib.error_perm, "
        "lambda e: e.message().print()).run()\n"
        "Try(lambda: ftp.prot_c()).except_(Ftplib.error_perm, "
        "lambda e: e.message().print()).run()\n"
        "Try(lambda: ftp.ccc()).except_(ValueError, "
        "lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "500 unknown\n500 unknown\n500 unknown\nnot using TLS\n"
    )


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("Ftplib.FTP(5)", "#FTP's host must be a str, got an int"),
        ('Ftplib.FTP("", 1)', "#FTP's user must be a str, got an int"),
        ("Ftplib.FTP(encoding=1)", "#FTP's encoding must be a str, got an int"),
        (
            "Ftplib.FTP_TLS(context=1)",
            "#FTP_TLS's context must be an SSLContext or none, got an int",
        ),
        ('Ftplib.FTP().connect("h", "x")', "#connect's port must be an int"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert message in _refusal(send)


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ('ftp.retrbinary("RETR a", 5)', "#retrbinary expects a block, got an int"),
        (
            'ftp.retrbinary("RETR a", None, rest=[1])',
            "#retrbinary's rest must be a str, an int or none",
        ),
        (
            'ftp.storbinary("STOR a", "x")',
            "#storbinary's fp must be a file opened as bytes, got a str",
        ),
        (
            'ftp.storlines("STOR a", Io.StringIO("x"))',
            "#storlines's fp must be a file opened as bytes, got a StringIO",
        ),
        ("ftp.nlst(1)", "#nlst's arguments must be a str, got an int"),
        ('ftp.mlsd("", 1)', "#mlsd's facts must be a list of strs, got an int"),
        ("ftp.cwd(1)", "#cwd's pathname must be a str, got an int"),
        ("ftp.sendcmd(1)", "#sendcmd's cmd must be a str, got an int"),
        ('ftp.set_debuglevel("x")', "#set_debuglevel's level must be an int"),
    ],
)
def test_a_session_refuses_a_wrong_kind(
    server: LineServer, send: str, message: str
) -> None:
    assert message in _refusal(_session(server) + send)


# --- what a program's class overrides, and what it sets (ADR 332) ---


def test_an_error_an_override_raises_arrives_as_it_is(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    """`cwd` reads the refusal's `args`, and the program still catches its own."""
    source = (
        "class Fenced(Ftplib.error_perm):\n"
        '    note = "kept"\n'
        "class F(Ftplib.FTP):\n"
        "    def voidcmd(self, cmd):\n"
        '        Fenced("550 fenced").raise_()\n'
        "f = F()\n"
        f'f.connect("127.0.0.1", {server.port})\n'
        'Try(lambda: f.cwd("..")).except_(\n'
        "    Fenced, lambda e: [e.message(), e.kind().note].print()\n"
        ").run()\n"
    )
    assert _printed(source, capsys) == "550 fenced kept\n"


def test_an_override_receives_a_callback_it_can_hand_on(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        "class F(Ftplib.FTP):\n"
        "    def retrlines(self, cmd, callback=None):\n"
        '        callback("first")\n'
        "        return super().retrlines(cmd, callback)\n"
        "f = F()\n"
        f'f.connect("127.0.0.1", {server.port})\n'
        "f.nlst().print()\n"
    )
    assert _printed(source, capsys) == "first a.txt b.bin\n"


def test_a_setting_is_the_class_s_and_the_session_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class F(Ftplib.FTP):\n"
        "    passiveserver = False\n"
        "f = F()\n"
        "f.passiveserver.print()\n"
        "f.passiveserver = True\n"
        "[f.passiveserver, F.passiveserver, Ftplib.FTP.passiveserver].print()\n"
        "F.port = 2121\n"
        "[F().port, F.port, Ftplib.FTP().port].print()\n"
    )
    assert _printed(source, capsys) == "False\nTrue False True\n2121 2121 21\n"


def test_a_setting_only_a_session_has_is_refused_on_the_class() -> None:
    assert "#encoding asks an instance; send it to one" in _refusal(
        "Ftplib.FTP.encoding"
    )


@pytest.mark.parametrize(
    ("assignment", "refusal"),
    [
        ('f.port = "x"', "#port's value must be an int, got a str"),
        ("f.encoding = 1", "#encoding's value must be a str, got an int"),
        ('f.timeout = "x"', "#timeout's timeout must be an int, a float or none"),
    ],
)
def test_a_setting_refuses_a_wrong_kind(assignment: str, refusal: str) -> None:
    assert refusal in _refusal(f"f = Ftplib.FTP()\n{assignment}")


def test_debug_is_set_debuglevel(capsys: pytest.CaptureFixture[str]) -> None:
    source = "f = Ftplib.FTP()\nf.debug(2)\nf.debugging.print()\n"
    assert _printed(source, capsys) == "2\n"
