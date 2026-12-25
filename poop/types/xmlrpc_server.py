"""`Xmlrpc.server`: Python's `xmlrpc.server`, as a class held by `Xmlrpc`.

Reached as an attribute of `Xmlrpc`
(`doc/adr/0176-xmlrpc-is-an-injected-class-holding-client-and-server.md`). A
server calls a program's blocks and methods: each call's parameters reach
them as POOP values, and what they answer is marshalled as its native twin.
An instance registered whole answers the methods its class defines; a name
that starts with `_` is never called, as in Python.
"""

import xmlrpc.client
import xmlrpc.server
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, final

from poop.types import mirrors
from poop.types._argument import a_block
from poop.types._bridge import to_poop, to_python
from poop.types._descriptor import message
from poop.types._error_fields import python_s
from poop.types._network import (
    a_flag,
    a_str,
    an_address,
    an_optional_str,
    answer,
)
from poop.types._unwrap import _is_absent
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.socketserver_ import Reporting
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.urllib_request import _kind
from poop.types.xmlrpc_client import ERRORS, Fault, native, poop

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass


class SimpleXMLRPCRequestHandler(Object, name="SimpleXMLRPCRequestHandler"):
    """The handler a server answers with; a program subclasses it to set `rpc_paths`."""

    __slots__ = ()

    _native_base: ClassVar[type] = xmlrpc.server.SimpleXMLRPCRequestHandler

    rpc_paths: ClassVar[object] = Tuple(Str("/"), Str("/RPC2"))
    encode_threshold: ClassVar[object] = Int(1400)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — a server builds one per request"
        )


class DocXMLRPCRequestHandler(
    SimpleXMLRPCRequestHandler, name="DocXMLRPCRequestHandler"
):
    """The handler a `DocXMLRPCServer` answers with, which also serves its documentation."""

    __slots__ = ()

    _native_base = xmlrpc.server.DocXMLRPCRequestHandler


def _static(poop_class: type, name: str) -> object:
    """A handler setting, read off the class; `SimpleXMLRPCRequestHandler` holds each."""
    return next(vars(k)[name] for k in poop_class.__mro__ if name in vars(k))


def _handler(
    value: object, base: type[SimpleXMLRPCRequestHandler], selector: str
) -> type:
    if _is_absent(value):
        value = base
    if not (isinstance(value, type) and issubclass(value, base)):
        raise mirrors.TypeError(
            f"#{selector}'s requestHandler must be a subclass of {base.__name__}, "
            f"got {_kind(value)}"
        )
    paths = to_python(_static(value, "rpc_paths"))
    if not isinstance(paths, tuple | list) or not all(
        isinstance(p, str) for p in paths
    ):
        raise mirrors.TypeError(
            f"{value.__name__}'s rpc_paths must be a tuple of str, got "
            f"{_kind(_static(value, 'rpc_paths'))}"
        )
    threshold = to_python(_static(value, "encode_threshold"))
    return type(
        f"_Native{value.__name__}",
        (value._native_base,),
        {"rpc_paths": tuple(paths), "encode_threshold": threshold},
    )


def _called(block: Callable[..., object]) -> Callable[..., object]:
    """`block` as a server calls it: native parameters in, a native value out."""

    def call(*params: object) -> object:
        try:
            return native(block(*(poop(p) for p in params)))
        except Fault as exc:
            # The one error a server sends as it is, and reads as Python's.
            raise python_s(xmlrpc.client.Fault, exc) from None

    return call


def _own_methods(instance: object) -> list[str]:
    """The public methods the program's classes define, not POOP's own."""
    names: set[str] = set()
    for klass in type(instance).__mro__:
        if klass.__module__ != "__main__":
            continue
        names.update(
            name
            for name, value in vars(klass).items()
            if not name.startswith("_") and isinstance(value, message)
        )
    return sorted(names)


class _Instance:
    """What a server dispatches to for `register_instance`, over a POOP instance."""

    def __init__(self, instance: object, *, dotted: bool) -> None:
        self._instance = instance
        self._dotted = dotted

    def _listMethods(self) -> list[str]:
        return _own_methods(self._instance)

    def _dispatch(self, method: str, params: tuple[object, ...]) -> object:
        """`method` sent to the instance: only a method a program's class defines."""
        *path, last = method.split(".") if self._dotted else [method]
        owner = self._instance
        for part in path:
            if part.startswith("_"):
                break
            owner = getattr(owner, part)
        else:
            if last in _own_methods(owner):
                return _called(getattr(owner, last))(*params)
        raise mirrors.Exception(f'method "{method}" is not supported')


class _NativeServer(Reporting, xmlrpc.server.SimpleXMLRPCServer):
    pass


class _NativeDocServer(Reporting, xmlrpc.server.DocXMLRPCServer):
    pass


