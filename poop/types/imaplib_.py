"""`Imaplib`, the injected class that mirrors Python's `imaplib` module.

Built as `Poplib` is
(`doc/adr/0173-imaplib-is-an-injected-class-mirroring-the-imaplib-module.md`):
an `IMAP4` session connects as Python's does (ADR 139), and every IMAP
command is a message under its name, answering Python's `(typ, data)` tuple
of a `str` and a `list` of `bytes`. `IMAP4_stream` speaks to a command the
shell runs (ADR 225). `IMAP4_SSL` and `starttls` take an `Ssl` context; given
none, they use `imaplib`'s own default, which checks no certificate (ADR 221).
"""

import datetime
import imaplib
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import past
from poop.types._network import (
    a_bytes,
    a_str,
    answer,
    refuse_instances,
)
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._session import asking
from poop.types._settings import Setting, opened
from poop.types._unwrap import _is_absent
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.ssl_ import a_context
from poop.types.string import Str
from poop.types.time_ import StructTime
from poop.types.urllib_request import _kind, _timeout

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple

# `imaplib`'s ports, which its stubs do not list.
_PORT: int = cast("Any", imaplib).IMAP4_PORT
_SSL_PORT: int = cast("Any", imaplib).IMAP4_SSL_PORT

# The commands IMAP defines, by name, which its stubs do not list either.
_DEFINED: dict[str, object] = cast("Any", imaplib).Commands

error = module_mirror(imaplib.IMAP4.error, "Exception")
abort = module_mirror(imaplib.IMAP4.abort, error)
readonly = module_mirror(imaplib.IMAP4.readonly, abort)

_ERRORS: dict[type, object] = {
    imaplib.IMAP4.readonly: readonly,
    imaplib.IMAP4.abort: abort,
    imaplib.IMAP4.error: error,
}

# The commands that take strings and answer `(typ, data)`, as `imaplib`
# names them. `append`, `authenticate`, `idle`, `starttls` and `uid` are
# written out below.
_COMMANDS = (
    "capability",
    "check",
    "close",
    "copy",
    "create",
    "delete",
    "deleteacl",
    "enable",
    "expunge",
    "fetch",
    "getacl",
    "getannotation",
    "getquota",
    "getquotaroot",
    "list",
    "login",
    "login_cram_md5",
    "logout",
    "lsub",
    "myrights",
    "namespace",
    "noop",
    "partial",
    "proxyauth",
    "recent",
    "rename",
    "search",
    "select",
    "setacl",
    "setannotation",
    "setquota",
    "sort",
    "status",
    "store",
    "subscribe",
    "thread",
    "unselect",
    "unsubscribe",
    "xatom",
)


def _argument(value: object, selector: str) -> object:
    """A command's argument, as `imaplib` takes it: a `str`, a `bytes`, an `int`,
    a `bool` (`select`'s `readonly`) or none."""
    if _is_absent(value):
        return None
    raw = to_python(value)
    if isinstance(raw, str | bytes | int):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s arguments must be a str, a bytes, an int, a bool or none, "
        f"got {_kind(value)}"
    )


def _moment(value: object, selector: str) -> Any:  # noqa: ANN401 — what Time2Internaldate takes
    """What `Time2Internaldate` takes: seconds, a `struct_time`, a `DateTime` or a quoted `str`."""
    if isinstance(value, StructTime):
        return value._native
    native = to_python(value)
    if isinstance(native, tuple) and len(native) == 9:
        return native
    if isinstance(native, str) and not (
        len(native) > 1 and native[0] == native[-1] == '"'
    ):
        raise mirrors.ValueError(
            f"#{selector}'s date_time str must already be quoted, as in "
            f"'\"01-Jan-2026 10:00:00 +0000\"', got {native!r}"
        )
    if isinstance(native, int | float | str | datetime.datetime) and not isinstance(
        native, bool
    ):
        return native
    raise mirrors.TypeError(
        f"#{selector}'s date_time must be a number, a struct_time, a DateTime "
        f"or a str, got {_kind(value)}"
    )


