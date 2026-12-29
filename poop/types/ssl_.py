"""`Ssl`, the injected class that mirrors part of Python's `ssl` module.

Built as `Hmac` is
(`doc/adr/0193-ssl-is-an-injected-class-mirroring-the-verifying-part-of-ssl.md`):
a program builds an `SSLContext` and hands it to the clients and servers that
take one, as `context` or `ssl_context`. A context never wraps a socket
itself, since POOP has no raw sockets. A context is configured as Python's is
(`doc/adr/0220-an-ssl-context-is-configured-as-python-s-is.md`): a program may
turn verification off, allow an old TLS version or pick any ciphers.
"""

import os
import ssl
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._error_fields import copied, field
from poop.types._hooked import crossing, hooked, past
from poop.types._network import a_flag, answer, mirror_of
from poop.types._pathlike import pathed
from poop.types._raw import BUFFERS, _faithful
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.enum_ import Enum, IntEnum
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.named_tuple import namedtuple
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.string import Str
from poop.types.urllib_request import _kind

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.dict import Dict
    from poop.types.exceptions import Mirror
    from poop.types.list import List
    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple


def _sentence(self: BaseException) -> str:
    """`ssl`'s own sentence, as `str` answers it in Python, without the code."""
    args = vars(BaseException)["args"].__get__(self)
    if len(args) > 1 and isinstance(args[1], str):
        return args[1]
    return str(args)


_REASON: dict[str, object] = {
    "library": field("library"),
    "reason": field("reason"),
    "__str__": _sentence,
}
SSLError = module_mirror(ssl.SSLError, "OSError", _REASON)
# Every mirror is given a `__str__`, so each is told its own.
_WORDED: dict[str, object] = {"__str__": _sentence}
SSLZeroReturnError = module_mirror(ssl.SSLZeroReturnError, SSLError, _WORDED)
SSLWantReadError = module_mirror(ssl.SSLWantReadError, SSLError, _WORDED)
SSLWantWriteError = module_mirror(ssl.SSLWantWriteError, SSLError, _WORDED)
SSLSyscallError = module_mirror(ssl.SSLSyscallError, SSLError, _WORDED)
SSLEOFError = module_mirror(ssl.SSLEOFError, SSLError, _WORDED)
# Python's is also a `ValueError`; a POOP mirror has one parent (ADR 140).
SSLCertVerificationError = module_mirror(
    ssl.SSLCertVerificationError,
    SSLError,
    {
        "verify_code": field("verify_code"),
        "verify_message": field("verify_message"),
        **_WORDED,
    },
)

# Most derived first: `mirror_of` walks the raised class's MRO.
_ERRORS: dict[type, object] = {
    ssl.SSLCertVerificationError: SSLCertVerificationError,
    ssl.SSLZeroReturnError: SSLZeroReturnError,
    ssl.SSLWantReadError: SSLWantReadError,
    ssl.SSLWantWriteError: SSLWantWriteError,
    ssl.SSLSyscallError: SSLSyscallError,
    ssl.SSLEOFError: SSLEOFError,
    ssl.SSLError: SSLError,
}


def ssl_error(exc: ssl.SSLError) -> BaseException:
    """`exc` as its mirror, for the clients that meet it on the network."""
    # Every `SSLError` is in `_ERRORS`, `ssl.SSLError` itself last.
    return copied(cast("type[Mirror]", mirror_of(_ERRORS, exc)), exc)


class SSLMethod(IntEnum, name="SSLMethod"):
    """The protocols a context is built for, the deprecated ones included.

    Python's `_SSLMethod`, under a public name: a program reaches its members
    as `Ssl.PROTOCOL_TLS_CLIENT` and the other `Ssl.PROTOCOL_` constants.
    """

    __slots__ = ()

    PROTOCOL_TLS = Int(int(ssl.PROTOCOL_TLS))
    PROTOCOL_TLSv1 = Int(int(ssl.PROTOCOL_TLSv1))
    PROTOCOL_TLSv1_1 = Int(int(ssl.PROTOCOL_TLSv1_1))
    PROTOCOL_TLSv1_2 = Int(int(ssl.PROTOCOL_TLSv1_2))
    PROTOCOL_TLS_CLIENT = Int(int(ssl.PROTOCOL_TLS_CLIENT))
    PROTOCOL_TLS_SERVER = Int(int(ssl.PROTOCOL_TLS_SERVER))


