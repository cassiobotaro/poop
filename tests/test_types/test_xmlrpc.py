import threading
import time
import xmlrpc.client
import xmlrpc.server
from typing import TYPE_CHECKING, Any, Self

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._network import is_serving
from poop.types._selectors import is_message
from poop.types.boolean import false
from poop.types.float import Float
from poop.types.int import Int
from poop.types.none import none
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.xmlrpc_client import ClientModule
from poop.types.xmlrpc_server import ServerModule, SimpleXMLRPCServer
from tests._servers import free_port

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

# The parser, marshaller and transport machinery a program never reaches for
# (ADR 256).
_CLIENT_LEFT_OUT = {
    "Transport",
    "SafeTransport",
    "ExpatParser",
    "FastMarshaller",
    "FastParser",
    "FastUnmarshaller",
    "Marshaller",
    "Unmarshaller",
    "MultiCallIterator",
    "GzipDecodedResponse",
    "getparser",
    "gzip_encode",
    "gzip_decode",
    "escape",
    "boolean",
    "Boolean",
    "WRAPPERS",
    "Server",
}
# What `xmlrpc.client` imports for itself.
_IMPORTED = {
    "BytesIO",
    "Decimal",
    "base64",
    "datetime",
    "errno",
    "expat",
    "gzip",
    "http",
    "sys",
    "time",
    "urllib",
}
# Only the two servers and their handlers: CGI, the multi-path server and
# the documentation machinery are left out (ADR 256).
_SERVER_KEPT = {
    "SimpleXMLRPCServer",
    "DocXMLRPCServer",
    "SimpleXMLRPCRequestHandler",
    "DocXMLRPCRequestHandler",
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


class _Api:
    def echo(self, value: object) -> object:
        return value

    def boom(self) -> None:
        raise ValueError("nope")


@pytest.fixture
def remote() -> Iterator[str]:
    """A Python XML-RPC server on loopback, answering `add`, `echo` and `boom`."""
    server = xmlrpc.server.SimpleXMLRPCServer(
        ("127.0.0.1", 0), logRequests=False, allow_none=True
    )
    server.register_function(lambda a, b: a + b, "add")
    server.register_instance(_Api())
    server.register_introspection_functions()
    server.register_multicall_functions()
    thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    yield f"http://{host}:{port}"
    server.shutdown()
    server.server_close()


class _Caller:
    """Calls a server the program is about to start, from a daemon thread."""

    def __init__(self, port: int, calls: Callable[[Any], list[object]]) -> None:
        self.results: list[object] = []
        self._port = port
        self._calls = calls
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        for _ in range(200):
            try:
                with xmlrpc.client.ServerProxy(
                    f"http://127.0.0.1:{self._port}"
                ) as proxy:
                    self.results = self._calls(proxy)
                    return
            except OSError:
                time.sleep(0.02)

    def __enter__(self) -> Self:
        self._thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._thread.join(10)


def _fault(call: Callable[[], object]) -> str:
    try:
        call()
    except xmlrpc.client.Fault as fault:
        return fault.faultString
    return "no fault"


# Xmlrpc, its modules.


def test_xmlrpc_holds_client_and_server(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _printed(
            "Xmlrpc.name().print()\nXmlrpc.client.name().print()\n"
            "Xmlrpc.server.name().print()",
            capsys,
        )
        == "Xmlrpc\nXmlrpc.client\nXmlrpc.server\n"
    )


def test_client_mirrors_xmlrpc_client_but_its_machinery() -> None:
    public = {name for name in vars(xmlrpc.client) if not name.startswith("_")}
    mirrored = {name for name in vars(ClientModule) if is_message(name)}
    assert mirrored == public - _CLIENT_LEFT_OUT - _IMPORTED


def test_server_holds_its_servers_and_handlers() -> None:
    assert {name for name in vars(ServerModule) if is_message(name)} == _SERVER_KEPT
    assert set(vars(xmlrpc.server)) >= _SERVER_KEPT


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("Xmlrpc()", "Xmlrpc has no instances"),
        ("Xmlrpc.client()", "Xmlrpc.client has no instances"),
        ("Xmlrpc.server()", "Xmlrpc.server has no instances"),
    ],
)
def test_the_modules_have_no_instances(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_xmlrpc_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Xmlrpc = 1")


# The client.


def test_a_proxy_calls_remote_methods_by_message(
    remote: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'proxy = Xmlrpc.client.ServerProxy("{remote}", allow_none=True)\n'
        "proxy.add(2, 3).print()\n"
        'proxy.echo(["a", 1, 2.5, True]).print()\n'
        'proxy.echo({"k": (1, 2)}).at("k").print()\n'
        "proxy.echo(None).print()\n"
        "proxy.system.listMethods().includes('add').print()\n"
        "proxy.add.print()\n"
        "proxy.system.listMethods.print()\n"
        'proxy("close")()\n'
    )
    assert _printed(source, capsys) == (
        "5\na 1 2.5 True\n1 2\nNone\nTrue\n<method add>\n<method listMethods>\n"
    )


def test_binary_and_date_time_cross_as_poop_types(
    remote: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'With(lambda: Xmlrpc.client.ServerProxy("{remote}")).do(lambda proxy: [\n'
        '    proxy.echo(Xmlrpc.client.Binary(b"\\x00\\x01")).data.print(),\n'
        '    proxy.echo(Xmlrpc.client.Binary(b"ab")).print(),\n'
        '    proxy.echo(Xmlrpc.client.DateTime("20260101T10:00:00")).value.print(),\n'
        '    proxy.echo(Xmlrpc.client.DateTime("20260101T10:00:00")).print(),\n'
        '    Xmlrpc.client.DateTime("20260101T10:00:00").timetuple().tm_year.print(),\n'
        '    (Xmlrpc.client.Binary(b"a") == Xmlrpc.client.Binary(b"a")).print(),\n'
        '    (Xmlrpc.client.DateTime("20260101T10:00:00") == Xmlrpc.client.DateTime("20260101T10:00:00")).print(),\n'
        '    set([Xmlrpc.client.Binary(b"a"), Xmlrpc.client.DateTime(0)]).len().print(),\n'
        "])\n"
    )
    assert _printed(source, capsys) == (
        "b'\\x00\\x01'\n<Binary b'ab'>\n20260101T10:00:00\n20260101T10:00:00\n"
        "2026\nTrue\nTrue\n2\n"
    )


def test_a_remote_failure_is_a_fault(
    remote: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'proxy = Xmlrpc.client.ServerProxy("{remote}")\n'
        "Try(lambda: proxy.boom()).except_(Xmlrpc.client.Fault, lambda e: [\n"
        "    e.faultCode.print(), e.faultString.print(),\n"
        "    e.is_instance(Xmlrpc.client.Error).print(),\n"
        "]).run()\n"
        "Try(lambda: proxy.nothing()).except_(Xmlrpc.client.Fault, "
        "lambda e: e.faultString.print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "1\n<class 'ValueError'>:nope\nTrue\n"
        "<class 'Exception'>:method \"nothing\" is not supported\n"
    )


def test_a_wrong_path_is_a_protocol_error(
    remote: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'proxy = Xmlrpc.client.ServerProxy("{remote}/nowhere")\n'
        "Try(lambda: proxy.add(1, 2)).except_(Xmlrpc.client.ProtocolError, lambda e: [\n"
        "    e.errcode.print(), e.errmsg.print(), e.url.endswith('/nowhere').print(),\n"
        "]).run()\n"
    )
    assert _printed(source, capsys) == "404\nNot Found\nTrue\n"


def test_a_refused_connection_is_an_os_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f'proxy = Xmlrpc.client.ServerProxy("http://127.0.0.1:{free_port()}")\n'
        "Try(lambda: proxy.add(1, 2)).except_(OSError, "
        "lambda e: e.is_instance(OSError).print()).run()\n"
    )
    assert _printed(source, capsys) == "True\n"


