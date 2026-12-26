import base64
import smtplib
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.smtplib_ import Smtplib
from tests._servers import LineServer, Session, free_port

if TYPE_CHECKING:
    from collections.abc import Iterator

_PLAIN = base64.b64encode(b"\0ana\0secret").decode()


def _smtp(line: str, session: Session) -> bytes | list[bytes] | None:  # noqa: C901, PLR0911, PLR0912 — one branch per command
    command, _, argument = line.partition(" ")
    match command.upper():
        case "EHLO":
            return [b"250-poop.test\r\n", b"250-AUTH PLAIN\r\n", b"250 SIZE 1000\r\n"]
        case "HELO":
            return b"250 poop.test\r\n"
        case "MAIL":
            if "bad@" in argument:
                return b"550 sender refused\r\n"
            return b"250 sender ok\r\n"
        case "RCPT":
            if "nobody@" in argument:
                return b"550 no such user\r\n"
            return b"250 recipient ok\r\n"
        case "DATA":
            session.handler.wfile.write(b"354 go ahead\r\n")
            body = session.read_until(".")
            if any("reject" in line for line in body):
                return b"554 rejected\r\n"
            return b"250 queued\r\n"
        case "AUTH":
            return (
                b"235 welcome\r\n"
                if argument == f"PLAIN {_PLAIN}"
                else b"535 denied\r\n"
            )
        case "VRFY":
            return b"252 cannot verify\r\n"
        case "EXPN":
            return b"502 not here\r\n"
        case "RSET" | "NOOP":
            return b"250 ok\r\n"
        case "STARTTLS":
            return b"454 no tls\r\n"
        case "QUIT":
            return b"221 bye\r\n"
    return b"500 what\r\n"


@pytest.fixture
def server() -> Iterator[LineServer]:
    with LineServer(b"220 poop.test ESMTP\r\n", _smtp) as running:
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
        f'smtp = Smtplib.SMTP("127.0.0.1", {server.port}, "client.test", timeout=5)\n'
    )


def test_smtplib_mirrors_smtplib_s_all() -> None:
    mirrored = {name for name in vars(Smtplib) if is_message(name)}
    assert mirrored == {*smtplib.__all__, "SMTP_PORT", "SMTP_SSL_PORT"}


def test_smtplib_is_named_smtplib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Smtplib.name().print()", capsys) == "Smtplib\n"


def test_smtplib_has_no_instances() -> None:
    assert (
        "TypeError: Smtplib has no instances — send its functions to the class, "
        'as in Smtplib.SMTP("mail.example.com")'
    ) in _refusal("Smtplib()")


def test_smtplib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Smtplib = 1")


