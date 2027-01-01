"""`Xmlrpc.client`: Python's `xmlrpc.client`, as a class held by `Xmlrpc`.

Reached as an attribute of `Xmlrpc`
(`doc/adr/0176-xmlrpc-is-an-injected-class-holding-client-and-server.md`), as
`Http.client` is reached through `Http`. A `ServerProxy` answers a message it
does not understand by calling the remote method of that name: Smalltalk's
`doesNotUnderstand:` proxy, which is what Python's `__getattr__` builds too.
POOP values are marshalled as their native twins, and what comes back is a
POOP value; XML-RPC's own `DateTime` and `Binary` are POOP types.
"""

import datetime
import operator
import time
import xmlrpc.client
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, final

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._error_fields import built, fields_of, python_s
from poop.types._hooked import begun, crossing, past
from poop.types._network import a_flag, a_str, answer
from poop.types._raw import BUFFERS, _faithful
from poop.types._selectors import explain
from poop.types._unequal import settled
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean, to_boolean
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.dict import Dict
from poop.types.exceptions import module_mirror
from poop.types.float import Float
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import MessageNotUnderstood, Object
from poop.types.ssl_ import a_context
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.urllib_request import _kind
lazy from poop.types import datetime_

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import NotImplementedType

    from poop.types.none import NoneClass

Error = module_mirror(xmlrpc.client.Error, "Exception", built(xmlrpc.client.Error))
Fault = module_mirror(
    xmlrpc.client.Fault,
    Error,
    built(xmlrpc.client.Fault, "faultCode", "faultString"),
)
ProtocolError = module_mirror(
    xmlrpc.client.ProtocolError,
    Error,
    built(xmlrpc.client.ProtocolError, "url", "errcode", "errmsg", "headers"),
)
ResponseError = module_mirror(
    xmlrpc.client.ResponseError, Error, built(xmlrpc.client.ResponseError)
)

ERRORS: dict[type, object] = {
    xmlrpc.client.Fault: Fault,
    xmlrpc.client.ProtocolError: ProtocolError,
    xmlrpc.client.ResponseError: ResponseError,
    xmlrpc.client.Error: Error,
}


@final
class Binary(Object, name="Binary"):
    """XML-RPC's binary value: `Xmlrpc.client.Binary(b"\\x00")`, its bytes as `data`."""

    __slots__ = ("_native",)

    _compares: ClassVar[bool] = True

    _native: xmlrpc.client.Binary

    def __init__(self, data: object = None) -> None:
        raw = b"" if _is_absent(data) else _faithful(data)
        if not isinstance(raw, bytes | bytearray):
            raise mirrors.TypeError(
                f"#Binary's data must be a bytes, got {_kind(data)}"
            )
        self._native = xmlrpc.client.Binary(bytes(raw))

    @classmethod
    def _of(cls, native: xmlrpc.client.Binary) -> Binary:
        binary = object.__new__(cls)
        binary._native = native
        return binary

    @property
    def data(self) -> Bytes:
        return Bytes(self._native.data)

    def __eq__(self, other: object) -> Boolean:
        # Python's compares its bytes with another's, and with any bytes.
        raw = other._native.data if isinstance(other, Binary) else _faithful(other)
        if not isinstance(raw, BUFFERS):
            return settled(other)
        return to_boolean(self._native.data == raw)

    # Unhashable, as Python's.
    __hash__ = None

    def __str__(self) -> str:
        # Its bytes as text, as Python's prints.
        return str(self._native)

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self._native.data!r}>"


# What Python compares a moment with another object's by.
_MOMENT_HOOKS = {"timetuple": crossing("timetuple")}


# What Python builds a moment from: its text, seconds, or its fields.
_MOMENTS = (str, int, float, datetime.datetime, tuple, time.struct_time)


