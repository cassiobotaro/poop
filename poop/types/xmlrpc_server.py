"""`Xmlrpc.server`: Python's `xmlrpc.server`, as a class held by `Xmlrpc`.

Reached as an attribute of `Xmlrpc`
(`doc/adr/0176-xmlrpc-is-an-injected-class-holding-client-and-server.md`). A
server calls a program's blocks and methods: each call's parameters reach
them as POOP values, and what they answer is marshalled as its native twin.
An instance registered whole answers the methods its class defines; a name
that starts with `_` is never called, as in Python.
"""

import inspect
import pydoc
import xmlrpc.client
import xmlrpc.server
from contextlib import suppress
from typing import TYPE_CHECKING, Any, ClassVar, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_block
from poop.types._bridge import to_poop, to_python
from poop.types._bytes_like import bytes_like
from poop.types._descriptor import message
from poop.types._error_fields import python_s
from poop.types._hooked import crossing
from poop.types._network import (
    a_flag,
    a_str,
    an_optional_str,
    answer,
)
from poop.types._unequal import overrides
from poop.types._unwrap import _is_absent
from poop.types.http_server import BaseHTTPRequestHandler
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import MessageNotUnderstood, Object
from poop.types.socketserver_ import TCPServer, _static
from poop.types.urllib_request import _kind
from poop.types.xmlrpc_client import ERRORS, Fault, native, poop

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.bytes import Bytes
    from poop.types.dict import Dict
    from poop.types.list import List
    from poop.types.none import NoneClass
    from poop.types.string import Str


class SimpleXMLRPCRequestHandler(
    BaseHTTPRequestHandler, name="SimpleXMLRPCRequestHandler"
):
    """The handler a server answers with; a program subclasses it to set `rpc_paths`.

    One of `Http.server`'s, as Python's is, so it answers that one's messages
    and a program overrides them.
    """

    __slots__ = ()

    _native_base = xmlrpc.server.SimpleXMLRPCRequestHandler
    _settings = (*BaseHTTPRequestHandler._settings, "rpc_paths", "encode_threshold")
    _sent = (
        *BaseHTTPRequestHandler._sent,
        "accept_encodings",
        "decode_request_content",
        "is_rpc_path_valid",
        "report_404",
    )

    rpc_paths: ClassVar[object] = to_poop(
        xmlrpc.server.SimpleXMLRPCRequestHandler.rpc_paths
    )
    encode_threshold: ClassVar[object] = Int(1400)
    wbufsize = Int(xmlrpc.server.SimpleXMLRPCRequestHandler.wbufsize)
    disable_nagle_algorithm = to_poop(True)

    def do_POST(self) -> NoneClass:
        self._python("do_POST")
        return none

    def is_rpc_path_valid(self) -> Boolean:
        return to_poop(bool(self._python("is_rpc_path_valid")))

    def report_404(self) -> NoneClass:
        self._python("report_404")
        return none

    def accept_encodings(self) -> Dict:
        return to_poop(self._python("accept_encodings"))

    def decode_request_content(self, data: Bytes) -> Bytes | NoneClass:
        found = self._python(
            "decode_request_content",
            bytes(bytes_like(data, "decode_request_content")),
        )
        return to_poop(found)


class DocXMLRPCRequestHandler(
    SimpleXMLRPCRequestHandler, name="DocXMLRPCRequestHandler"
):
    """The handler a `DocXMLRPCServer` answers with, which also serves its documentation."""

    __slots__ = ()

    _native_base = xmlrpc.server.DocXMLRPCRequestHandler

    def do_GET(self) -> NoneClass:
        self._python("do_GET")
        return none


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
    return value._native_handler()


def _called(block: Callable[..., object]) -> Callable[..., object]:
    """`block` as a server calls it: native parameters in, a native value out."""

    def call(*params: object) -> object:
        try:
            return native(block(*(poop(p) for p in params)))
        except Fault as exc:
            # The one error a server sends as it is, and reads as Python's.
            raise python_s(xmlrpc.client.Fault, exc) from None
        except MessageNotUnderstood as exc:
            # A server names an error's class to the client: the program's.
            raise mirrors.AttributeError(str(exc)) from None

    # What `system.methodHelp` and the documentation page read off it.
    own = getattr(block, "_fn", block)
    call.__doc__ = pydoc.getdoc(own)
    with suppress(TypeError, ValueError):
        cast("Any", call).__signature__ = inspect.signature(own)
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


