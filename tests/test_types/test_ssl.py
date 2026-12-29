import ftplib
import http.server
import ssl
import threading
import time
import urllib.error
import urllib.request
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.ftplib_ import FTP_TLS
from poop.types.none import none
from poop.types.ssl_ import Ssl, a_context
from tests._servers import TLS, LineServer, free_port, server_context

if TYPE_CHECKING:
    from collections.abc import Iterator

CA = TLS / "ca.pem"
CERT = TLS / "localhost.pem"
KEY = TLS / "localhost.key"

# `ssl` has no `__all__`. These are the names a program configuring a context
# reaches for; the rest are below, each with why it is left out.
_MIRRORED = {
    "create_default_context",
    "get_default_verify_paths",
    "DER_cert_to_PEM_cert",
    "PEM_cert_to_DER_cert",
    "SSLContext",
    "Purpose",
    "VerifyMode",
    "TLSVersion",
    "PROTOCOL_TLS",
    "PROTOCOL_SSLv23",
    "PROTOCOL_TLSv1",
    "PROTOCOL_TLSv1_1",
    "PROTOCOL_TLSv1_2",
    "PROTOCOL_TLS_CLIENT",
    "PROTOCOL_TLS_SERVER",
    "CERT_NONE",
    "CERT_OPTIONAL",
    "CERT_REQUIRED",
    "SSLError",
    "SSLZeroReturnError",
    "SSLWantReadError",
    "SSLWantWriteError",
    "SSLSyscallError",
    "SSLEOFError",
    "SSLCertVerificationError",
    "CertificateError",
    "HAS_SNI",
    "HAS_ALPN",
    "HAS_TLSv1_3",
    "OPENSSL_VERSION",
    "OPENSSL_VERSION_NUMBER",
    "OPENSSL_VERSION_INFO",
    "PEM_HEADER",
    "PEM_FOOTER",
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(kind: str, send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def _client() -> str:
    return f'Ssl.create_default_context(cafile="{CA}")'


class _Hello(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"hello over tls")

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 — Python's name
        pass


@pytest.fixture
def https() -> Iterator[int]:
    """A native HTTPS server on the loopback address, presenting `localhost.pem`."""
    server = http.server.ThreadingHTTPSServer(
        ("127.0.0.1", 0), _Hello, certfile=str(CERT), keyfile=str(KEY)
    )
    thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
    thread.start()
    try:
        yield server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()


def test_ssl_mirrors_the_names_it_lists() -> None:
    assert {name for name in vars(Ssl) if is_message(name)} == _MIRRORED
    assert all(hasattr(ssl, name) for name in _MIRRORED)


def test_ssl_is_named_ssl(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Ssl.name().print()", capsys) == "Ssl\n"


def test_ssl_has_no_instances() -> None:
    assert (
        "TypeError: Ssl has no instances — send its functions to the class, "
        "as in Ssl.create_default_context()"
    ) in _refusal("Ssl()")


def test_ssl_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Ssl = 1")


def test_a_default_context_verifies_the_server(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "c = Ssl.create_default_context()\n"
        "c.print()\n"
        "(c.verify_mode == Ssl.CERT_REQUIRED).print()\n"
        "c.check_hostname.print()\n"
        "(c.protocol == Ssl.PROTOCOL_TLS_CLIENT).print()\n"
        "(c.minimum_version == Ssl.TLSVersion.TLSv1_2).print()\n"
    )
    assert _printed(source, capsys) == "<SSLContext client>\nTrue\nTrue\nTrue\nTrue\n"


def test_a_client_context_turns_verification_off_as_python_s_does(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "c = Ssl.create_default_context()\n"
        "c.check_hostname = False\n"
        "c.verify_mode = Ssl.CERT_NONE\n"
        "c.check_hostname.print()\n"
        "c.verify_mode.name.print()\n"
        "c.verify_mode = Ssl.CERT_OPTIONAL\n"
        "c.verify_mode.name.print()\n"
    )
    assert _printed(source, capsys) == "False\nCERT_NONE\nCERT_OPTIONAL\n"


def test_cert_none_while_check_hostname_is_on_is_ssl_s_value_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    send = 'Ssl.create_default_context().set_attr("verify_mode", Ssl.CERT_NONE)'
    assert _caught("ValueError", send, capsys) == (
        "Cannot set verify_mode to CERT_NONE when check_hostname is enabled.\n"
    )


def test_check_hostname_turned_on_raises_cert_none_to_cert_required(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "c = Ssl.SSLContext(Ssl.PROTOCOL_TLS_SERVER)\n"
        "c.check_hostname.print()\n"
        "c.check_hostname = True\n"
        "c.verify_mode.name.print()\n"
    )
    assert _printed(source, capsys) == "False\nCERT_REQUIRED\n"


def test_a_server_context_may_ask_for_a_client_certificate(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "s = Ssl.SSLContext(Ssl.PROTOCOL_TLS_SERVER)\n"
        "(s.verify_mode == Ssl.CERT_NONE).print()\n"
        "s.verify_mode = Ssl.CERT_OPTIONAL\n"
        "(s.verify_mode == Ssl.CERT_OPTIONAL).print()\n"
        "s.print()\n"
    )
    assert _printed(source, capsys) == "True\nTrue\n<SSLContext server>\n"


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_a_deprecated_version_or_any_cipher_string_is_taken(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "c = Ssl.create_default_context()\n"
        "c.minimum_version = Ssl.TLSVersion.TLSv1\n"
        "c.maximum_version = Ssl.TLSVersion.TLSv1_1\n"
        "c.minimum_version.name.print()\n"
        "c.maximum_version.name.print()\n"
        'c.set_ciphers("ALL:@SECLEVEL=0")\n'
        "c.security_level.print()\n"
        "Ssl.TLSVersion.SSLv3.name.print()\n"
    )
    assert _printed(source, capsys) == "TLSv1\nTLSv1_1\n0\nSSLv3\n"


def test_a_deprecated_version_warns_as_python_s_does(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Warnings.simplefilter("error")\n'
        "c = Ssl.create_default_context()\n"
        'Try(lambda: c.set_attr("minimum_version", Ssl.TLSVersion.TLSv1))'
        ".except_(DeprecationWarning, lambda e: e.message().print()).run()\n"
        "Try(lambda: Ssl.SSLContext())"
        ".except_(DeprecationWarning, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "ssl.TLSVersion.TLSv1 is deprecated\n"
        "ssl.SSLContext() without protocol argument is deprecated.\n"
    )


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_every_protocol_python_has_builds_a_context(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Ssl.SSLContext().print()\n"
        "Ssl.SSLContext(Ssl.PROTOCOL_TLSv1_2).print()\n"
        "Ssl.SSLContext(Ssl.PROTOCOL_TLSv1).check_hostname.print()\n"
        "Ssl.SSLContext(Ssl.PROTOCOL_TLSv1_1).verify_mode.name.print()\n"
        "(Ssl.PROTOCOL_SSLv23 == Ssl.PROTOCOL_TLS).print()\n"
        "Ssl.PROTOCOL_SSLv23.name.print()\n"
    )
    assert _printed(source, capsys) == (
        "<SSLContext PROTOCOL_TLS>\n<SSLContext PROTOCOL_TLSv1_2>\n"
        "False\nCERT_NONE\nTrue\nPROTOCOL_TLS\n"
    )


def test_versions_are_set_from_tls_version(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "c = Ssl.create_default_context()\n"
        "c.minimum_version = Ssl.TLSVersion.TLSv1_3\n"
        "c.maximum_version = Ssl.TLSVersion.MAXIMUM_SUPPORTED\n"
        "c.minimum_version.name.print()\n"
        "c.maximum_version.name.print()\n"
        "(c.security_level >= 0).print()\n"
    )
    assert _printed(source, capsys) == "TLSv1_3\nMAXIMUM_SUPPORTED\nTrue\n"


def test_a_private_authority_is_trusted_by_loading_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f"c = {_client()}\n"
        "c.get_ca_certs().len().print()\n"
        'c.cert_store_stats().at("x509_ca").print()\n'
        'c.get_ca_certs().at(0).at("subject").print()\n'
        f'd = Ssl.create_default_context(cadata=Path("{CA}").read_text())\n'
        "d.get_ca_certs().len().print()\n"
    )
    assert _printed(source, capsys) == ("1\n1\n(('commonName', 'POOP test CA'),)\n1\n")


def test_a_server_context_loads_its_chain(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "s = Ssl.create_default_context(Ssl.Purpose.CLIENT_AUTH)\n"
        f's.load_cert_chain(Path("{CERT}"), Path("{KEY}"))\n'
        's.set_alpn_protocols(["http/1.1"])\n'
        's.set_ciphers("ECDHE+AESGCM")\n'
        "(s.get_ciphers().len() > 0).print()\n"
        "(s.protocol == Ssl.PROTOCOL_TLS_SERVER).print()\n"
        "s.load_default_certs(Ssl.Purpose.CLIENT_AUTH)\n"
        "s.set_default_verify_paths()\n"
        "Ssl.Purpose.SERVER_AUTH.value.print()\n"
    )
    assert _printed(source, capsys) == "True\nTrue\nserverAuth\n"


def test_a_certificate_is_converted_between_pem_and_der(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f'pem = Path("{CA}").read_text()\n'
        "der = Ssl.PEM_cert_to_DER_cert(pem)\n"
        "(Ssl.DER_cert_to_PEM_cert(der).strip() == pem.strip()).print()\n"
        "Ssl.PEM_HEADER.print()\n"
    )
    assert _printed(source, capsys) == "True\n-----BEGIN CERTIFICATE-----\n"


def test_the_default_verify_paths_are_a_named_tuple(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "Ssl.get_default_verify_paths().openssl_cafile_env.print()"
    assert _printed(source, capsys) == "SSL_CERT_FILE\n"


def test_the_constants_are_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Ssl.OPENSSL_VERSION.print()\n"
        "Ssl.HAS_SNI.print()\n"
        "(Ssl.OPENSSL_VERSION_INFO.len()).print()\n"
        "(Ssl.CertificateError == Ssl.SSLCertVerificationError).print()\n"
    )
    assert (
        _printed(source, capsys) == f"{ssl.OPENSSL_VERSION}\n{ssl.HAS_SNI}\n5\nTrue\n"
    )


def test_a_bad_certificate_is_an_ssl_error(capsys: pytest.CaptureFixture[str]) -> None:
    send = 'Ssl.create_default_context(cadata="junk")'
    out = _caught("Ssl.SSLError", send, capsys)
    assert out.startswith("no start line: cadata does not contain a certificate")


def test_a_missing_file_is_file_not_found(capsys: pytest.CaptureFixture[str]) -> None:
    send = 'Ssl.create_default_context(cafile="no-such-ca.pem")'
    assert _caught("FileNotFoundError", send, capsys) == "No such file or directory\n"


def test_ssl_error_answers_its_fields(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Try(lambda: Ssl.create_default_context(cadata="junk"))'
        ".except_(OSError, lambda e: (e.library.print(), e.class_().print())).run()"
    )
    assert _printed(source, capsys) == "None\nSSLError\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        (
            "Ssl.SSLContext(16)",
            "#SSLContext's protocol must be one of the Ssl.PROTOCOL_ constants, "
            "got an int — as in Ssl.SSLContext(Ssl.PROTOCOL_TLS_CLIENT)",
        ),
        (
            "Ssl.create_default_context().check_hostname = 'yes'",
            "#check_hostname's value must be a bool, got a str",
        ),
        (
            "Ssl.create_default_context(1)",
            "#create_default_context's purpose must be a member of Ssl.Purpose, "
            "got an int",
        ),
        (
            "Ssl.create_default_context(cafile=1)",
            "#create_default_context's cafile must be a str or a path, got an int",
        ),
        (
            "Ssl.create_default_context(cadata=1)",
            "#create_default_context's cadata must be a str of PEM, a bytes of DER "
            "or none, got an int",
        ),
        (
            "Ssl.create_default_context().load_verify_locations()",
            "#load_verify_locations needs a cafile, a capath or a cadata",
        ),
        (
            "Ssl.create_default_context().load_cert_chain(1)",
            "#load_cert_chain's certfile must be a str or a path, got an int",
        ),
        (
            'Ssl.create_default_context().load_cert_chain("c", password=1)',
            "#load_cert_chain's password must be a str, a bytes or none, got an int",
        ),
        (
            "Ssl.create_default_context().set_ciphers(1)",
            "#set_ciphers's ciphers must be a str, got an int",
        ),
        (
            "Ssl.create_default_context().set_alpn_protocols(1)",
            "#set_alpn_protocols's alpn_protocols must be a list of strs, got an int",
        ),
        (
            'Ssl.create_default_context().get_ca_certs("x")',
            "#get_ca_certs's binary_form must be a bool, got a str",
        ),
        (
            "Ssl.create_default_context().verify_mode = 2",
            "#verify_mode's value must be a member of Ssl.VerifyMode, got an int",
        ),
        (
            "Ssl.create_default_context().minimum_version = 771",
            "#minimum_version's value must be a member of Ssl.TLSVersion, got an int",
        ),
        (
            "Ssl.DER_cert_to_PEM_cert(1)",
            "#DER_cert_to_PEM_cert's der_cert_bytes must be a bytes-like object, got an int",
        ),
        (
            "Ssl.PEM_cert_to_DER_cert(1)",
            "#PEM_cert_to_DER_cert's pem_cert_string must be a str, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert message in _refusal(send)


def test_import_ssl_names_ssl() -> None:
    with pytest.raises(ValidationError, match="ssl is already in scope as Ssl"):
        Interpreter().run_source("import ssl")


# --- the clients and servers that take a context ---


def test_https_connection_trusts_a_loaded_authority(
    https: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'conn = Http.client.HTTPSConnection("localhost", {https}, '
        f"context={_client()}, timeout=5)\n"
        'conn.request("GET", "/")\n'
        "conn.getresponse().read().print()\n"
        "conn.close()\n"
    )
    assert _printed(source, capsys) == "b'hello over tls'\n"


def test_https_connection_refuses_an_unknown_authority(
    https: int, capsys: pytest.CaptureFixture[str]
) -> None:
    send = (
        f'Http.client.HTTPSConnection("localhost", {https}, '
        'context=Ssl.create_default_context(), timeout=5).request("GET", "/")'
    )
    out = _caught("Ssl.SSLCertVerificationError", send, capsys)
    assert "certificate verify failed" in out


@pytest.mark.parametrize(
    "send",
    [
        'Http.client.HTTPSConnection("localhost", {port}, timeout=5)'
        '.request("GET", "/")',
        'Urllib.request.urlopen("https://localhost:{port}/", timeout=5)',
    ],
)
def test_http_given_no_context_verifies_as_python_s_does(
    https: int, send: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """`http.client` and `urllib` fall back on a verifying context."""
    source = (
        f"Try(lambda: {send.format(port=https)})"
        ".except_(Ssl.SSLCertVerificationError, lambda e: e.verify_message.print())"
        ".except_(Urllib.error.URLError, lambda e: e.reason.verify_message.print())"
        ".run()"
    )
    assert "unable to get local issuer certificate" in _printed(source, capsys)


def test_an_unverifying_context_talks_to_an_unknown_authority(
    https: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        "c = Ssl.create_default_context()\n"
        "c.check_hostname = False\n"
        "c.verify_mode = Ssl.CERT_NONE\n"
        f'Urllib.request.urlopen("https://localhost:{https}/", timeout=5, '
        "context=c).read().print()\n"
    )
    assert _printed(source, capsys) == "b'hello over tls'\n"


def test_a_client_given_no_context_leaves_the_default_to_its_module() -> None:
    assert a_context(none, "POP3_SSL") is None


def test_ftp_tls_given_no_context_takes_ftplib_s_own() -> None:
    native = FTP_TLS()._native
    assert isinstance(native, ftplib.FTP_TLS)
    assert native.context.verify_mode == ssl.CERT_NONE
    assert not native.context.check_hostname


def test_urlopen_takes_a_context(
    https: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'Urllib.request.urlopen("https://localhost:{https}/", timeout=5, '
        f"context={_client()}).read().print()"
    )
    assert _printed(source, capsys) == "b'hello over tls'\n"


def test_urlopen_raises_the_verification_failure_as_its_reason(
    https: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'Try(lambda: Urllib.request.urlopen("https://localhost:{https}/", '
        "timeout=5, context=Ssl.create_default_context()))"
        ".except_(Urllib.error.URLError, "
        "lambda e: e.reason.is_instance(Ssl.SSLCertVerificationError).print()).run()"
    )
    assert _printed(source, capsys) == "True\n"


def test_https_server_serves_with_its_certificate(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    answered: list[bytes] = []

    def client() -> None:
        context = ssl.create_default_context(cafile=str(CA))
        for _ in range(100):
            try:
                with urllib.request.urlopen(
                    f"https://localhost:{port}/", context=context, timeout=5
                ) as response:
                    answered.append(response.read())
                    return
            except urllib.error.URLError:
                time.sleep(0.05)

    thread = threading.Thread(target=client, daemon=True)
    thread.start()
    source = (
        "class Hello(Http.server.BaseHTTPRequestHandler):\n"
        "    def do_GET(self):\n"
        "        self.send_response(200)\n"
        "        self.end_headers()\n"
        '        self.wfile.write(b"served over tls")\n'
        "    def log_message(self, format, *args):\n"
        "        return None\n"
        f'server = Http.server.HTTPSServer(("127.0.0.1", {port}), Hello, '
        f'certfile="{CERT}", keyfile=Path("{KEY}"), alpn_protocols=["http/1.1"])\n'
        "server.print()\n"
        "server.handle_request()\n"
        "server.server_close()\n"
    )
    assert _printed(source, capsys) == f"<HTTPSServer 127.0.0.1:{port}>\n"
    thread.join(5)
    assert answered == [b"served over tls"]


@pytest.mark.parametrize(
    ("send", "message"),
    [
        (
            'Http.server.HTTPSServer(("127.0.0.1", 0), '
            "Http.server.BaseHTTPRequestHandler)",
            "#HTTPSServer's certfile is required",
        ),
        (
            'Http.server.ThreadingHTTPSServer(("127.0.0.1", 0), '
            "Http.server.BaseHTTPRequestHandler, certfile=1)",
            "#ThreadingHTTPSServer's certfile must be a str or a path, got an int",
        ),
        (
            'Http.server.HTTPSServer(("127.0.0.1", 0), '
            'Http.server.BaseHTTPRequestHandler, certfile="c", alpn_protocols=1)',
            "#HTTPSServer's alpn_protocols must be a list of strs, got an int",
        ),
    ],
)
def test_https_server_refuses_a_wrong_kind(send: str, message: str) -> None:
    assert message in _refusal(send)


def test_https_server_with_a_missing_certificate_is_file_not_found(
    capsys: pytest.CaptureFixture[str],
) -> None:
    send = (
        'Http.server.HTTPSServer(("127.0.0.1", 0), '
        'Http.server.BaseHTTPRequestHandler, certfile="no-such-cert.pem")'
    )
    assert _caught("FileNotFoundError", send, capsys).startswith(
        "No such file or directory"
    )


@pytest.fixture
def pop3s() -> Iterator[LineServer]:
    def script(_line: str, _session: object) -> bytes:
        return b"+OK bye\r\n"

    with LineServer(b"+OK ready\r\n", script, server_context()) as running:
        yield running


# Given no context, `poplib`, `smtplib` and `imaplib` fall back on
# `ssl._create_stdlib_context`, which checks no certificate: the server's,
# signed by an authority the system does not trust, is taken, as in Python.
_CONTEXTS = pytest.mark.parametrize(
    "context", ["", f", context={_client()}"], ids=["no context", "a context"]
)


@_CONTEXTS
def test_pop3_ssl_takes_a_context_or_none(
    pop3s: LineServer, context: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'pop = Poplib.POP3_SSL("localhost", {pop3s.port}, timeout=5{context})\n'
        "pop.getwelcome().print()\n"
        "pop.quit()\n"
    )
    assert _printed(source, capsys) == "b'+OK ready'\n"


@pytest.mark.parametrize(
    "send",
    [
        'Poplib.POP3_SSL("localhost", {port}, timeout=5, context={context})',
        'Smtplib.SMTP_SSL("localhost", {port}, timeout=5, context={context})',
        'Imaplib.IMAP4_SSL("localhost", {port}, timeout=5, ssl_context={context})',
    ],
)
def test_a_verifying_context_refuses_an_unknown_authority(
    pop3s: LineServer, send: str, capsys: pytest.CaptureFixture[str]
) -> None:
    send = send.format(port=pop3s.port, context="Ssl.create_default_context()")
    out = _caught("Ssl.SSLCertVerificationError", send, capsys)
    assert "certificate verify failed" in out


@_CONTEXTS
def test_smtp_ssl_takes_a_context_or_none(
    context: str, capsys: pytest.CaptureFixture[str]
) -> None:
    def script(_line: str, _session: object) -> bytes:
        return b"221 bye\r\n"

    with LineServer(b"220 ready\r\n", script, server_context()) as server:
        source = (
            f'smtp = Smtplib.SMTP_SSL("localhost", {server.port}, timeout=5'
            f"{context})\n"
            "smtp.quit().print()\n"
        )
        assert _printed(source, capsys) == "221 b'bye'\n"


@pytest.mark.parametrize(
    "context", ["", f", ssl_context={_client()}"], ids=["no context", "a context"]
)
def test_imap4_ssl_takes_an_ssl_context_or_none(
    context: str, capsys: pytest.CaptureFixture[str]
) -> None:
    def script(line: str, _session: object) -> bytes:
        tag = line.split(" ", 1)[0]
        if "CAPABILITY" in line:
            return b"* CAPABILITY IMAP4rev1\r\n" + tag.encode() + b" OK done\r\n"
        return b"* BYE\r\n" + tag.encode() + b" OK bye\r\n"

    with LineServer(b"* OK ready\r\n", script, server_context()) as server:
        source = (
            f'imap = Imaplib.IMAP4_SSL("localhost", {server.port}, timeout=5'
            f"{context})\n"
            "imap.welcome.print()\n"
            "imap.logout()\n"
        )
        assert _printed(source, capsys) == "b'* OK ready'\n"


def test_ftp_tls_and_server_proxy_take_a_context(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f"c = {_client()}\n"
        "Ftplib.FTP_TLS(context=c).class_name().print()\n"
        'Xmlrpc.client.ServerProxy("https://localhost:1/", context=c)'
        ".class_name().print()\n"
    )
    assert _printed(source, capsys) == "FTP_TLS\nServerProxy\n"


def test_a_context_loads_an_authority_after_it_is_built(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "c = Ssl.SSLContext(Ssl.PROTOCOL_TLS_CLIENT)\n"
        "c.get_ca_certs().len().print()\n"
        f'c.load_verify_locations("{CA}").print()\n'
        'c.get_ca_certs().at(0).at("subject").print()\n'
        f'c.load_verify_locations(cadata=Path("{CA}").read_text())\n'
        'c.cert_store_stats().at("x509_ca").print()\n'
    )
    assert _printed(source, capsys) == (
        "0\nNone\n(('commonName', 'POOP test CA'),)\n1\n"
    )


def test_a_chain_takes_a_password_its_key_does_not_need(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The key is not encrypted, so OpenSSL never asks for the password.
    source = (
        "s = Ssl.SSLContext(Ssl.PROTOCOL_TLS_SERVER)\n"
        f's.load_cert_chain("{CERT}", "{KEY}", "unused").print()\n'
        f's.load_cert_chain("{CERT}", "{KEY}", password=b"unused").print()\n'
    )
    assert _printed(source, capsys) == "None\nNone\n"