class VerifyMode(IntEnum):
    """`ssl.VerifyMode`: whether a peer's certificate is asked for and checked."""

    __slots__ = ()

    CERT_NONE = Int(int(ssl.CERT_NONE))
    CERT_OPTIONAL = Int(int(ssl.CERT_OPTIONAL))
    CERT_REQUIRED = Int(int(ssl.CERT_REQUIRED))


class TLSVersion(IntEnum):
    """`ssl.TLSVersion`, the versions Python deprecates included."""

    __slots__ = ()

    MINIMUM_SUPPORTED = Int(int(ssl.TLSVersion.MINIMUM_SUPPORTED))
    SSLv3 = Int(int(ssl.TLSVersion.SSLv3))
    TLSv1 = Int(int(ssl.TLSVersion.TLSv1))
    TLSv1_1 = Int(int(ssl.TLSVersion.TLSv1_1))
    TLSv1_2 = Int(int(ssl.TLSVersion.TLSv1_2))
    TLSv1_3 = Int(int(ssl.TLSVersion.TLSv1_3))
    MAXIMUM_SUPPORTED = Int(int(ssl.TLSVersion.MAXIMUM_SUPPORTED))


class Purpose(Enum):
    """`ssl.Purpose`: what a context's certificates are for.

    Each value is the purpose's short name, where Python's is an ASN.1 object.
    """

    __slots__ = ()

    SERVER_AUTH = Str(ssl.Purpose.SERVER_AUTH.value.shortname)
    CLIENT_AUTH = Str(ssl.Purpose.CLIENT_AUTH.value.shortname)


_PURPOSES = {
    Purpose.SERVER_AUTH: ssl.Purpose.SERVER_AUTH,
    Purpose.CLIENT_AUTH: ssl.Purpose.CLIENT_AUTH,
}

# What `get_default_verify_paths` answers, as `ssl.DefaultVerifyPaths` is.
_VerifyPaths = namedtuple(
    Str("DefaultVerifyPaths"),
    Str(" ".join(ssl.DefaultVerifyPaths._fields)),
)


def _call(fn: Any, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — ssl answers many kinds
    return answer(_ERRORS, fn, *args, **kwargs)


def _member[E](value: object, enum: type[E], selector: str, role: str) -> E:
    if isinstance(value, enum):
        return value
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a member of Ssl.{enum.__name__}, "
        f"got {_kind(value)}"
    )


def _purpose(value: object, selector: str) -> ssl.Purpose:
    if _is_absent(value):
        return ssl.Purpose.SERVER_AUTH
    return _PURPOSES[_member(value, Purpose, selector, "purpose")]


def a_file(value: object, selector: str, role: str) -> str:
    value = pathed(value)
    if isinstance(value, PurePath):
        return os.fspath(value._native)
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a path, got {_kind(value)}"
    )


def an_optional_file(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else a_file(value, selector, role)


def _cadata(value: object, selector: str) -> str | bytes | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s cadata must be a str of PEM, a bytes of DER or none, "
        f"got {_kind(value)}"
    )


def a_password(value: object, selector: str) -> str | bytes | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s password must be a str, a bytes or none, got {_kind(value)}"
    )


def a_list_of_str(value: object, selector: str, role: str) -> list[str]:
    native = to_python(value)
    if isinstance(native, list | tuple) and all(isinstance(s, str) for s in native):
        return list(native)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a list of strs, got {_kind(value)}"
    )


def _version(value: object, role: str) -> ssl.TLSVersion:
    member = _member(value, TLSVersion, role, "value")
    return ssl.TLSVersion(int(member._value_))


# How `load_default_certs` loads them.
_HOOKS = {
    name: crossing(name)
    for name in ("load_verify_locations", "set_default_verify_paths")
}