def test_a_multicall_answers_a_list(
    remote: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'proxy = Xmlrpc.client.ServerProxy("{remote}")\n'
        "calls = Xmlrpc.client.MultiCall(proxy)\n"
        "calls.add(1, 2)\n"
        'calls.echo("hi")\n'
        "calls.print()\n"
        "calls().print()\n"
    )
    assert _printed(source, capsys) == "<MultiCall>\n3 hi\n"


def test_a_proxy_takes_headers_and_prints_its_uri(
    remote: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'proxy = Xmlrpc.client.ServerProxy("{remote}", headers=[("X-Test", "1")])\n'
        "proxy.add(1, 1).print()\n"
        "proxy.print()\n"
    )
    host = remote.removeprefix("http://")
    assert _printed(source, capsys) == f"2\n<ServerProxy for {host}/RPC2>\n"


def test_dumps_and_loads_marshal_poop_values(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'text = Xmlrpc.client.dumps((1, "a", [True]), "go")\n'
        'text.includes("<methodName>go</methodName>").print()\n'
        "Xmlrpc.client.loads(text).print()\n"
        "Xmlrpc.client.loads(text.encode()).at(1).print()\n"
        "Xmlrpc.client.loads(Xmlrpc.client.dumps((Xmlrpc.client.Binary(b'z'),), "
        "methodresponse=True)).print()\n"
        "Xmlrpc.client.MAXINT.print()\n"
        "Xmlrpc.client.METHOD_NOT_FOUND.print()\n"
        'Try(lambda: Xmlrpc.client.loads("<bad")).except_(Exception, '
        "lambda e: e.kind().name().print()).run()\n"
        "Try(lambda: Xmlrpc.client.dumps((Xmlrpc.client.MAXINT + 1,))).except_(Exception, "
        "lambda e: e.kind().name().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "True\n(1, 'a', [True]) go\ngo\n(<Binary b'z'>,) None\n2147483647\n-32601\n"
        "Exception\nOverflowError\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Xmlrpc.client.ServerProxy(1)",
            "#ServerProxy's uri must be a str, got an int",
        ),
        (
            'Xmlrpc.client.ServerProxy("http://x", 1)',
            "#ServerProxy's transport must be none",
        ),
        (
            'Xmlrpc.client.ServerProxy("https://x", context=1)',
            "#ServerProxy's context must be an SSLContext or none, got an int",
        ),
        (
            'Xmlrpc.client.ServerProxy("http://x", headers=[1])',
            "#ServerProxy's headers must be a list of (str, str) tuples, got a list",
        ),
        (
            'Xmlrpc.client.ServerProxy("ftp://x")',
            "OSError: unsupported XML-RPC protocol",
        ),
        ('Xmlrpc.client.ServerProxy("http://x")("open")', "answers only 'close'"),
        ("Xmlrpc.client.MultiCall(1)", "#MultiCall's server must be a ServerProxy"),
        ("Xmlrpc.client.Binary(1)", "#Binary's data must be a bytes, got an int"),
        ("Xmlrpc.client.DateTime(True)", "#DateTime's value must be a str"),
        ("Xmlrpc.client.dumps([1])", "#dumps's params must be a tuple, got a list"),
        (
            "Xmlrpc.client.loads(1)",
            "#loads's data must be a str or a bytes, got an int",
        ),
        (
            'Xmlrpc.client.ServerProxy("http://x").add.does_not_understand("y").print()',
            "",
        ),
    ],
)
def test_the_client_refuses_a_wrong_kind(source: str, sentence: str) -> None:
    if not sentence:
        Interpreter().run_source(source)
        return
    assert sentence in _refusal(source)


