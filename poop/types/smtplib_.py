"""`Smtplib`, the injected class that mirrors Python's `smtplib` module.

Built as `Poplib` is
(`doc/adr/0172-smtplib-is-an-injected-class-mirroring-the-smtplib-module.md`):
an `SMTP` session reaches the network as Python's does (ADR 139), and its
commands are messages under their names. A reply is a `(code, bytes)` tuple,
as in Python. `send_message` takes the `Message` `Email` builds (ADR 145).
`SMTP_SSL` and `starttls` take an `Ssl` context; given none, they use
`smtplib`'s own default, which checks no certificate (ADR 221).
"""

import smtplib
from collections.abc import Collection
from typing import TYPE_CHECKING, Any, Never, Self, final

from poop.types import mirrors
from poop.types._argument import a_block, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._error_fields import built
from poop.types._hooked import past
from poop.types._live import live
from poop.types._network import (
    a_source,
    a_str,
    a_str_or_bytes,
    an_optional_str,
    answer,
    refuse_instances,
)
from poop.types._raw import _faithful
from poop.types._session import a_limit, a_truth, asking, seconds
from poop.types._settings import Setting, opened
from poop.types._unwrap import _is_absent
from poop.types.boolean import false, to_boolean
from poop.types.bytes import Bytes
from poop.types.email_ import Message
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.ssl_ import a_context
from poop.types.string import Str
from poop.types.urllib_request import _kind, _timeout

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.dict import Dict
    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple

SMTPException = module_mirror(smtplib.SMTPException, "OSError")
SMTPNotSupportedError = module_mirror(smtplib.SMTPNotSupportedError, SMTPException)
SMTPServerDisconnected = module_mirror(smtplib.SMTPServerDisconnected, SMTPException)


def _response(native: type[BaseException], *more: str) -> dict[str, object]:
    return built(native, "smtp_code", "smtp_error", *more)


SMTPResponseException = module_mirror(
    smtplib.SMTPResponseException,
    SMTPException,
    _response(smtplib.SMTPResponseException),
)
SMTPSenderRefused = module_mirror(
    smtplib.SMTPSenderRefused,
    SMTPResponseException,
    _response(smtplib.SMTPSenderRefused, "sender"),
)
SMTPRecipientsRefused = module_mirror(
    smtplib.SMTPRecipientsRefused,
    SMTPException,
    built(smtplib.SMTPRecipientsRefused, "recipients"),
)
SMTPDataError = module_mirror(
    smtplib.SMTPDataError, SMTPResponseException, _response(smtplib.SMTPDataError)
)
SMTPConnectError = module_mirror(
    smtplib.SMTPConnectError,
    SMTPResponseException,
    _response(smtplib.SMTPConnectError),
)
SMTPHeloError = module_mirror(
    smtplib.SMTPHeloError, SMTPResponseException, _response(smtplib.SMTPHeloError)
)
SMTPAuthenticationError = module_mirror(
    smtplib.SMTPAuthenticationError,
    SMTPResponseException,
    _response(smtplib.SMTPAuthenticationError),
)

_ERRORS: dict[type, object] = {
    smtplib.SMTPNotSupportedError: SMTPNotSupportedError,
    smtplib.SMTPServerDisconnected: SMTPServerDisconnected,
    smtplib.SMTPSenderRefused: SMTPSenderRefused,
    smtplib.SMTPRecipientsRefused: SMTPRecipientsRefused,
    smtplib.SMTPDataError: SMTPDataError,
    smtplib.SMTPConnectError: SMTPConnectError,
    smtplib.SMTPHeloError: SMTPHeloError,
    smtplib.SMTPAuthenticationError: SMTPAuthenticationError,
    smtplib.SMTPResponseException: SMTPResponseException,
    smtplib.SMTPException: SMTPException,
}


