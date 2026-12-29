"""`Socket`, the injected class that mirrors Python's `socket` module (ADR 255).

Built as `Os`'s rest is (ADR 248): the module's functions are Python's own,
sent through one bridge, so a POOP argument is handed to the native as the
value it wraps and the native's answer comes back as the POOP value for it.
A native socket comes back as a `socket`, the class `Socketserver` hands a
handler (ADR 175), which a program now also builds: `Socket.socket()`.

The enums are POOP enums with the members CPython's have, and the constants
are those members; `error` and `timeout` are `OSError` and `TimeoutError`, as
in Python, and `gaierror` and `herror` are mirrors of their own. `CAPI`, the
capsule C extensions read, stays out with the interpreter's other internals.
"""

import socket
from typing import TYPE_CHECKING, Any, Never, Self, cast, final
lazy import enum
lazy import io

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop
from poop.types._hooked import begun, crossing, past
from poop.types._message import article
from poop.types._network import refuse_instances
from poop.types._os_bridge import native as bridged_native
from poop.types._os_bridge import reworded
from poop.types._raised import reraise_programs_own
from poop.types._raw import BUFFERS, Buffer, _faithful
from poop.types.bytes import Bytes
from poop.types.enum_ import EnumType, IntEnum, IntFlag
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import answer
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass


def _enum(native: type[enum.IntEnum | enum.IntFlag], base: type) -> type:
    """CPython's enum `native`, aliases included, as a POOP enum on `base`."""
    name = native.__name__
    namespace = EnumType.__prepare__(name, (base,))
    namespace["__module__"] = "__main__"
    namespace["__qualname__"] = name
    namespace["__slots__"] = ()
    for key, member in native.__members__.items():
        namespace[key] = Int(int(member))
    return EnumType(name, (base,), namespace, name=name)


AddressFamily = _enum(socket.AddressFamily, IntEnum)
SocketKind = _enum(socket.SocketKind, IntEnum)
MsgFlag = _enum(socket.MsgFlag, IntFlag)
AddressInfo = _enum(socket.AddressInfo, IntFlag)
_ENUMS: dict[type, Any] = {
    socket.AddressFamily: AddressFamily,
    socket.SocketKind: SocketKind,
    socket.MsgFlag: MsgFlag,
    socket.AddressInfo: AddressInfo,
}

gaierror = module_mirror(socket.gaierror, "OSError")
herror = module_mirror(socket.herror, "OSError")


# --- the bridge --------------------------------------------------------------


def bridge_native(value: object) -> object:
    """The value a POOP argument stands for, as Python's `socket` takes it.

    A `bytearray` is handed as itself, so `recv_into` fills the program's.
    """
    if isinstance(value, SocketObject):
        return value._native
    if isinstance(value, File):
        return value._file
    if isinstance(raw := _faithful(value), BUFFERS):
        return raw
    if isinstance(value, List):
        return [bridge_native(item) for item in value]
    return bridged_native(value)


def answered(value: object) -> Any:  # noqa: ANN401 — one case per kind of answer; a POOP value of any class
    """The POOP value for what a native `socket` call answers."""
    if value is None:
        return none
    if isinstance(value, socket.socket):
        return SocketObject._of(value)
    if isinstance(value, enum.IntEnum | enum.IntFlag):
        return _ENUMS[type(value)](Int(int(value)))
    if isinstance(value, list):
        return List(*(answered(v) for v in value))
    if isinstance(value, tuple):
        return Tuple(*(answered(v) for v in value))
    return to_poop(value)


def bridge_sent(
    name: str,
    fn: Callable[..., object],
    /,
    *args: object,
    owner: str = "Socket",
    raw: bool = False,
    **kwargs: object,
) -> Any:  # noqa: ANN401 — a POOP value of any class, or the native's answer
    """`fn` called with `args` as natives, its answer as POOP's, or as itself if `raw`.

    A kind the native refuses is refused in POOP's words, as `Os`'s are, the
    message's arity named on `owner`.
    """
    natives = [bridge_native(arg) for arg in args]
    keywords = {key: bridge_native(value) for key, value in kwargs.items()}
    try:
        native = answer(fn, *natives, **keywords)
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(
            reworded(name, exc, args, kwargs, owner=owner)
        ) from None
    return native if raw else answered(native)


def _function(name: str) -> staticmethod[..., object]:
    """`Socket.<name>`, Python's `socket.<name>` through the bridge."""
    fn = getattr(socket, name)

    def send(*args: object, **kwargs: Any) -> object:  # noqa: ANN401 — handed to the native
        return bridge_sent(name, fn, *args, **kwargs)

    send.__name__ = name
    send.__qualname__ = f"Socket.{name}"
    send.__doc__ = f"Python's `socket.{name}`, as Python's answers it."
    return staticmethod(send)


def _method(name: str) -> Callable[..., object]:
    """`socket#<name>`, the native socket's own method through the bridge."""

    def send(self: SocketObject, *args: object, **kwargs: Any) -> object:  # noqa: ANN401 — handed to the native
        return bridge_sent(name, getattr(past(self._native), name), *args, **kwargs)

    send.__name__ = name
    send.__qualname__ = f"socket.{name}"
    send.__doc__ = f"Python's `socket.{name}`, as Python's answers it."
    return send


def _field(name: str) -> property:
    def read(self: SocketObject) -> object:
        return answered(getattr(self._native, name))

    read.__name__ = name
    return property(read)


# --- the socket --------------------------------------------------------------


def address(native: object) -> object:
    """An address as a program reads it: `(host, port)`, or a Unix socket's path."""
    if isinstance(native, tuple):
        return Tuple(*(answered(part) for part in native))
    if isinstance(native, bytes):
        return Bytes(native)
    return Str(str(native))