@pytest.mark.parametrize(
    ("receiver", "label"),
    [
        ('Xmlrpc.client.ServerProxy("http://127.0.0.1:1")', "ServerProxy"),
        ('Xmlrpc.client.ServerProxy("http://127.0.0.1:1").add', "method"),
        (
            'Xmlrpc.client.MultiCall(Xmlrpc.client.ServerProxy("http://127.0.0.1:1"))',
            "MultiCall",
        ),
    ],
)
@pytest.mark.parametrize("name", ["__init__", "_ServerProxy__request", "_x"])
def test_a_private_name_is_not_a_remote_method(
    receiver: str, label: str, name: str
) -> None:
    # `does_not_understand` is a public message a program can send with any
    # string. A private name would read the native proxy's own attributes:
    # `__init__`, then its `__globals__`, reached every module `xmlrpc.client`
    # imports, `os.system` included.
    assert f"{label} does not understand #{name}" in _refusal(
        f'{receiver}.does_not_understand("{name}")'
    )


def test_a_remote_method_has_no_constructor() -> None:
    assert "method has no constructor" in _refusal(
        'Xmlrpc.client.ServerProxy("http://x").add.class_()()'
    )


# The server.

_GREETER = """
class Greeter:
    prefix = "hello "
    def greet(self, name):
        return self.prefix + name
    def boom(self):
        ValueError.raise_("nope")
    def _secret(self):
        return "hidden"
    def tools(self):
        return self
"""