@final
class DateTime(Object, name="DateTime"):
    """XML-RPC's moment: `Xmlrpc.client.DateTime("20260101T10:00:00")`, as text in `value`."""

    __slots__ = ("_native",)

    _compares: ClassVar[bool] = True

    _native: xmlrpc.client.DateTime

    def __init__(self, value: object = 0) -> None:
        native = to_python(value)
        if not isinstance(native, _MOMENTS) or isinstance(native, bool):
            raise mirrors.TypeError(
                f"#DateTime's value must be a str, a number, a tuple or a DateTime, "
                f"got {_kind(value)}"
            )
        begin = begun(self, xmlrpc.client.DateTime, _MOMENT_HOOKS)
        answer(ERRORS, begin, cast("Any", native))

    @classmethod
    def _of(cls, native: xmlrpc.client.DateTime) -> DateTime:
        moment = object.__new__(cls)
        moment._native = native
        return moment

    @property
    def value(self) -> Str:
        return Str(self._native.value)

    def timetuple(self) -> object:
        from poop.types.time_ import StructTime  # noqa: PLC0415 — `time_` is heavy

        return StructTime._of(past(self._native).timetuple())

    def __eq__(self, other: object) -> Boolean:
        # Python's compares with a `datetime` and with the text too.
        native = other._native if isinstance(other, DateTime) else to_python(other)
        if not isinstance(native, xmlrpc.client.DateTime | datetime.datetime | str):
            return settled(other)
        return to_boolean(self._native == native)

    def _order(
        self, other: object, op: Callable[[Any, Any], bool]
    ) -> Boolean | NotImplementedType:
        native = other._native if isinstance(other, DateTime) else to_python(other)
        if not isinstance(native, xmlrpc.client.DateTime | datetime.datetime | str):
            return NotImplemented
        return to_boolean(op(self._native, native))

    def __lt__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.lt)

    def __le__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.le)

    def __gt__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.gt)

    def __ge__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.ge)

    # Unhashable, as Python's.
    __hash__ = None

    def __str__(self) -> str:
        return self._native.value

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self._native.value!r}>"


def poop(value: object) -> Any:  # noqa: ANN401 — whichever POOP value it unmarshals to
    """An unmarshalled value as a POOP value, XML-RPC's own types included."""
    if isinstance(value, xmlrpc.client.Binary):
        return Binary._of(value)
    if isinstance(value, xmlrpc.client.DateTime):
        return DateTime._of(value)
    if isinstance(value, list):
        return List(*(poop(v) for v in value))
    if isinstance(value, tuple):
        return Tuple(*(poop(v) for v in value))
    if isinstance(value, dict):
        mapping = Dict()
        for key, item in value.items():
            mapping.at_put(to_poop(key), poop(item))
        return mapping
    return to_poop(value)


# The kinds Python writes, whose subclasses it refuses to.
_MARSHALLED = (
    *(Str, Int, Float, Bytes, ByteArray, Tuple, List, Dict, DateTime, Binary),
)


def native(value: object, held: frozenset[int] = frozenset()) -> object:
    """A POOP value as `xmlrpc` marshals it, `held` the collections it is inside.

    Python marshals a kind of its own and no subclass of one, and writes any
    other object of a program's class as a struct of its attributes.
    """
    if type(value) in (Binary, DateTime):
        return cast("Binary | DateTime", value)._native
    if type(value) in (List, Tuple):
        inside = _entered(value, held, "sequences")
        items = [native(v, inside) for v in cast("List | Tuple", value)]
        return items if type(value) is List else tuple(items)
    if type(value) is Dict:
        inside = _entered(value, held, "dictionaries")
        return {to_python(k): native(v, inside) for k, v in value.items()}
    if type(value).__module__ != "__main__" and not fields_of(value):
        return to_python(value)
    fields = getattr(value, "__dict__", None)
    if fields is None or isinstance(value, (*_MARSHALLED, datetime_.DateTime)):
        raise mirrors.TypeError(f"cannot marshal {type(value)} objects")
    inside = _entered(fields, held, "dictionaries")
    if parts := fields_of(value):
        # A `Fault` keeps Python's own fields beside what a program gave it.
        fields = {**parts, **{k: v for k, v in fields.items() if v is not parts}}
    return {name: native(field, inside) for name, field in fields.items()}


def _entered(value: object, held: frozenset[int], kind: str) -> frozenset[int]:
    if id(value) in held:
        raise mirrors.TypeError(f"cannot marshal recursive {kind}")
    return held | {id(value)}