def _strs(value: object) -> list[str] | None:
    """The strs a collection holds, `None` for any other value.

    A generator is one: Python counts the addresses it was given, and refuses
    one after it has told the server of them.
    """
    if not isinstance(value, Collection) or isinstance(value, (Str, Bytes)):
        return None
    items = [to_python(item) for item in value]
    strs = [item for item in items if isinstance(item, str)]
    return strs if len(strs) == len(items) else None


def _addresses(value: object, selector: str, role: str) -> str | list[str]:
    """One address as a `str`, or several as a collection of them."""
    native = _faithful(value)
    if isinstance(native, str):
        return native
    several = _strs(value)
    if several is not None:
        return several
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a list of strs, got {_kind(value)}"
    )


def _options(value: object, selector: str, role: str) -> list[str]:
    several = _strs(value)
    if several is not None:
        return several
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a list of strs, got {_kind(value)}"
    )


def _challenge(value: object, selector: str) -> bytes | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s challenge must be a bytes or none, got {_kind(value)}"
    )


def _message(value: object, selector: str) -> Any:  # noqa: ANN401 — an email message
    if isinstance(value, Message):
        return value._native
    raise mirrors.TypeError(
        f"#{selector}'s msg must be a Message, got {_kind(value)} — Email builds one"
    )


def _a_number(value: object, name: str) -> int:
    return an_int(value, name, "value")


def _a_text(value: object, name: str) -> str:
    return a_str(value, name, "value")


# What a native session sends itself, which a program's class may override.
_HOOKS = asking(
    (
        "set_debuglevel",
        "connect",
        "helo",
        "ehlo",
        "ehlo_or_helo_if_needed",
        "has_extn",
        "help",
        "verify",
        "vrfy",
        "login",
        "auth",
        "auth_cram_md5",
        "auth_plain",
        "auth_login",
        "starttls",
        "sendmail",
        "send_message",
        "docmd",
        "putcmd",
        "getreply",
        "send",
        "mail",
        "rcpt",
        "data",
        "expn",
        "rset",
        "noop",
        "quit",
        "close",
    )
)