def _command(name: str) -> Callable[..., object]:
    def send(self: IMAP4, *args: object, **kwargs: object) -> object:
        named = {key: _argument(value, name) for key, value in kwargs.items()}
        return self._send(name, *(_argument(a, name) for a in args), **named)

    send.__name__ = name
    send.__qualname__ = f"IMAP4.{name}"
    return send


def _in_capitals(name: str) -> Callable[..., object]:
    """`imap.SELECT(...)`, which Python answers as `imap.select(...)`."""

    def send(self: IMAP4, *args: object, **kwargs: object) -> object:
        return getattr(self, name)(*args, **kwargs)

    send.__name__ = name.upper()
    send.__qualname__ = f"IMAP4.{name.upper()}"
    return send


_WRITTEN_OUT = ("append", "authenticate", "starttls", "uid")

# What a native session sends itself, which a program's class may override.
_HOOKS = asking(
    (
        *_COMMANDS,
        *_WRITTEN_OUT,
        "response",
        "read",
        "readline",
        "send",
        "shutdown",
    )
)


class IMAP4(Object, name="IMAP4"):
    """A session with a mail server: `Imaplib.IMAP4("mail.example.com")`.

    A context manager for `With`, which logs out when the body ends.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    error = error
    abort = abort
    readonly = readonly

    # One message per command, written into the class body so the class is
    # built with them, as a POOP builtin's messages cannot be added later.
    locals().update({name: _command(name) for name in _COMMANDS})
    # The ones IMAP defines are answered in capitals too, as Python's are.
    locals().update(
        {
            name.upper(): _in_capitals(name)
            for name in (*_COMMANDS, *_WRITTEN_OUT)
            if name.upper() in _DEFINED
        }
    )

    def __init__(
        self, host: object = "", port: object = None, timeout: object = None
    ) -> None:
        answer(
            _ERRORS,
            opened(self, imaplib.IMAP4, _HOOKS),
            a_str(host, "IMAP4", "host"),
            an_int(port, "IMAP4", "port", _PORT),
            None if _is_absent(timeout) else _timeout(timeout, "IMAP4"),
        )

    def _send(self, name: str, /, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — imaplib answers many kinds
        send = getattr(past(self._native), name)
        return to_poop(answer(_ERRORS, send, *args, **kwargs))

    # --- attributes ---

    # How much of the conversation is printed, `Debug` in Python's module.
    debug = Setting("debug", lambda value, name: an_int(value, name, "value"))

    @property
    def host(self) -> Str:
        return Str(self._native.host)

    @property
    def port(self) -> Int:
        return Int(self._native.port)

    @property
    def state(self) -> Str:
        return Str(self._native.state)

    @property
    def welcome(self) -> Bytes:
        return Bytes(self._native.welcome)

    @property
    def capabilities(self) -> Tuple:
        return to_poop(tuple(self._native.capabilities))

    @property
    def PROTOCOL_VERSION(self) -> Str:
        return Str(self._native.PROTOCOL_VERSION)

    @property
    def utf8_enabled(self) -> object:
        return to_poop(bool(self._native.utf8_enabled))

    # --- commands written out ---

    def append(
        self, mailbox: object, flags: object, date_time: object, message: object
    ) -> Tuple:
        raw = a_bytes(message, "append", "message")
        moment = None if _is_absent(date_time) else _moment(date_time, "append")
        return self._send(
            "append",
            _argument(mailbox, "append"),
            _argument(flags, "append"),
            moment,
            raw,
        )

    def authenticate(self, mechanism: Str, authobject: object) -> Tuple:
        """`authobject` is a block over the server's challenge, a `bytes`."""
        block: Callable[..., object] = a_block(
            authobject,
            "authenticate",
            "a block over a challenge",
            spelt="lambda challenge: …",
        )

        def respond(challenge: bytes) -> object:
            return to_python(block(Bytes(challenge)))

        return self._send(
            "authenticate", a_str(mechanism, "authenticate", "mechanism"), respond
        )

    def uid(self, command: Str, *args: object) -> Tuple:
        return self._send(
            "uid",
            a_str(command, "uid", "command"),
            *(_argument(a, "uid") for a in args),
        )

    def starttls(self, ssl_context: object = None) -> Tuple:
        return self._send("starttls", a_context(ssl_context, "starttls", "ssl_context"))

    def response(self, code: Str) -> Tuple:
        return self._send("response", a_str(code, "response", "code"))

    # --- the line ---

    def read(self, size: Int) -> Bytes:
        return self._send("read", an_int(size, "read", "size"))

    def readline(self) -> Bytes:
        return self._send("readline")

    def send(self, data: Bytes) -> NoneClass:
        self._send("send", a_bytes(data, "send", "data"))
        return none

    def shutdown(self) -> NoneClass:
        past(self._native).shutdown()
        return none

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        answer(_ERRORS, past(self._native).__exit__)

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native.host}:{self._native.port}>"