def _optional_str(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else a_str(value, selector, role)


def _remote(send: Any, name: Str, receiver: Object) -> RemoteMethod:  # noqa: ANN401 — a native proxy or method
    """The remote method `name` of `send`, unless the name is private.

    `does_not_understand` is a public message, so a program can send it with
    any string, past the validators that refuse `._x` and the guard in
    `Object.__getattr__` that keeps dunders from the hook. A name that starts
    with `_` would read the native proxy's own attributes, `__init__` and its
    `__globals__` among them, and from there every module `xmlrpc.client`
    imports. Python's own server refuses such a name too: `SimpleXMLRPCServer`
    dispatches no method whose name starts with `_`.
    """
    raw = str(name)
    if raw.startswith("_"):
        raise MessageNotUnderstood(explain(receiver, raw), name=raw, obj=receiver)
    return RemoteMethod._of(send, raw)


@final
class RemoteMethod(Object, name="method"):
    """A remote method, called with its arguments: `proxy.add` before `(2, 3)`.

    A dotted name reads as Python's does: `proxy.system.listMethods()`.
    """

    __slots__ = ("_name", "_send")

    _send: Any
    _name: str

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError("method has no constructor — a ServerProxy answers one")

    @classmethod
    def _of(cls, send: Any, name: str) -> RemoteMethod:  # noqa: ANN401 — a native callable
        method = object.__new__(cls)
        method._send = send
        method._name = name
        return method

    def __call__(self, *args: object) -> object:
        return poop(
            answer(ERRORS, getattr(self._send, self._name), *(native(a) for a in args))
        )

    def does_not_understand(self, name: Str) -> RemoteMethod:
        return _remote(getattr(self._send, self._name), name, self)

    def __str__(self) -> str:
        return f"<method {self._name}>"


class ServerProxy(Object, name="ServerProxy"):
    """A server's methods, sent as messages: `Xmlrpc.client.ServerProxy(uri).add(2, 3)`.

    A context manager for `With`, which closes it.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    def __init__(  # noqa: PLR0913, PLR0917 — Python's own parameters
        self,
        uri: Str,
        transport: object = None,
        encoding: object = None,
        verbose: object = False,
        allow_none: object = False,
        use_datetime: object = False,
        use_builtin_types: object = False,
        *,
        headers: object = (),
        context: object = None,
    ) -> None:
        if not _is_absent(transport):
            raise mirrors.TypeError(
                "#ServerProxy's transport must be none — the transport is chosen "
                "by the URI's scheme"
            )
        native_context = a_context(context, "ServerProxy")
        native_headers = to_python(headers)
        if not isinstance(native_headers, list | tuple) or not all(
            isinstance(h, tuple) and len(h) == 2 and all(isinstance(p, str) for p in h)
            for h in native_headers
        ):
            raise mirrors.TypeError(
                "#ServerProxy's headers must be a list of (str, str) tuples, "
                f"got {_kind(headers)}"
            )
        self._native = answer(
            ERRORS,
            xmlrpc.client.ServerProxy,
            a_str(uri, "ServerProxy", "uri"),
            None,
            _optional_str(encoding, "ServerProxy", "encoding"),
            a_flag(verbose, "ServerProxy", "verbose"),
            a_flag(allow_none, "ServerProxy", "allow_none"),
            a_flag(use_datetime, "ServerProxy", "use_datetime"),
            a_flag(use_builtin_types, "ServerProxy", "use_builtin_types"),
            headers=list(native_headers),
            context=native_context,
        )

    def does_not_understand(self, name: Str) -> RemoteMethod:
        """Every message the proxy does not answer is the server's method."""
        return _remote(self._native, name, self)

    def __call__(self, attr: Str) -> object:
        """`proxy("close")` answers the block that closes the proxy, as in Python."""
        selector = a_str(attr, "ServerProxy", "attr")
        if selector != "close":
            raise mirrors.AttributeError(
                f"ServerProxy answers only 'close' when called, got {selector!r}"
            )

        def close() -> NoneClass:
            self._native("close")()
            return none

        return close

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self._native("close")()

    def __str__(self) -> str:
        return repr(self._native)


@final
class MultiCall(Object, name="MultiCall"):
    """Calls gathered and sent at once: `calls = Xmlrpc.client.MultiCall(proxy)`.

    Each message records a call; `calls()` sends them and answers a `list`
    of their results, where Python answers an iterator.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    def __init__(self, server: object) -> None:
        if not isinstance(server, ServerProxy):
            raise mirrors.TypeError(
                f"#MultiCall's server must be a ServerProxy, got {_kind(server)}"
            )
        self._native = xmlrpc.client.MultiCall(server._native)

    def does_not_understand(self, name: Str) -> RemoteMethod:
        return _remote(self._native, name, self)

    def __call__(self) -> List:
        return List(*(poop(r) for r in answer(ERRORS, lambda: list(self._native()))))

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


def _a_tuple(value: object, selector: str) -> tuple[object, ...]:
    if isinstance(value, Tuple):
        return tuple(native(v) for v in value)
    raise mirrors.TypeError(f"#{selector}'s params must be a tuple, got {_kind(value)}")


@final
class ClientModule(Object, name="Xmlrpc.client"):
    """Python's `xmlrpc.client`, as a class: `Xmlrpc.client.ServerProxy(uri)`.

    `tests/test_types/test_xmlrpc.py` holds it to the module's public names
    less the parser and transport machinery ADR 176 leaves out.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Xmlrpc.client has no instances — send its classes messages, "
            'as in Xmlrpc.client.ServerProxy("http://localhost:8000")'
        )

    ServerProxy = ServerProxy
    MultiCall = MultiCall
    Binary = Binary
    DateTime = DateTime
    Error = Error
    Fault = Fault
    ProtocolError = ProtocolError
    ResponseError = ResponseError
    MAXINT = Int(xmlrpc.client.MAXINT)
    MININT = Int(xmlrpc.client.MININT)
    PARSE_ERROR = Int(xmlrpc.client.PARSE_ERROR)
    SERVER_ERROR = Int(xmlrpc.client.SERVER_ERROR)
    APPLICATION_ERROR = Int(xmlrpc.client.APPLICATION_ERROR)
    SYSTEM_ERROR = Int(xmlrpc.client.SYSTEM_ERROR)
    TRANSPORT_ERROR = Int(xmlrpc.client.TRANSPORT_ERROR)
    NOT_WELLFORMED_ERROR = Int(xmlrpc.client.NOT_WELLFORMED_ERROR)
    UNSUPPORTED_ENCODING = Int(xmlrpc.client.UNSUPPORTED_ENCODING)
    INVALID_ENCODING_CHAR = Int(xmlrpc.client.INVALID_ENCODING_CHAR)
    INVALID_XMLRPC = Int(xmlrpc.client.INVALID_XMLRPC)
    METHOD_NOT_FOUND = Int(xmlrpc.client.METHOD_NOT_FOUND)
    INVALID_METHOD_PARAMS = Int(xmlrpc.client.INVALID_METHOD_PARAMS)
    INTERNAL_ERROR = Int(xmlrpc.client.INTERNAL_ERROR)

    @staticmethod
    def dumps(
        params: object,
        methodname: object = None,
        methodresponse: object = None,
        encoding: object = None,
        allow_none: object = False,
    ) -> Str:
        return Str(
            answer(
                ERRORS,
                xmlrpc.client.dumps,
                python_s(xmlrpc.client.Fault, params)
                if isinstance(params, Fault)
                else _a_tuple(params, "dumps"),
                _optional_str(methodname, "dumps", "methodname"),
                None if _is_absent(methodresponse) else bool(to_python(methodresponse)),
                _optional_str(encoding, "dumps", "encoding"),
                a_flag(allow_none, "dumps", "allow_none"),
            )
        )

    @staticmethod
    def loads(
        data: object,
        use_datetime: object = False,
        use_builtin_types: object = False,
    ) -> Tuple:
        raw = _faithful(data)
        if not isinstance(raw, str | bytes):
            raise mirrors.TypeError(
                f"#loads's data must be a str or a bytes, got {_kind(data)}"
            )
        params, method = answer(
            ERRORS,
            xmlrpc.client.loads,
            raw,
            a_flag(use_datetime, "loads", "use_datetime"),
            a_flag(use_builtin_types, "loads", "use_builtin_types"),
        )
        return Tuple(poop(params), to_poop(method))  # ty: ignore[invalid-argument-type]
