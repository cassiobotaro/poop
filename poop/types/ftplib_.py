"""`Ftplib`, the injected class that mirrors Python's `ftplib` module.

Built as `Poplib` is
(`doc/adr/0174-ftplib-is-an-injected-class-mirroring-the-ftplib-module.md`):
an `FTP` session reaches the network as Python's does (ADR 139), and its
commands are messages under their names. A transfer reads or writes a `File`
a program opened through `Path` or holds in memory through `Io`, and a
callback is a block. `FTP_TLS` takes an `Ssl` context; given none, it uses
`ftplib`'s own default, which checks no certificate (ADR 221).
"""

import ftplib
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._filelike import filelike
from poop.types._hooked import past
from poop.types._network import (
    a_source,
    a_str,
    answer,
    refuse_instances,
)
from poop.types._session import a_limit, a_truth, asking, seconds
from poop.types._settings import Setting, opened
from poop.types._unwrap import _is_absent
from poop.types.boolean import false, true
from poop.types.exceptions import MIRRORS, module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.ssl_ import a_context
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.urllib_request import _kind, _timeout

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass

Error = module_mirror(ftplib.Error, "Exception")
error_reply = module_mirror(ftplib.error_reply, Error)
error_temp = module_mirror(ftplib.error_temp, Error)
error_perm = module_mirror(ftplib.error_perm, Error)
error_proto = module_mirror(ftplib.error_proto, Error)

_ERRORS: dict[type, object] = {
    ftplib.error_reply: error_reply,
    ftplib.error_temp: error_temp,
    ftplib.error_perm: error_perm,
    ftplib.error_proto: error_proto,
    ftplib.Error: Error,
}


def _callback(value: object, selector: str, item: str) -> Callable[[Any], None] | None:
    """A block a transfer sends each piece to, as a POOP value; none prints nothing."""
    if _is_absent(value):
        return None
    block: Callable[..., object] = a_block(value, selector, "a block", param=item)

    def send(piece: object) -> None:
        block(to_poop(piece))

    return send


def _file(value: object, selector: str) -> Any:  # noqa: ANN401 — the file Python reads
    if isinstance(value, File) and value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        f"#{selector}'s fp must be a file opened as bytes, got {_kind(value)} — "
        "a Path opens one with the mode rb, and Io.BytesIO holds one in memory"
    )


def _rest(value: object, selector: str) -> object:
    if _is_absent(value):
        return None
    raw = to_python(value)
    if isinstance(raw, str | int) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s rest must be a str, an int or none, got {_kind(value)}"
    )


def _strs(values: tuple[object, ...], selector: str) -> list[str]:
    return [a_str(v, selector, "arguments") for v in values]


def _a_number(value: object, name: str) -> int:
    return an_int(value, name, "value")


def _a_text(value: object, name: str) -> str:
    return a_str(value, name, "value")


# What a native session sends itself, which a program's class may override.
_HOOKS = asking(
    (
        "connect",
        "getwelcome",
        "set_debuglevel",
        "debug",
        "set_pasv",
        "sanitize",
        "putline",
        "putcmd",
        "getline",
        "getmultiline",
        "getresp",
        "voidresp",
        "abort",
        "sendcmd",
        "voidcmd",
        "login",
        "retrbinary",
        "retrlines",
        "storbinary",
        "storlines",
        "acct",
        "nlst",
        "dir",
        "rename",
        "delete",
        "cwd",
        "size",
        "mkd",
        "rmd",
        "pwd",
        "quit",
        "close",
    ),
    read=(ftplib.Error,),
)
_TLS_HOOKS = {
    **_HOOKS,
    **asking(("auth", "prot_p", "prot_c", "ccc"), read=(ftplib.Error,)),
}


