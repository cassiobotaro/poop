"""`Poplib`, the injected class that mirrors Python's `poplib` module.

Built as `Http.client` is
(`doc/adr/0171-poplib-is-an-injected-class-mirroring-the-poplib-module.md`):
a `POP3` connects as Python's does, with nothing in between (ADR 139), and
its commands are messages under their names. A server's answers are `bytes`,
as in Python. `POP3_SSL` and `stls` take an `Ssl` context; given none, they
use `poplib`'s own default, which checks no certificate (ADR 221).
"""

import poplib
from typing import TYPE_CHECKING, Any, Never, final

from poop.types._argument import an_int
from poop.types._bridge import to_poop
from poop.types._hooked import past
from poop.types._network import (
    a_str,
    answer,
    refuse_instances,
)
from poop.types._session import asking
from poop.types._settings import Setting, opened
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.ssl_ import a_context
from poop.types.string import Str
from poop.types.urllib_request import _timeout

if TYPE_CHECKING:
    from poop.types.bytes import Bytes
    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple

error_proto = module_mirror(poplib.error_proto, "Exception")

_ERRORS: dict[type, object] = {poplib.error_proto: error_proto}


def _which(value: object, selector: str) -> int | None:
    return an_int(value, selector, "which", None)


# What a native session sends itself, which a program's class may override.
_HOOKS = asking(
    (
        "getwelcome",
        "set_debuglevel",
        "user",
        "pass_",
        "stat",
        "list",
        "retr",
        "dele",
        "noop",
        "rset",
        "quit",
        "close",
        "rpop",
        "apop",
        "top",
        "uidl",
        "utf8",
        "capa",
        "stls",
    )
)


class POP3(Object, name="POP3"):
    """A session with a mail server: `Poplib.POP3("mail.example.com")`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    # What a command is coded in, which a program may set.
    encoding = Setting(
        "encoding", lambda value, name: a_str(value, name, "value"), Str("UTF-8")
    )

    def __init__(self, host: Str, port: object = None, timeout: object = None) -> None:
        answer(
            _ERRORS,
            opened(self, poplib.POP3, _HOOKS),
            a_str(host, "POP3", "host"),
            an_int(port, "POP3", "port", poplib.POP3_PORT),
            _timeout(timeout, "POP3"),
        )

    def _send(self, name: str, *args: object) -> Any:  # noqa: ANN401 — poplib answers many kinds
        return answer(_ERRORS, getattr(past(self._native), name), *args)

    @property
    def host(self) -> Str:
        return Str(self._native.host)

    @property
    def port(self) -> Int:
        return Int(self._native.port)

    @property
    def welcome(self) -> Bytes:
        return to_poop(self._native.welcome)

    def getwelcome(self) -> Bytes:
        return to_poop(past(self._native).getwelcome())

    def set_debuglevel(self, level: object) -> NoneClass:
        past(self._native).set_debuglevel(an_int(level, "set_debuglevel", "level"))
        return none

    def user(self, user: Str) -> Bytes:
        return to_poop(self._send("user", a_str(user, "user", "user")))

    def pass_(self, pswd: Str) -> Bytes:
        return to_poop(self._send("pass_", a_str(pswd, "pass_", "pswd")))

    def apop(self, user: Str, password: Str) -> Bytes:
        return to_poop(
            self._send(
                "apop",
                a_str(user, "apop", "user"),
                a_str(password, "apop", "password"),
            )
        )

    def rpop(self, user: Str) -> Bytes:
        return to_poop(self._send("rpop", a_str(user, "rpop", "user")))

    def stat(self) -> Tuple:
        return to_poop(self._send("stat"))

    def list(self, which: object = None) -> object:
        return to_poop(self._send("list", _which(which, "list")))

    def retr(self, which: Int) -> Tuple:
        return to_poop(self._send("retr", an_int(which, "retr", "which")))

    def dele(self, which: Int) -> Bytes:
        return to_poop(self._send("dele", an_int(which, "dele", "which")))

    def top(self, which: Int, howmuch: Int) -> Tuple:
        return to_poop(
            self._send(
                "top",
                an_int(which, "top", "which"),
                an_int(howmuch, "top", "howmuch"),
            )
        )

    def uidl(self, which: object = None) -> object:
        return to_poop(self._send("uidl", _which(which, "uidl")))

    def noop(self) -> Bytes:
        return to_poop(self._send("noop"))

    def rset(self) -> Bytes:
        return to_poop(self._send("rset"))

    def utf8(self) -> Bytes:
        return to_poop(self._send("utf8"))

    def capa(self) -> object:
        return to_poop(self._send("capa"))

    def stls(self, context: object = None) -> Bytes:
        return to_poop(self._send("stls", a_context(context, "stls")))

    def quit(self) -> Bytes:
        return to_poop(self._send("quit"))

    def close(self) -> NoneClass:
        past(self._native).close()
        return none

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native.host}:{self._native.port}>"


@final
class POP3_SSL(POP3, name="POP3_SSL"):  # noqa: N801 — Python's spelling
    """A session over TLS, with the module's own context when given none."""

    __slots__ = ()

    def __init__(
        self,
        host: Str,
        port: object = None,
        *,
        timeout: object = None,
        context: object = None,
    ) -> None:
        answer(
            _ERRORS,
            opened(self, poplib.POP3_SSL, _HOOKS),
            a_str(host, "POP3_SSL", "host"),
            an_int(port, "POP3_SSL", "port", poplib.POP3_SSL_PORT),
            timeout=_timeout(timeout, "POP3_SSL"),
            context=a_context(context, "POP3_SSL"),
        )


@final
class Poplib(Object, name="Poplib"):
    """Python's `poplib`, as a class: `Poplib.POP3("mail.example.com")`.

    Every name in Python 3.15's `poplib.__all__`, and its two ports.
    `tests/test_types/test_poplib.py` holds the class to it.
    """

    __slots__ = ()

    POP3 = POP3
    POP3_SSL = POP3_SSL
    error_proto = error_proto
    POP3_PORT = Int(poplib.POP3_PORT)
    POP3_SSL_PORT = Int(poplib.POP3_SSL_PORT)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Poplib", 'Poplib.POP3("mail.example.com")')