class SMTP(Object, name="SMTP"):
    """A session with a mail server: `Smtplib.SMTP("mail.example.com")`.

    A context manager for `With`, which sends `QUIT` when the body ends.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    def __init__(
        self,
        host: object = "",
        port: object = 0,
        local_hostname: object = None,
        timeout: object = None,
        source_address: object = None,
    ) -> None:
        answer(
            _ERRORS,
            opened(self, smtplib.SMTP, _HOOKS),
            a_str(host, "SMTP", "host"),
            an_int(port, "SMTP", "port"),
            an_optional_str(local_hostname, "SMTP", "local_hostname"),
            _timeout(timeout, "SMTP"),
            a_source(source_address, "SMTP"),
        )

    def _send(self, name: str, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — smtplib answers many kinds
        return to_poop(
            answer(_ERRORS, getattr(past(self._native), name), *args, **kwargs)
        )

    # --- attributes ---

    debuglevel = Setting("debuglevel", _a_number, Int(0))
    default_port = Setting("default_port", _a_number, Int(smtplib.SMTP_PORT))
    ehlo_msg = Setting("ehlo_msg", _a_text, Str("ehlo"))
    does_esmtp = Setting("does_esmtp", a_truth, false, lambda v: to_boolean(bool(v)))
    local_hostname = Setting("local_hostname", _a_text)
    timeout = Setting("timeout", a_limit, read=seconds)
    # What `login` keeps, and the `auth_` messages answer with.
    user = Setting("user", _a_text)
    password = Setting("password", _a_text)

    @property
    def esmtp_features(self) -> Dict:
        return live(self._native.esmtp_features)

    @property
    def ehlo_resp(self) -> object:
        return to_poop(self._native.ehlo_resp)

    @property
    def helo_resp(self) -> object:
        return to_poop(self._native.helo_resp)

    # --- the session ---

    def set_debuglevel(self, debuglevel: object) -> NoneClass:
        past(self._native).set_debuglevel(
            an_int(debuglevel, "set_debuglevel", "debuglevel")
        )
        return none

    def connect(
        self,
        host: object = "localhost",
        port: object = 0,
        source_address: object = None,
    ) -> Tuple:
        return self._send(
            "connect",
            a_str(host, "connect", "host"),
            an_int(port, "connect", "port"),
            a_source(source_address, "connect"),
        )

    def helo(self, name: object = "") -> Tuple:
        return self._send("helo", a_str(name, "helo", "name"))

    def ehlo(self, name: object = "") -> Tuple:
        return self._send("ehlo", a_str(name, "ehlo", "name"))

    def ehlo_or_helo_if_needed(self) -> NoneClass:
        self._send("ehlo_or_helo_if_needed")
        return none

    def has_extn(self, opt: Str) -> Boolean:
        return to_boolean(past(self._native).has_extn(a_str(opt, "has_extn", "opt")))

    def verify(self, address: Str) -> Tuple:
        return self._send("verify", a_str(address, "verify", "address"))

    # Python's other name for it.
    def vrfy(self, address: Str) -> Tuple:
        return self._send("vrfy", a_str(address, "vrfy", "address"))

    def help(self, args: object = "") -> Bytes:
        return self._send("help", a_str(args, "help", "args"))

    def login(
        self, user: Str, password: Str, *, initial_response_ok: object = True
    ) -> Tuple:
        return self._send(
            "login",
            a_str(user, "login", "user"),
            a_str(password, "login", "password"),
            initial_response_ok=bool(to_python(initial_response_ok)),
        )

    def auth(
        self, mechanism: Str, authobject: object, *, initial_response_ok: object = True
    ) -> Tuple:
        """`authobject` is a block over the server's challenge, `None` at first."""
        block: Callable[..., object] = a_block(
            authobject,
            "auth",
            "a block over a challenge",
            spelt="lambda challenge=None: …",
        )

        def respond(challenge: bytes | None = None) -> object:
            return to_python(
                block() if challenge is None else block(to_poop(challenge))
            )

        return self._send(
            "auth",
            a_str(mechanism, "auth", "mechanism"),
            respond,
            initial_response_ok=bool(to_python(initial_response_ok)),
        )

    def auth_plain(self, challenge: object = None) -> Str:
        return self._send("auth_plain", _challenge(challenge, "auth_plain"))

    def auth_login(self, challenge: object = None) -> object:
        return self._send("auth_login", _challenge(challenge, "auth_login"))

    def auth_cram_md5(self, challenge: object = None) -> object:
        return self._send("auth_cram_md5", _challenge(challenge, "auth_cram_md5"))

    def starttls(self, *, context: object = None) -> Tuple:
        return self._send("starttls", context=a_context(context, "starttls"))

    def sendmail(
        self,
        from_addr: Str,
        to_addrs: object,
        msg: object,
        mail_options: object = (),
        rcpt_options: object = (),
    ) -> Dict:
        return self._send(
            "sendmail",
            a_str(from_addr, "sendmail", "from_addr"),
            _addresses(to_addrs, "sendmail", "to_addrs"),
            a_str_or_bytes(msg, "sendmail", "msg"),
            _options(mail_options, "sendmail", "mail_options"),
            _options(rcpt_options, "sendmail", "rcpt_options"),
        )

    def send_message(
        self,
        msg: object,
        from_addr: object = None,
        to_addrs: object = None,
        mail_options: object = (),
        rcpt_options: object = (),
    ) -> Dict:
        return self._send(
            "send_message",
            _message(msg, "send_message"),
            an_optional_str(from_addr, "send_message", "from_addr"),
            None
            if _is_absent(to_addrs)
            else _addresses(to_addrs, "send_message", "to_addrs"),
            _options(mail_options, "send_message", "mail_options"),
            _options(rcpt_options, "send_message", "rcpt_options"),
        )

    # --- single commands ---

    def docmd(self, cmd: Str, args: object = "") -> Tuple:
        return self._send(
            "docmd", a_str(cmd, "docmd", "cmd"), a_str(args, "docmd", "args")
        )

    def putcmd(self, cmd: Str, args: object = "") -> NoneClass:
        self._send("putcmd", a_str(cmd, "putcmd", "cmd"), a_str(args, "putcmd", "args"))
        return none

    def getreply(self) -> Tuple:
        return self._send("getreply")

    def send(self, s: object) -> NoneClass:
        self._send("send", a_str_or_bytes(s, "send", "s"))
        return none

    def mail(self, sender: Str, options: object = ()) -> Tuple:
        return self._send(
            "mail",
            a_str(sender, "mail", "sender"),
            _options(options, "mail", "options"),
        )

    def rcpt(self, recip: Str, options: object = ()) -> Tuple:
        return self._send(
            "rcpt", a_str(recip, "rcpt", "recip"), _options(options, "rcpt", "options")
        )

    def data(self, msg: object) -> Tuple:
        return self._send("data", a_str_or_bytes(msg, "data", "msg"))

    def expn(self, address: Str) -> Tuple:
        return self._send("expn", a_str(address, "expn", "address"))

    def rset(self) -> Tuple:
        return self._send("rset")

    def noop(self) -> Tuple:
        return self._send("noop")

    def quit(self) -> Tuple:
        return self._send("quit")

    def close(self) -> NoneClass:
        past(self._native).close()
        return none

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        answer(_ERRORS, past(self._native).__exit__, None, None, None)

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class SMTP_SSL(SMTP, name="SMTP_SSL"):  # noqa: N801 — Python's spelling
    """A session over TLS, with the module's own context when given none."""

    __slots__ = ()

    default_port = Setting("default_port", _a_number, Int(smtplib.SMTP_SSL_PORT))

    def __init__(  # noqa: PLR0913 — Python's own parameters
        self,
        host: object = "",
        port: object = 0,
        local_hostname: object = None,
        *,
        timeout: object = None,
        source_address: object = None,
        context: object = None,
    ) -> None:
        answer(
            _ERRORS,
            opened(self, smtplib.SMTP_SSL, _HOOKS),
            a_str(host, "SMTP_SSL", "host"),
            an_int(port, "SMTP_SSL", "port"),
            an_optional_str(local_hostname, "SMTP_SSL", "local_hostname"),
            timeout=_timeout(timeout, "SMTP_SSL"),
            source_address=a_source(source_address, "SMTP_SSL"),
            context=a_context(context, "SMTP_SSL"),
        )