class FTP(Object, name="FTP"):
    """A session with a file server: `Ftplib.FTP("ftp.example.com")`.

    A context manager for `With`, which sends `QUIT` when the body ends.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    def __init__(  # noqa: PLR0913, PLR0917 — Python's own parameters
        self,
        host: object = "",
        user: object = "",
        passwd: object = "",
        acct: object = "",
        timeout: object = None,
        source_address: object = None,
        *,
        encoding: object = "utf-8",
    ) -> None:
        answer(
            _ERRORS,
            opened(self, ftplib.FTP, _HOOKS),
            a_str(host, "FTP", "host"),
            a_str(user, "FTP", "user"),
            a_str(passwd, "FTP", "passwd"),
            a_str(acct, "FTP", "acct"),
            _timeout(timeout, "FTP"),
            a_source(source_address, "FTP"),
            encoding=a_str(encoding, "FTP", "encoding"),
        )

    def _send(self, name: str, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — ftplib answers many kinds
        return answer(_ERRORS, getattr(past(self._native), name), *args, **kwargs)

    # --- attributes ---

    host = Setting("host", _a_text, Str(""))
    port = Setting("port", _a_number, Int(ftplib.FTP_PORT))
    timeout = Setting("timeout", a_limit, read=seconds)
    encoding = Setting("encoding", _a_text)
    debugging = Setting("debugging", _a_number, Int(0))
    maxline = Setting("maxline", _a_number, Int(ftplib.FTP.maxline))
    passiveserver = Setting("passiveserver", a_truth, true, lambda v: to_poop(bool(v)))
    trust_server_pasv_ipv4_address = Setting(
        "trust_server_pasv_ipv4_address", a_truth, false
    )

    @property
    def welcome(self) -> object:
        return to_poop(self._native.welcome)

    # --- the session ---

    def connect(
        self,
        host: object = "",
        port: object = 0,
        timeout: object = None,
        source_address: object = None,
    ) -> Str:
        return Str(
            self._send(
                "connect",
                a_str(host, "connect", "host"),
                an_int(port, "connect", "port"),
                -999 if _is_absent(timeout) else _timeout(timeout, "connect"),
                a_source(source_address, "connect"),
            )
        )

    def getwelcome(self) -> object:
        return to_poop(past(self._native).getwelcome())

    def set_debuglevel(self, level: object) -> NoneClass:
        past(self._native).set_debuglevel(an_int(level, "set_debuglevel", "level"))
        return none

    # Python's other name for it.
    def debug(self, level: object) -> NoneClass:
        past(self._native).debug(an_int(level, "debug", "level"))
        return none

    def set_pasv(self, val: object) -> NoneClass:
        past(self._native).set_pasv(bool(to_python(val)))
        return none

    def login(self, user: object = "", passwd: object = "", acct: object = "") -> Str:
        return Str(
            self._send(
                "login",
                a_str(user, "login", "user"),
                a_str(passwd, "login", "passwd"),
                a_str(acct, "login", "acct"),
            )
        )

    def acct(self, password: Str) -> Str:
        return Str(self._send("acct", a_str(password, "acct", "password")))

    def abort(self) -> Str:
        return Str(self._send("abort"))

    def sendcmd(self, cmd: Str) -> Str:
        return Str(self._send("sendcmd", a_str(cmd, "sendcmd", "cmd")))

    def voidcmd(self, cmd: Str) -> Str:
        return Str(self._send("voidcmd", a_str(cmd, "voidcmd", "cmd")))

    # --- the control line ---

    def sanitize(self, s: Str) -> Str:
        return Str(past(self._native).sanitize(a_str(s, "sanitize", "s")))

    def putline(self, line: Str) -> NoneClass:
        self._send("putline", a_str(line, "putline", "line"))
        return none

    def putcmd(self, line: Str) -> NoneClass:
        self._send("putcmd", a_str(line, "putcmd", "line"))
        return none

    def getline(self) -> Str:
        return Str(self._send("getline"))

    def getmultiline(self) -> Str:
        return Str(self._send("getmultiline"))

    def getresp(self) -> Str:
        return Str(self._send("getresp"))

    def voidresp(self) -> Str:
        return Str(self._send("voidresp"))

    # --- transfers ---

    def retrbinary(
        self,
        cmd: Str,
        callback: object,
        blocksize: object = 8192,
        rest: object = None,
    ) -> Str:
        return Str(
            self._send(
                "retrbinary",
                a_str(cmd, "retrbinary", "cmd"),
                _callback(callback, "retrbinary", "data") or (lambda _data: None),
                an_int(blocksize, "retrbinary", "blocksize"),
                _rest(rest, "retrbinary"),
            )
        )

    def retrlines(self, cmd: Str, callback: object = None) -> Str:
        return Str(
            self._send(
                "retrlines",
                a_str(cmd, "retrlines", "cmd"),
                _callback(callback, "retrlines", "line"),
            )
        )

    def storbinary(
        self,
        cmd: Str,
        fp: object,
        blocksize: object = 8192,
        callback: object = None,
        rest: object = None,
    ) -> Str:
        return Str(
            self._send(
                "storbinary",
                a_str(cmd, "storbinary", "cmd"),
                _file(fp, "storbinary"),
                an_int(blocksize, "storbinary", "blocksize"),
                _callback(callback, "storbinary", "block"),
                _rest(rest, "storbinary"),
            )
        )

    def storlines(self, cmd: Str, fp: object, callback: object = None) -> Str:
        return Str(
            self._send(
                "storlines",
                a_str(cmd, "storlines", "cmd"),
                _file(fp, "storlines"),
                _callback(callback, "storlines", "line"),
            )
        )

    # --- the directory ---

    def nlst(self, *args: object) -> List:
        return to_poop(self._send("nlst", *_strs(args, "nlst")))

    def dir(self, *args: object) -> NoneClass:
        """Python's last argument may be a callback: a block here."""
        callback = args[-1] if args and callable(args[-1]) else None
        names = args[:-1] if callback is not None else args
        self._send(
            "dir",
            *_strs(names, "dir"),
            *([_callback(callback, "dir", "line")] if callback is not None else []),
        )
        return none

    def mlsd(self, path: object = "", facts: object = ()) -> List:
        native_facts = to_python(facts)
        if not isinstance(native_facts, list | tuple) or not all(
            isinstance(f, str) for f in native_facts
        ):
            raise mirrors.TypeError(
                f"#mlsd's facts must be a list of strs, got {_kind(facts)}"
            )
        entries = self._send("mlsd", a_str(path, "mlsd", "path"), list(native_facts))
        return List(
            *(Tuple(Str(name), to_poop(dict(fs))) for name, fs in list(entries))
        )

    def rename(self, fromname: Str, toname: Str) -> Str:
        return Str(
            self._send(
                "rename",
                a_str(fromname, "rename", "fromname"),
                a_str(toname, "rename", "toname"),
            )
        )

    def delete(self, filename: Str) -> Str:
        return Str(self._send("delete", a_str(filename, "delete", "filename")))

    def cwd(self, dirname: Str) -> Str:
        return Str(self._send("cwd", a_str(dirname, "cwd", "dirname")))

    def size(self, filename: Str) -> object:
        return to_poop(self._send("size", a_str(filename, "size", "filename")))

    def mkd(self, dirname: Str) -> Str:
        return Str(self._send("mkd", a_str(dirname, "mkd", "dirname")))

    def rmd(self, dirname: Str) -> Str:
        return Str(self._send("rmd", a_str(dirname, "rmd", "dirname")))

    def pwd(self) -> Str:
        return Str(self._send("pwd"))

    def quit(self) -> Str:
        return Str(self._send("quit"))

    def close(self) -> NoneClass:
        past(self._native).close()
        return none

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        answer(_ERRORS, past(self._native).__exit__)

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class FTP_TLS(FTP, name="FTP_TLS"):  # noqa: N801 — Python's spelling
    """A session that secures its control line with `auth`, and its data with `prot_p`."""

    __slots__ = ()

    def __init__(  # noqa: PLR0913 — Python's own parameters
        self,
        host: object = "",
        user: object = "",
        passwd: object = "",
        acct: object = "",
        *,
        context: object = None,
        timeout: object = None,
        source_address: object = None,
        encoding: object = "utf-8",
    ) -> None:
        answer(
            _ERRORS,
            opened(self, ftplib.FTP_TLS, _TLS_HOOKS),
            a_str(host, "FTP_TLS", "host"),
            a_str(user, "FTP_TLS", "user"),
            a_str(passwd, "FTP_TLS", "passwd"),
            a_str(acct, "FTP_TLS", "acct"),
            context=a_context(context, "FTP_TLS"),
            timeout=_timeout(timeout, "FTP_TLS"),
            source_address=a_source(source_address, "FTP_TLS"),
            encoding=a_str(encoding, "FTP_TLS", "encoding"),
        )

    def login(
        self,
        user: object = "",
        passwd: object = "",
        acct: object = "",
        secure: object = True,
    ) -> Str:
        """Secures the control line first, unless `secure` is false."""
        return Str(
            self._send(
                "login",
                a_str(user, "login", "user"),
                a_str(passwd, "login", "passwd"),
                a_str(acct, "login", "acct"),
                a_truth(secure, "login"),
            )
        )

    def auth(self) -> Str:
        return Str(self._send("auth"))

    def prot_p(self) -> Str:
        return Str(self._send("prot_p"))

    def prot_c(self) -> Str:
        return Str(self._send("prot_c"))

    def ccc(self) -> Str:
        return Str(self._send("ccc"))


@final
class Ftplib(Object, name="Ftplib"):
    """Python's `ftplib`, as a class: `Ftplib.FTP("ftp.example.com")`.

    Every name in Python 3.15's `ftplib.__all__`, and `Error` and `FTP_PORT`.
    `tests/test_types/test_ftplib.py` holds the class to it.
    """

    __slots__ = ()

    FTP = FTP
    FTP_TLS = FTP_TLS
    Error = Error
    error_reply = error_reply
    error_temp = error_temp
    error_perm = error_perm
    error_proto = error_proto
    all_errors = Tuple(
        *cast("list[Object]", [Error, MIRRORS["OSError"], MIRRORS["EOFError"]])
    )
    FTP_PORT = Int(ftplib.FTP_PORT)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Ftplib", 'Ftplib.FTP("ftp.example.com")')