# What Python's server asks an instance that defines it: to answer every call
# itself, and to describe what it answers.
_DELEGATED = ("_dispatch", "_get_method_argstring", "_listMethods", "_methodHelp")


class _Instance:
    # What a server holds for `register_instance`, over a POOP instance. Python
    # reads a method off it as off the program's object, so it answers the
    # methods the program's classes define and nothing else.

    def __init__(self, instance: object, *, dotted: bool, path: str = "") -> None:
        self._instance = instance
        self._dotted = dotted
        self._path = path
        for name in _DELEGATED:
            if overrides(instance, name):
                vars(self)[name] = _called(getattr(instance, name))

    def __dir__(self) -> list[str]:
        return _own_methods(self._instance)

    def __getattr__(self, name: str) -> object:
        if name.startswith("_"):
            raise AttributeError(name)
        if name in _own_methods(self._instance):
            return _called(getattr(self._instance, name))
        if not self._dotted:
            raise AttributeError(name)
        found = getattr(self._instance, name)
        return _Instance(found, dotted=True, path=f"{self._path}{name}.")

    def __call__(self, *_params: object) -> Never:
        raise mirrors.Exception(f'method "{self._path[:-1]}" is not supported')


# What the introspection methods ask the server, as `register_multicall_functions`
# and `register_introspection_functions` name them to a client.
_ASKED = {
    name: crossing(name, poop, native)
    for name in (
        "system_listMethods",
        "system_methodHelp",
        "system_methodSignature",
        "system_multicall",
    )
}


class SimpleXMLRPCServer(TCPServer, name="SimpleXMLRPCServer"):
    """A server answering XML-RPC calls with a program's blocks and methods.

    `Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 8000))`; it listens as
    soon as it is built, as Python's does. A context manager for `With`.
    """

    __slots__ = ()

    _native_class: ClassVar[type | None] = xmlrpc.server.SimpleXMLRPCServer
    _asked = _ASKED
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
        self._build(
            addr,
            requestHandler,
            to_poop(a_flag(bind_and_activate, selector, "bind_and_activate")),
            logRequests=a_flag(logRequests, selector, "logRequests"),
            allow_none=a_flag(allow_none, selector, "allow_none"),
            encoding=an_optional_str(encoding, selector, "encoding"),
            use_builtin_types=a_flag(use_builtin_types, selector, "use_builtin_types"),
        )

    def _handler(self, value: object, selector: str) -> type:
        return _handler(value, type(self)._handler_base, selector)

    def _made(
        self, native_class: type, where: object, handler: type, **options: object
    ) -> Any:  # noqa: ANN401 — Python's server
        return answer(
            ERRORS, native_class, where, handler, bind_and_activate=False, **options
        )

    def system_listMethods(self) -> List:
        return poop(self._base().system_listMethods())

    def system_methodSignature(self, method_name: Str) -> Str:
        name = a_str(method_name, "system_methodSignature", "method_name")
        return poop(self._base().system_methodSignature(name))

    def system_methodHelp(self, method_name: Str) -> Str:
        name = a_str(method_name, "system_methodHelp", "method_name")
        return poop(self._base().system_methodHelp(name))

    def system_multicall(self, call_list: List) -> List:
        return poop(self._base().system_multicall(native(call_list)))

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
        dotted = a_flag(allow_dotted_names, "register_instance", "allow_dotted_names")
        self._native.register_instance(_Instance(instance, dotted=dotted), dotted)
        return none

    def register_introspection_functions(self) -> NoneClass:
        self._native.register_introspection_functions()
        return none

    def register_multicall_functions(self) -> NoneClass:
        self._native.register_multicall_functions()
        return none


@final
class DocXMLRPCServer(SimpleXMLRPCServer, name="DocXMLRPCServer"):
    """A server that also answers `GET` with a page documenting its methods."""

    __slots__ = ()

    _native_class = xmlrpc.server.DocXMLRPCServer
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