def data(value: object, selector: str) -> Buffer:
    raw = _faithful(value)
    if isinstance(raw, BUFFERS):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s data must be a bytes, got {article(type(value).__name__)}"
    )


_METHODS = (
    "accept",
    "bind",
    "close",
    "connect",
    "connect_ex",
    "detach",
    "dup",
    "fileno",
    "get_inheritable",
    "getblocking",
    "getsockopt",
    "gettimeout",
    "listen",
    "recv_into",
    "recvfrom",
    "recvfrom_into",
    "recvmsg",
    "recvmsg_into",
    "sendfile",
    "sendmsg",
    "sendmsg_afalg",
    "set_inheritable",
    "setblocking",
    "setsockopt",
    "settimeout",
    "shutdown",
)


# What a socket asks itself for: `sendfile` sends piece by piece and reads its
# timeout, and its text names the addresses.
_HOOKS = {
    name: crossing(name, answered, bridge_native)
    for name in (
        "close",
        "fileno",
        "getpeername",
        "getsockname",
        "gettimeout",
        "send",
    )
}


@final
class SocketObject(Object, name="socket"):
    """Python's `socket.socket`: `Socket.socket()`, or the connection a handler answers.

    Every message Python's socket answers, its own way: what it is sent is
    handed over as the values a program's objects stand for, and what it
    answers comes back as POOP's.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: socket.socket

    # In `__init__`, as Python's: what a subclass is built with reaches its own.
    def __init__(self, *args: object, **kwargs: Any) -> None:  # noqa: ANN401 — handed to the native
        begin = begun(self, socket.socket, _HOOKS)
        bridge_sent("socket", begin, *args, raw=True, **kwargs)

    @classmethod
    def _of(cls, native: socket.socket) -> Self:
        sock = object.__new__(cls)
        sock._native = native
        return sock

    def recv(self, bufsize: Int, flags: object = 0) -> Bytes:
        size = an_int(bufsize, "recv", "bufsize")
        return Bytes(
            answer(past(self._native).recv, size, an_int(flags, "recv", "flags"))
        )

    def send(self, data_: Bytes, flags: object = 0) -> Int:
        sent = answer(
            past(self._native).send, data(data_, "send"), an_int(flags, "send", "flags")
        )
        return Int(sent)

    def sendall(self, data_: Bytes, flags: object = 0) -> NoneClass:
        flag = an_int(flags, "sendall", "flags")
        answer(past(self._native).sendall, data(data_, "sendall"), flag)
        return none

    def sendto(self, data_: Bytes, *where: object) -> Int:
        """`sendto(data, address)` or `sendto(data, flags, address)`, as Python's.

        An address is the family's own: `recvfrom` answers four fields for
        IPv6, and an abstract Unix socket's name is `bytes`.
        """
        if where:
            native = bridge_native(where[-1])
            if not isinstance(native, tuple | str | bytes):
                raise mirrors.TypeError(
                    "#sendto's address must be a (str, int) tuple, "
                    f"got {article(type(where[-1]).__name__)}"
                )
        return bridge_sent(
            "sendto",
            past(self._native).sendto,
            data(data_, "sendto"),
            *where,
            owner="socket",
        )

    def getpeername(self) -> object:
        return address(answer(past(self._native).getpeername))

    def getsockname(self) -> object:
        return address(answer(past(self._native).getsockname))

    def makefile(self, mode: object = "r", *args: object, **kwargs: object) -> File:
        """Python's `socket.makefile`: a `File` reading and writing the connection."""
        raw = _faithful(mode)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                f"#makefile's mode must be a str, got {article(type(mode).__name__)}"
            )
        natives = [bridge_native(arg) for arg in args]
        keywords = {key: bridge_native(value) for key, value in kwargs.items()}
        made: io.IOBase = answer(past(self._native).makefile, raw, *natives, **keywords)
        return File._of(made, binary="b" in raw)

    family = _field("family")
    type = _field("type")
    proto = _field("proto")
    timeout = _field("timeout")

    for _name in _METHODS:
        locals()[_name] = _method(_name)
    del _name

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        # Python's leaves through `close`, an override's included.
        cast("Any", self).close()

    def __str__(self) -> str:
        return repr(self._native)


def _raw_socket(*args: object, **kwargs: Any) -> socket.socket:  # noqa: ANN401 — handed to the native
    return bridge_sent("socket", socket.socket, *args, raw=True, **kwargs)


def _the_rest() -> dict[str, object]:
    """Python's `socket` names, as Python's own: functions through the bridge."""
    rest: dict[str, object] = {}
    for name in socket.__all__:
        if name in _WRITTEN:
            continue
        value = getattr(socket, name)
        if isinstance(value, enum.IntEnum | enum.IntFlag):
            rest[name] = _ENUMS[type(value)](Int(int(value)))
        elif callable(value):
            rest[name] = _function(name)
        else:
            rest[name] = to_poop(value)
    for poop_enum in _ENUMS.values():
        rest[poop_enum.__name__] = poop_enum
    return rest


_WRITTEN = frozenset(
    {
        "socket",
        "SocketType",
        "error",
        "timeout",
        "gaierror",
        "herror",
        "AddressFamily",
        "SocketKind",
        "CAPI",
    }
)


@final
class Socket(Object, name="Socket"):
    """Python's `socket`, as a class: `Socket.socket()`, `Socket.create_connection(...)`.

    `tests/test_types/test_socket.py` holds the class to the names it mirrors.
    """

    __slots__ = ()

    socket = SocketObject
    SocketType = SocketObject
    error = mirrors.OSError
    timeout = mirrors.TimeoutError
    gaierror = gaierror
    herror = herror

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Socket", "Socket.socket()")

    locals().update(_the_rest())