@final
class Smtplib(Object, name="Smtplib"):
    """Python's `smtplib`, as a class: `Smtplib.SMTP("mail.example.com")`.

    Every name in Python 3.15's `smtplib.__all__`, and its two ports.
    `tests/test_types/test_smtplib.py` holds the class to it.
    """

    __slots__ = ()

    SMTP = SMTP
    SMTP_SSL = SMTP_SSL
    SMTPException = SMTPException
    SMTPNotSupportedError = SMTPNotSupportedError
    SMTPServerDisconnected = SMTPServerDisconnected
    SMTPResponseException = SMTPResponseException
    SMTPSenderRefused = SMTPSenderRefused
    SMTPRecipientsRefused = SMTPRecipientsRefused
    SMTPDataError = SMTPDataError
    SMTPConnectError = SMTPConnectError
    SMTPHeloError = SMTPHeloError
    SMTPAuthenticationError = SMTPAuthenticationError
    SMTP_PORT = Int(smtplib.SMTP_PORT)
    SMTP_SSL_PORT = Int(smtplib.SMTP_SSL_PORT)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Smtplib", 'Smtplib.SMTP("mail.example.com")')

    @staticmethod
    def quoteaddr(addrstring: Str) -> Str:
        return Str(smtplib.quoteaddr(a_str(addrstring, "quoteaddr", "addrstring")))

    @staticmethod
    def quotedata(data: Str) -> Str:
        return Str(smtplib.quotedata(a_str(data, "quotedata", "data")))