@final
class SSLContext(Object, name="SSLContext"):
    """Python's `ssl.SSLContext`: `Ssl.SSLContext(Ssl.PROTOCOL_TLS_CLIENT)`.

    Configured as Python's is: `check_hostname` and `verify_mode` may turn
    verification off, in the order Python requires.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: ssl.SSLContext

    def __init__(self, protocol: object = None) -> None:
        if _is_absent(protocol):
            # Python's default, `PROTOCOL_TLS`, with its `DeprecationWarning`.
            self._native = _call(hooked(ssl.SSLContext, self, _HOOKS))
            return
        if not isinstance(protocol, SSLMethod):
            raise mirrors.TypeError(
                "#SSLContext's protocol must be one of the Ssl.PROTOCOL_ constants, "
                f"got {_kind(protocol)} — as in Ssl.SSLContext(Ssl.PROTOCOL_TLS_CLIENT)"
            )
        kind = hooked(ssl.SSLContext, self, _HOOKS)
        self._native = _call(kind, ssl._SSLMethod(int(protocol._value_)))

    @classmethod
    def _of(cls, native: ssl.SSLContext) -> Self:
        made = object.__new__(cls)
        made._native = native
        return made

    @property
    def protocol(self) -> SSLMethod:
        return SSLMethod(Int(int(self._native.protocol)))

    @property
    def verify_mode(self) -> VerifyMode:
        return VerifyMode(Int(int(self._native.verify_mode)))

    @verify_mode.setter
    def verify_mode(self, value: VerifyMode) -> None:
        member = _member(value, VerifyMode, "verify_mode", "value")
        # `ssl` refuses `CERT_NONE` while `check_hostname` is true, in its words.
        _call(setattr, self._native, "verify_mode", ssl.VerifyMode(int(member._value_)))

    @property
    def check_hostname(self) -> Boolean:
        return to_boolean(self._native.check_hostname)

    @check_hostname.setter
    def check_hostname(self, value: Boolean) -> None:
        # Turned on, `ssl` raises `CERT_NONE` to `CERT_REQUIRED`, as in Python.
        self._native.check_hostname = a_flag(value, "check_hostname", "value")

    @property
    def minimum_version(self) -> TLSVersion:
        return TLSVersion(Int(int(self._native.minimum_version)))

    @minimum_version.setter
    def minimum_version(self, value: TLSVersion) -> None:
        _call(
            setattr, self._native, "minimum_version", _version(value, "minimum_version")
        )

    @property
    def maximum_version(self) -> TLSVersion:
        return TLSVersion(Int(int(self._native.maximum_version)))

    @maximum_version.setter
    def maximum_version(self, value: TLSVersion) -> None:
        _call(
            setattr, self._native, "maximum_version", _version(value, "maximum_version")
        )

    @property
    def security_level(self) -> Int:
        return Int(self._native.security_level)

    def load_verify_locations(
        self, cafile: object = None, capath: object = None, cadata: object = None
    ) -> NoneClass:
        selector = "load_verify_locations"
        files = (
            an_optional_file(cafile, selector, "cafile"),
            an_optional_file(capath, selector, "capath"),
            _cadata(cadata, selector),
        )
        if files == (None, None, None):
            raise mirrors.TypeError(
                "#load_verify_locations needs a cafile, a capath or a cadata, "
                'as in context.load_verify_locations("ca.pem")'
            )
        _call(past(self._native).load_verify_locations, *files)
        return none

    def load_cert_chain(
        self, certfile: object, keyfile: object = None, password: object = None
    ) -> NoneClass:
        selector = "load_cert_chain"
        _call(
            self._native.load_cert_chain,
            a_file(certfile, selector, "certfile"),
            an_optional_file(keyfile, selector, "keyfile"),
            a_password(password, selector),
        )
        return none

    def load_default_certs(self, purpose: object = None) -> NoneClass:
        _call(self._native.load_default_certs, _purpose(purpose, "load_default_certs"))
        return none

    def set_default_verify_paths(self) -> NoneClass:
        _call(past(self._native).set_default_verify_paths)
        return none

    def set_ciphers(self, ciphers: Str) -> NoneClass:
        raw = _faithful(ciphers)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                f"#set_ciphers's ciphers must be a str, got {_kind(ciphers)}"
            )
        _call(self._native.set_ciphers, raw)
        return none

    def set_alpn_protocols(self, alpn_protocols: List | Tuple) -> NoneClass:
        _call(
            self._native.set_alpn_protocols,
            a_list_of_str(alpn_protocols, "set_alpn_protocols", "alpn_protocols"),
        )
        return none

    def get_ciphers(self) -> List:
        return to_poop(self._native.get_ciphers())

    def get_ca_certs(self, binary_form: object = False) -> List:
        flag = a_flag(binary_form, "get_ca_certs", "binary_form")
        return to_poop(self._native.get_ca_certs(flag))

    def cert_store_stats(self) -> Dict:
        return to_poop(self._native.cert_store_stats())

    def __str__(self) -> str:
        protocol = self._native.protocol
        side = {
            ssl.PROTOCOL_TLS_CLIENT: "client",
            ssl.PROTOCOL_TLS_SERVER: "server",
        }.get(protocol, protocol.name)
        return f"<{type(self).__name__} {side}>"


def a_context(
    value: object, selector: str, role: str = "context"
) -> ssl.SSLContext | None:
    """The native context behind `value`, or none for the module's own default.

    Given none, each client falls back on what its Python module uses: a
    context that checks nothing for `poplib`, `smtplib`, `imaplib` and
    `ftplib`, a verifying one for `http.client`, `urllib` and `xmlrpc`
    (`doc/adr/0221-a-tls-client-given-no-context-uses-its-module-s-default.md`).
    """
    if _is_absent(value):
        return None
    if isinstance(value, SSLContext):
        return value._native
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be an SSLContext or none, got {_kind(value)} — "
        "as in Ssl.create_default_context()"
    )


@final
class Ssl(Object, name="Ssl"):
    """Python's `ssl`, as a class: `Ssl.create_default_context()`.

    The part that builds and configures a context. `ssl` has no `__all__`;
    `tests/test_types/test_ssl.py` lists what is mirrored and what is left
    out, so a name a later Python adds fails the suite.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Ssl has no instances — send its functions to the class, "
            "as in Ssl.create_default_context()"
        )

    @staticmethod
    def create_default_context(
        purpose: object = None,
        *,
        cafile: object = None,
        capath: object = None,
        cadata: object = None,
    ) -> SSLContext:
        selector = "create_default_context"
        return SSLContext._of(
            _call(
                ssl.create_default_context,
                _purpose(purpose, selector),
                cafile=an_optional_file(cafile, selector, "cafile"),
                capath=an_optional_file(capath, selector, "capath"),
                cadata=_cadata(cadata, selector),
            )
        )

    @staticmethod
    def get_default_verify_paths() -> Tuple:
        return _VerifyPaths(*(to_poop(v) for v in ssl.get_default_verify_paths()))

    @staticmethod
    def DER_cert_to_PEM_cert(der_cert_bytes: Bytes) -> Str:
        raw = _faithful(der_cert_bytes)
        if not isinstance(raw, BUFFERS):
            raise mirrors.TypeError(
                "#DER_cert_to_PEM_cert's der_cert_bytes must be a bytes-like object, "
                f"got {_kind(der_cert_bytes)}"
            )
        return Str(ssl.DER_cert_to_PEM_cert(raw))

    @staticmethod
    def PEM_cert_to_DER_cert(pem_cert_string: Str) -> Bytes:
        raw = _faithful(pem_cert_string)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                "#PEM_cert_to_DER_cert's pem_cert_string must be a str, "
                f"got {_kind(pem_cert_string)}"
            )
        return Bytes(_call(ssl.PEM_cert_to_DER_cert, raw))

    SSLContext = SSLContext
    Purpose = Purpose
    VerifyMode = VerifyMode
    TLSVersion = TLSVersion
    PROTOCOL_TLS = SSLMethod.PROTOCOL_TLS
    # Python's alias of `PROTOCOL_TLS`, the same member.
    PROTOCOL_SSLv23 = SSLMethod.PROTOCOL_TLS
    PROTOCOL_TLSv1 = SSLMethod.PROTOCOL_TLSv1
    PROTOCOL_TLSv1_1 = SSLMethod.PROTOCOL_TLSv1_1
    PROTOCOL_TLSv1_2 = SSLMethod.PROTOCOL_TLSv1_2
    PROTOCOL_TLS_CLIENT = SSLMethod.PROTOCOL_TLS_CLIENT
    PROTOCOL_TLS_SERVER = SSLMethod.PROTOCOL_TLS_SERVER
    CERT_NONE = VerifyMode.CERT_NONE
    CERT_OPTIONAL = VerifyMode.CERT_OPTIONAL
    CERT_REQUIRED = VerifyMode.CERT_REQUIRED
    SSLError = SSLError
    SSLZeroReturnError = SSLZeroReturnError
    SSLWantReadError = SSLWantReadError
    SSLWantWriteError = SSLWantWriteError
    SSLSyscallError = SSLSyscallError
    SSLEOFError = SSLEOFError
    SSLCertVerificationError = SSLCertVerificationError
    CertificateError = SSLCertVerificationError
    HAS_SNI = to_boolean(ssl.HAS_SNI)
    HAS_ALPN = to_boolean(ssl.HAS_ALPN)
    HAS_TLSv1_3 = to_boolean(ssl.HAS_TLSv1_3)
    OPENSSL_VERSION = Str(ssl.OPENSSL_VERSION)
    OPENSSL_VERSION_NUMBER = Int(ssl.OPENSSL_VERSION_NUMBER)
    OPENSSL_VERSION_INFO = to_poop(ssl.OPENSSL_VERSION_INFO)
    PEM_HEADER = Str(ssl.PEM_HEADER)
    PEM_FOOTER = Str(ssl.PEM_FOOTER)