@final
class IMAP4_SSL(IMAP4, name="IMAP4_SSL"):  # noqa: N801 — Python's spelling
    """A session over TLS, with the module's own context when given none."""

    __slots__ = ()

    def __init__(
        self,
        host: object = "",
        port: object = None,
        *,
        ssl_context: object = None,
        timeout: object = None,
    ) -> None:
        answer(
            _ERRORS,
            opened(self, imaplib.IMAP4_SSL, _HOOKS),
            a_str(host, "IMAP4_SSL", "host"),
            an_int(port, "IMAP4_SSL", "port", _SSL_PORT),
            ssl_context=a_context(ssl_context, "IMAP4_SSL", "ssl_context"),
            timeout=None if _is_absent(timeout) else _timeout(timeout, "IMAP4_SSL"),
        )


@final
class IMAP4_stream(IMAP4, name="IMAP4_stream"):  # noqa: N801 — Python's spelling
    """A session with a command that speaks IMAP on its standard input and output.

    The command is a line `/bin/sh` reads, as Python's `IMAP4_stream` runs
    it; `logout` closes its pipes and waits for it.
    """

    __slots__ = ()

    def __init__(self, command: object) -> None:
        answer(
            _ERRORS,
            opened(self, imaplib.IMAP4_stream, _HOOKS),
            a_str(command, "IMAP4_stream", "command"),
        )

    @property
    def command(self) -> Str:
        return Str(self._native.command)

    def __str__(self) -> str:
        return f"<IMAP4_stream {self._native.command}>"


@final
class Imaplib(Object, name="Imaplib"):
    """Python's `imaplib`, as a class: `Imaplib.IMAP4("mail.example.com")`.

    Every name in Python 3.15's `imaplib.__all__`, and its two ports.
    `tests/test_types/test_imaplib.py` holds the class to it.
    """

    __slots__ = ()

    IMAP4 = IMAP4
    IMAP4_SSL = IMAP4_SSL
    IMAP4_stream = IMAP4_stream
    IMAP4_PORT = Int(_PORT)
    IMAP4_SSL_PORT = Int(_SSL_PORT)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Imaplib", 'Imaplib.IMAP4("mail.example.com")')

    @staticmethod
    def Internaldate2tuple(resp: Bytes) -> object:
        native = imaplib.Internaldate2tuple(a_bytes(resp, "Internaldate2tuple", "resp"))
        return none if native is None else StructTime._of(native)

    @staticmethod
    def Int2AP(num: Int) -> Bytes:
        return Bytes(imaplib.Int2AP(an_int(num, "Int2AP", "num")))

    @staticmethod
    def ParseFlags(resp: Bytes) -> Tuple:
        return to_poop(imaplib.ParseFlags(a_bytes(resp, "ParseFlags", "resp")))

    @staticmethod
    def Time2Internaldate(date_time: object) -> Str:
        try:
            return Str(
                imaplib.Time2Internaldate(_moment(date_time, "Time2Internaldate"))
            )
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrored_value_error(exc) from None