class SimpleXMLRPCServer(Object, name="SimpleXMLRPCServer"):
    """A server answering XML-RPC calls with a program's blocks and methods.

    `Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 8000))`; it listens as
    soon as it is built, as Python's does. A context manager for `With`.
    """

    __slots__ = ("_native",)

    _native: Any
    _native_class: ClassVar[type] = _NativeServer
    _handler_base: ClassVar[type[SimpleXMLRPCRequestHandler]] = (
        SimpleXMLRPCRequestHandler
    )

    def __init__(  # noqa: PLR0913, PLR0917 — Python's own parameters
        self,
        addr: object,
        requestHandler: object = None,  # noqa: N803 — Python's name
        logRequests: object = True,  # noqa: N803 — Python's name and default
        allow_none: object = False,
        encoding: object = None,
        bind_and_activate: object = True,
        use_builtin_types: object = False,
    ) -> None:
        selector = type(self).__name__
        self._native = answer(
            ERRORS,
            type(self)._native_class,
            an_address(addr, selector, "addr"),
            _handler(requestHandler, type(self)._handler_base, selector),
            a_flag(logRequests, selector, "logRequests"),
            a_flag(allow_none, selector, "allow_none"),
            an_optional_str(encoding, selector, "encoding"),
            a_flag(bind_and_activate, selector, "bind_and_activate"),
            a_flag(use_builtin_types, selector, "use_builtin_types"),
        )

    def register_function(self, function: object = None, name: object = None) -> object:
        """A block called by `name`, or by the method's own name when it has one."""
        block: Callable[..., object] = a_block(
            function, "register_function", "a block or a method", spelt="lambda a, b: …"
        )
        selector = an_optional_str(name, "register_function", "name")
        if selector is None:
            selector = getattr(getattr(block, "_fn", block), "__name__", "<lambda>")
            if selector == "<lambda>":
                raise mirrors.TypeError(
                    "#register_function's name must be given for a lambda, "
                    'as in register_function(lambda a, b: a + b, "add")'
                )
        self._native.register_function(_called(block), selector)
        return function

    def register_instance(
        self,
        instance: object,
        allow_dotted_names: object = False,
    ) -> NoneClass:
        self._native.register_instance(
            _Instance(
                instance,
                dotted=a_flag(
                    allow_dotted_names, "register_instance", "allow_dotted_names"
                ),
            )
        )
        return none

    def register_introspection_functions(self) -> NoneClass:
        self._native.register_introspection_functions()
        return none

    def register_multicall_functions(self) -> NoneClass:
        self._native.register_multicall_functions()
        return none

    @property
    def server_address(self) -> Tuple:
        host, port = self._native.server_address[:2]
        return Tuple(Str(host), Int(port))

    @property
    def timeout(self) -> object:
        return to_poop(self._native.timeout)

    @timeout.setter
    def timeout(self, value: object) -> None:
        raw = to_python(value)
        if raw is not None and (
            not isinstance(raw, int | float) or isinstance(raw, bool)
        ):
            raise mirrors.TypeError(
                f"#timeout must be an int, a float or none, got {_kind(value)}"
            )
        self._native.timeout = raw

    def serve_forever(self, poll_interval: object = 0.5) -> NoneClass:
        raw = to_python(poll_interval)
        if not isinstance(raw, int | float) or isinstance(raw, bool):
            raise mirrors.TypeError(
                "#serve_forever's poll_interval must be an int or a float, "
                f"got {_kind(poll_interval)}"
            )
        answer(ERRORS, self._native.serve_forever, raw)
        return none

    def handle_request(self) -> NoneClass:
        answer(ERRORS, self._native.handle_request)
        return none

    def shutdown(self) -> NoneClass:
        self._native.shutdown()
        return none

    def server_close(self) -> NoneClass:
        self._native.server_close()
        return none

    def fileno(self) -> Int:
        return Int(self._native.fileno())

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self._native.server_close()

    def __str__(self) -> str:
        host, port = self._native.server_address[:2]
        return f"<{type(self).__name__} {host}:{port}>"


@final
class DocXMLRPCServer(SimpleXMLRPCServer, name="DocXMLRPCServer"):
    """A server that also answers `GET` with a page documenting its methods."""

    __slots__ = ()

    _native_class = _NativeDocServer
    _handler_base = DocXMLRPCRequestHandler

    def set_server_title(self, server_title: Str) -> NoneClass:
        self._native.set_server_title(_text(server_title, "set_server_title"))
        return none

    def set_server_name(self, server_name: Str) -> NoneClass:
        self._native.set_server_name(_text(server_name, "set_server_name"))
        return none

    def set_server_documentation(self, server_documentation: Str) -> NoneClass:
        self._native.set_server_documentation(
            _text(server_documentation, "set_server_documentation")
        )
        return none


def _text(value: object, selector: str) -> str:
    return a_str(value, selector, selector.removeprefix("set_"))


@final
class ServerModule(Object, name="Xmlrpc.server"):
    """Python's `xmlrpc.server`, as a class: `Xmlrpc.server.SimpleXMLRPCServer(addr)`.

    The CGI handlers, the multi-path server and the documentation machinery
    are left out (ADR 176).
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Xmlrpc.server has no instances — send its classes messages, "
            'as in Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 8000))'
        )

    SimpleXMLRPCServer = SimpleXMLRPCServer
    DocXMLRPCServer = DocXMLRPCServer
    SimpleXMLRPCRequestHandler = SimpleXMLRPCRequestHandler
    DocXMLRPCRequestHandler = DocXMLRPCRequestHandler