def test_the_two_quoting_functions(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Smtplib.quoteaddr("ana@x.org").print()\nSmtplib.quotedata("a\\n.b").repr().print()'
    assert _printed(source, capsys) == "<ana@x.org>\n'a\\r\\n..b'\n"


def test_a_session_sends_mail(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        "smtp.ehlo().print()\n"
        "smtp.does_esmtp.print()\n"
        'smtp.has_extn("auth").print()\n'
        "smtp.esmtp_features.print()\n"
        'smtp.login("ana", "secret").print()\n'
        'smtp.sendmail("ana@x.org", ["bo@x.org", "nobody@x.org"], "Subject: hi\\n\\nhello").print()\n'
        "smtp.local_hostname.print()\n"
        "smtp.quit().print()\n"
    )
    assert _printed(source, capsys) == (
        "250 b'poop.test\\nAUTH PLAIN\\nSIZE 1000'\n"
        "True\n"
        "True\n"
        "{'auth': ' PLAIN', 'size': '1000'}\n"
        "235 b'welcome'\n"
        "{'nobody@x.org': (550, b'no such user')}\n"
        "client.test\n"
        "221 b'bye'\n"
    )
    assert server.lines.count("data") == 1


def test_a_session_sends_an_email_message(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        "msg = Email.message.EmailMessage()\n"
        'msg.at_put("From", "ana@x.org")\n'
        'msg.at_put("To", "bo@x.org")\n'
        'msg.at_put("Subject", "hi")\n'
        'msg.set_content("hello")\n'
        "With(lambda: "
        + _session(server).split(" = ", 1)[1].strip()
        + ").do(lambda smtp: smtp.send_message(msg)).print()\n"
    )
    assert _printed(source, capsys) == "{}\n"
    assert "rcpt to:<bo@x.org>" in server.lines
    assert server.lines[-1] == "QUIT"


def test_every_command_is_a_message(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        'smtp.helo("me").print()\n'
        "smtp.helo_resp.print()\n"
        "smtp.ehlo_resp.print()\n"
        "smtp.ehlo_or_helo_if_needed().print()\n"
        'smtp.verify("ana").print()\n'
        'smtp.expn("list").print()\n'
        'smtp.mail("ana@x.org").print()\n'
        'smtp.rcpt("bo@x.org").print()\n'
        'smtp.data(b"hello").print()\n'
        'smtp.docmd("NOOP").print()\n'
        'smtp.putcmd("RSET").print()\n'
        "smtp.getreply().print()\n"
        'smtp.send("NOOP\\r\\n").print()\n'
        "smtp.getreply().print()\n"
        "smtp.rset().print()\n"
        "smtp.noop().print()\n"
        "smtp.set_debuglevel(0).print()\n"
        "smtp.timeout.print()\n"
        "smtp.print()\n"
        "smtp.close().print()\n"
    )
    assert _printed(source, capsys) == (
        "250 b'poop.test'\n"
        "b'poop.test'\n"
        "None\n"
        "None\n"
        "252 b'cannot verify'\n"
        "502 b'not here'\n"
        "250 b'sender ok'\n"
        "250 b'recipient ok'\n"
        "250 b'queued'\n"
        "250 b'ok'\n"
        "None\n"
        "250 b'ok'\n"
        "None\n"
        "250 b'ok'\n"
        "250 b'ok'\n"
        "250 b'ok'\n"
        "None\n"
        "5\n"
        "<SMTP>\n"
        "None\n"
    )


def test_auth_answers_the_challenge_with_a_block(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        "smtp.ehlo()\n"
        'smtp.auth("PLAIN", lambda challenge=None: "\\0ana\\0secret").print()\n'
    )
    assert _printed(source, capsys) == "235 b'welcome'\n"


@pytest.mark.parametrize(
    ("send", "caught", "printed"),
    [
        (
            'smtp.login("ana", "wrong")',
            "Smtplib.SMTPAuthenticationError",
            "SMTPAuthenticationError 535 b'denied'",
        ),
        (
            'smtp.sendmail("bad@x.org", "bo@x.org", "hi")',
            "Smtplib.SMTPSenderRefused",
            "SMTPSenderRefused 550 bad@x.org",
        ),
        (
            'smtp.sendmail("ana@x.org", "nobody@x.org", "hi")',
            "Smtplib.SMTPRecipientsRefused",
            "SMTPRecipientsRefused {'nobody@x.org': (550, b'no such user')}",
        ),
        (
            'smtp.sendmail("ana@x.org", "bo@x.org", "reject")',
            "Smtplib.SMTPResponseException",
            "SMTPDataError 554 b'rejected'",
        ),
        (
            "smtp.starttls()",
            "Smtplib.SMTPException",
            "SMTPNotSupportedError STARTTLS extension not supported by server.",
        ),
    ],
)
def test_a_refusal_is_caught_as_its_mirror(
    server: LineServer,
    capsys: pytest.CaptureFixture[str],
    send: str,
    caught: str,
    printed: str,
) -> None:
    fields = {
        "Smtplib.SMTPAuthenticationError": "e.smtp_code, e.smtp_error",
        "Smtplib.SMTPSenderRefused": "e.smtp_code, e.sender",
        "Smtplib.SMTPRecipientsRefused": "e.recipients",
        "Smtplib.SMTPResponseException": "e.smtp_code, e.smtp_error",
        "Smtplib.SMTPException": "e.message()",
    }[caught]
    source = _session(server) + (
        f"Try(lambda: {send}).except_({caught}, "
        f"lambda e: [e.kind().name(), {fields}].print()).run()\n"
    )
    assert _printed(source, capsys) == printed + "\n"


def test_a_session_after_quit_is_disconnected(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _session(server) + (
        "smtp.quit()\n"
        "Try(lambda: smtp.noop()).except_(Smtplib.SMTPServerDisconnected, "
        "lambda e: e.message().print()).run()\n"
        "Try(lambda: smtp.noop()).except_(OSError, lambda e: e.kind().name().print()).run()\n"
    )
    assert (
        _printed(source, capsys)
        == "please run connect() first\nSMTPServerDisconnected\n"
    )


def test_a_session_connects_later(
    server: LineServer, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        "smtp = Smtplib.SMTP()\n"
        f'smtp.connect("127.0.0.1", {server.port}).print()\n'
        "smtp.quit()\n"
    )
    assert _printed(source, capsys) == "220 b'poop.test ESMTP'\n"


def test_a_refused_connection_is_an_os_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f'Try(lambda: Smtplib.SMTP("127.0.0.1", {free_port()}))'
        ".except_(OSError, lambda e: e.kind().name().print()).run()\n"
    )
    assert _printed(source, capsys) == "ConnectionRefusedError\n"


def test_tls_is_spoken_to_a_server_that_does_not(server: LineServer) -> None:
    assert "SSL" in _refusal(f'Smtplib.SMTP_SSL("127.0.0.1", {server.port}, timeout=5)')


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("Smtplib.SMTP(5)", "#SMTP's host must be a str, got an int"),
        ('Smtplib.SMTP("", "x")', "#SMTP's port must be an int"),
        ('Smtplib.SMTP("", 0, 5)', "#SMTP's local_hostname must be a str, got an int"),
        (
            'Smtplib.SMTP(source_address=("h",))',
            "#SMTP's source_address must be a (str, int) tuple",
        ),
        (
            "Smtplib.SMTP_SSL(context=1)",
            "#SMTP_SSL's context must be an SSLContext or none, got an int",
        ),
        ("Smtplib.quoteaddr(1)", "#quoteaddr's addrstring must be a str, got an int"),
        ("Smtplib.quotedata(1)", "#quotedata's data must be a str, got an int"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert message in _refusal(send)


@pytest.mark.parametrize(
    ("send", "message"),
    [
        (
            "smtp.sendmail(1, [], 'x')",
            "#sendmail's from_addr must be a str, got an int",
        ),
        (
            'smtp.sendmail("a", [1], "x")',
            "#sendmail's to_addrs must be a str or a list of strs",
        ),
        (
            'smtp.sendmail("a", "b", 1)',
            "#sendmail's msg must be a str or a bytes, got an int",
        ),
        (
            'smtp.sendmail("a", "b", "x", "o")',
            "#sendmail's mail_options must be a list of strs",
        ),
        ('smtp.send_message("x")', "#send_message's msg must be a Message, got a str"),
        ("smtp.auth('PLAIN', 5)", "#auth expects a block over a challenge, got an int"),
        (
            "smtp.starttls(context=1)",
            "#starttls's context must be an SSLContext or none, got an int",
        ),
        ("smtp.login(1, 'p')", "#login's user must be a str, got an int"),
        ("smtp.set_debuglevel('x')", "#set_debuglevel's debuglevel must be an int"),
    ],
)
def test_a_session_refuses_a_wrong_kind(
    server: LineServer, send: str, message: str
) -> None:
    assert message in _refusal(_session(server) + send)


def test_a_name_login_sets_is_not_understood_before_it() -> None:
    refusal = _refusal("Smtplib.SMTP().user")
    assert "SMTP does not understand #user" in refusal
    assert "did you mean #user?" not in refusal


def test_a_challenge_is_a_bytes() -> None:
    assert "#auth_login's challenge must be a bytes or none, got a str" in _refusal(
        'Smtplib.SMTP().auth_login("x")'
    )


def test_a_generator_of_recipients_is_refused_before_the_server_hears_of_it(
    server: LineServer,
) -> None:
    """Python tells the server of them, then fails counting a generator."""
    source = _session(server) + 'smtp.sendmail("a@x", ["b@x"].map(lambda a: a), "hi")'
    assert "#sendmail's to_addrs must be a str or a list of strs" in _refusal(source)
    assert not [line for line in server.lines if line.lower().startswith("mail")]