def test_a_server_answers_with_blocks_and_methods(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = _GREETER + (
        "server = Xmlrpc.server.SimpleXMLRPCServer("
        f'("127.0.0.1", {port}), logRequests=False)\n'
        "server.timeout = 5\n"
        "server.timeout.print()\n"
        'server.register_function(lambda a, b: a + b, "add")\n'
        'server.register_function(Greeter().greet, "hi").print()\n'
        "server.register_function(Greeter().tools)\n"
        "server.register_instance(Greeter())\n"
        "server.register_introspection_functions()\n"
        "range(6).do(lambda _: server.handle_request())\n"
        "server.server_address.at(1).print()\n"
        "server.fileno().is_instance(int).print()\n"
        "server.server_close()\n"
    )

    def calls(proxy: Any) -> list[object]:
        return [
            proxy.add(2, 3),
            proxy.hi("bo"),
            proxy.greet("ana"),
            proxy.system.listMethods(),
            _fault(proxy.boom),
            _fault(proxy._secret),
        ]

    with _Caller(port, calls) as caller:
        printed = _printed(source, capsys)
    assert caller.results == [
        5,
        "hello bo",
        "hello ana",
        [
            "add",
            "boom",
            "greet",
            "hi",
            "system.listMethods",
            "system.methodHelp",
            "system.methodSignature",
            "tools",
        ],
        "<class 'ValueError'>:nope",
        "<class 'Exception'>:method \"_secret\" is not supported",
    ]
    assert printed == f"5\n<block>\n{port}\nTrue\n"


def test_dotted_names_reach_an_instance_s_objects(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = _GREETER + (
        "class Front(Greeter):\n"
        "    def __init__(self):\n"
        "        self.back = Greeter()\n"
        "server = Xmlrpc.server.SimpleXMLRPCServer("
        f'("127.0.0.1", {port}), logRequests=False)\n'
        "server.timeout = 5\n"
        "server.register_instance(Front(), allow_dotted_names=True)\n"
        "server.register_multicall_functions()\n"
        "With(lambda: server).do(lambda s: range(3).do(lambda _: s.handle_request()))\n"
    )

    def calls(proxy: Any) -> list[object]:
        many = xmlrpc.client.MultiCall(proxy)
        many.greet("bo")
        many.back.greet("cy")
        results = many()
        return [
            proxy.back.greet("al"),
            [results[0], results[1]],
            _fault(proxy._x.greet),
        ]

    with _Caller(port, calls) as caller:
        _printed(source, capsys)
    assert caller.results == [
        "hello al",
        ["hello bo", "hello cy"],
        "<class 'Exception'>:method \"_x.greet\" is not supported",
    ]


def test_a_handler_subclass_sets_the_paths(capsys: pytest.CaptureFixture[str]) -> None:
    port = free_port()
    source = (
        "class Handler(Xmlrpc.server.SimpleXMLRPCRequestHandler):\n"
        '    rpc_paths = ("/api",)\n'
        "server = Xmlrpc.server.SimpleXMLRPCServer("
        f'("127.0.0.1", {port}), Handler, logRequests=False)\n'
        "server.timeout = 5\n"
        'server.register_function(lambda: "pong", "ping")\n'
        "server.handle_request()\n"
        "server.handle_request()\n"
        "server.server_close()\n"
    )

    def calls(proxy: Any) -> list[object]:
        api = xmlrpc.client.ServerProxy(f"http://127.0.0.1:{port}/api")
        try:
            proxy.ping()
        except xmlrpc.client.ProtocolError as error:
            return [api.ping(), error.errcode]
        return []

    with _Caller(port, calls) as caller:
        _printed(source, capsys)
    assert caller.results == ["pong", 404]


def test_a_doc_server_serves_its_documentation(
    capsys: pytest.CaptureFixture[str],
) -> None:
    port = free_port()
    source = (
        "server = Xmlrpc.server.DocXMLRPCServer("
        f'("127.0.0.1", {port}), logRequests=False)\n'
        "server.timeout = 5\n"
        'server.set_server_title("Tools")\n'
        'server.set_server_name("Tool server")\n'
        'server.set_server_documentation("Answers ping.")\n'
        'server.register_function(lambda: "pong", "ping")\n'
        "server.handle_request()\n"
        "server.print()\n"
        "server.server_close()\n"
    )
    page: list[str] = []

    def calls(_proxy: Any) -> list[object]:
        import urllib.request  # noqa: PLC0415 — only this test reads a page

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as response:
            page.append(response.read().decode())
        return []

    with _Caller(port, calls):
        printed = _printed(source, capsys)
    assert "Tool server" in page[0]
    assert "Answers&nbsp;ping." in page[0]
    assert printed == f"<DocXMLRPCServer 127.0.0.1:{port}>\n"


def test_serve_forever_answers_until_shut_down(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # POOP has no threads to shut a server down from, so the test does it.
    built: list[xmlrpc.server.SimpleXMLRPCServer] = []

    class Recorded(xmlrpc.server.SimpleXMLRPCServer):
        def server_activate(self) -> None:
            built.append(self)
            super().server_activate()

    monkeypatch.setattr(SimpleXMLRPCServer, "_native_class", Recorded)
    port = free_port()
    source = (
        "server = Xmlrpc.server.SimpleXMLRPCServer("
        f'("127.0.0.1", {port}), logRequests=False)\n'
        'server.register_function(lambda: "pong", "ping")\n'
        "server.serve_forever(0.01)\n"
        "server.server_close()\n"
        '"stopped".print()\n'
    )

    def calls(proxy: Any) -> list[object]:
        answer = proxy.ping()
        threading.Thread(target=built[0].shutdown, daemon=True).start()
        return [answer]

    with _Caller(port, calls) as caller:
        printed = _printed(source, capsys)
    assert caller.results == ["pong"]
    assert printed == "stopped\n"


def test_shutdown_stops_serve_forever_from_another_thread() -> None:
    server = SimpleXMLRPCServer(Tuple(Str("127.0.0.1"), Int(0)), logRequests=false)
    thread = threading.Thread(target=server.serve_forever, args=(Float(0.01),))
    thread.start()
    # Sent before the loop starts, shutdown would find nothing to stop.
    deadline = time.monotonic() + 5
    while not is_serving(server._native) and time.monotonic() < deadline:
        time.sleep(0.01)
    assert server.shutdown() is none
    thread.join(5)
    assert not thread.is_alive()
    server.server_close()


def test_shutdown_from_inside_serve_forever_is_refused(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Python's would wait for the loop the method runs in, forever.
    built: list[xmlrpc.server.SimpleXMLRPCServer] = []

    class Recorded(xmlrpc.server.SimpleXMLRPCServer):
        def server_activate(self) -> None:
            built.append(self)
            super().server_activate()

    monkeypatch.setattr(SimpleXMLRPCServer, "_native_class", Recorded)
    port = free_port()
    source = (
        "server = Xmlrpc.server.SimpleXMLRPCServer("
        f'("127.0.0.1", {port}), logRequests=False)\n'
        "server.register_function(lambda: Try(lambda: server.shutdown())"
        '.except_(RuntimeError, lambda e: e.message()).run(), "stop")\n'
        "server.serve_forever(0.01)\n"
        "server.server_close()\n"
        '"stopped".print()\n'
    )

    def calls(proxy: Any) -> list[object]:
        answer = proxy.stop()
        threading.Thread(target=built[0].shutdown, daemon=True).start()
        return [answer]

    with _Caller(port, calls) as caller:
        printed = _printed(source, capsys)
    assert caller.results == [
        "#shutdown would wait forever: it was sent from inside the "
        "serve_forever it waits on, which cannot stop while it waits"
    ]
    assert printed == "stopped\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            'Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0), 1)',
            "#SimpleXMLRPCServer's requestHandler must be a subclass of "
            "SimpleXMLRPCRequestHandler, got an int",
        ),
        (
            'Xmlrpc.server.DocXMLRPCServer(("127.0.0.1", 0), '
            "Xmlrpc.server.SimpleXMLRPCRequestHandler)",
            "must be a subclass of DocXMLRPCRequestHandler",
        ),
        (
            "class H(Xmlrpc.server.SimpleXMLRPCRequestHandler):\n"
            "    rpc_paths = 1\n"
            'Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0), H)',
            "H's rpc_paths must be a tuple of str, got an int",
        ),
        (
            'Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0), logRequests=1)',
            "#SimpleXMLRPCServer's logRequests must be a bool, got an int",
        ),
        (
            'server = Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0))\n'
            "server.register_function(lambda a: a)",
            "#register_function's name must be given for a lambda",
        ),
        (
            'server = Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0))\n'
            "server.register_function(1)",
            "#register_function expects a block or a method, got an int",
        ),
        (
            'server = Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0))\n'
            'server.timeout = "x"',
            "#timeout must be an int, a float or none, got a str",
        ),
        (
            'server = Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0))\n'
            'server.serve_forever("x")',
            "#serve_forever's poll_interval must be an int or a float, got a str",
        ),
        (
            'server = Xmlrpc.server.DocXMLRPCServer(("127.0.0.1", 0))\n'
            "server.set_server_title(None)",
            "#set_server_title's server_title must be a str, got a NoneType",
        ),
        (
            "Xmlrpc.server.SimpleXMLRPCRequestHandler()",
            "SimpleXMLRPCRequestHandler has no constructor",
        ),
    ],
)
def test_the_server_refuses_a_wrong_kind(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_a_taken_address_is_an_os_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'first = Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0), logRequests=False)\n'
        "Try(lambda: Xmlrpc.server.SimpleXMLRPCServer(first.server_address, "
        "logRequests=False)).except_(OSError, lambda e: e.is_instance(OSError).print()).run()\n"
        "first.server_close()\n"
    )
    assert _printed(source, capsys) == "True\n"
