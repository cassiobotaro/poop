"""What a Python class sends itself reaches the program's override (ADR 334).

`zipfile.ZipFile.__exit__` closes the file through `self.close()`, so a class
that writes its own `close` sees its block end. A POOP class wraps a native
object, and what that one sends itself has to be sent to the program's instead.

The messages are read off Python's own source, so a class a later Python adds,
or a method it starts to send itself, fails here until it is sent on.
"""

import ast
import functools
import importlib
import inspect
import pathlib
import struct
import textwrap
import wave
from typing import TYPE_CHECKING, Any

import pytest

from poop.interpreter import Interpreter
from poop.transformers import DEFAULT_NAMESPACE, _injected
from poop.types._selectors import is_message
from tests._servers import LineServer, server_context

if TYPE_CHECKING:
    from collections.abc import Iterator

TLS = pathlib.Path(__file__).parent / "_tls"

# The Python module or class behind each of POOP's names that is not the
# module of the same name in small letters.
_BEHIND = {
    "Async": "asyncio",
    "ChainMap": "collections.ChainMap",
    "Counter": "collections.Counter",
    "Date": "datetime.date",
    "DateTime": "datetime.datetime",
    "Decimal": "decimal.Decimal",
    "ElementTree": "xml.etree.ElementTree",
    "Fraction": "fractions.Fraction",
    "OrderedDict": "collections.OrderedDict",
    "Path": "pathlib.Path",
    "Time": "datetime.time",
    "TimeDelta": "datetime.timedelta",
    "TimeZone": "datetime.timezone",
    "Zstd": "compression.zstd",
    "defaultdict": "collections.defaultdict",
    "deque": "collections.deque",
}


@functools.cache
def _written(cls: type) -> ast.ClassDef | None:
    try:
        source = textwrap.dedent(inspect.getsource(cls))
    except OSError, TypeError:
        return None
    node = ast.parse(source).body[0]
    return node if isinstance(node, ast.ClassDef) else None


def _sent_to_itself(cls: type) -> set[str]:
    """The methods `cls`'s own source reads off `self`, in any other method."""
    found: set[str] = set()
    for klass in cls.__mro__:
        for method in ast.walk(_written(klass) or ast.Module([], [])):
            if (
                not isinstance(method, ast.FunctionDef | ast.AsyncFunctionDef)
                or not method.args.args
            ):
                continue
            receiver = method.args.args[0].arg
            found |= {
                node.attr
                for node in ast.walk(method)
                if isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.value.id == receiver
                and isinstance(node.ctx, ast.Load)
                and is_message(node.attr)
                and node.attr != method.name
                and callable(held := getattr(cls, node.attr, None))
                and not isinstance(held, type)
            }
    return found


def _mirrors() -> Iterator[tuple[str, type]]:
    """Every class a program can name, by the way it names it."""
    seen: set[int] = set()

    def walk(path: str, held: object) -> Iterator[tuple[str, type]]:
        if not isinstance(held, type) or id(held) in seen:
            return
        seen.add(id(held))
        yield path, held
        for name, value in list(vars(held).items()):
            if is_message(name):
                yield from walk(f"{path}.{name}", value)

    for name in DEFAULT_NAMESPACE:
        if is_message(name):
            yield from walk(name, getattr(_injected, name, None))


def _twin(path: str) -> object:
    """What Python calls what a program names `path`."""
    first, *rest = path.split(".")
    parts = [*_BEHIND.get(first, first.lower()).split("."), *rest]
    for cut in range(len(parts), 0, -1):
        try:
            found: Any = importlib.import_module(".".join(parts[:cut]))
        except ImportError:
            continue
        for name in parts[cut:]:
            found = getattr(found, name, None)
        return found
    return None


def _asked() -> dict[str, tuple[type, type, frozenset[str]]]:
    """Each mirror whose Python class sends itself messages, and which."""
    return {
        path: (mirror, twin, frozenset(names))
        for path, mirror in _mirrors()
        if isinstance(twin := _twin(path), type)
        and twin.__module__ != "builtins"
        and not issubclass(twin, BaseException)
        and (names := _sent_to_itself(twin))
    }


ASKED = _asked()

# How a program makes one: `C` is its class, a subclass of the mirror. A class
# that needs nothing is made as `C()`.
_SERVER = 'C(("127.0.0.1", 0), Socketserver.BaseRequestHandler)'
_UNIX = 'C("sock", Socketserver.BaseRequestHandler)'
_TRUSTING = f'Ssl.create_default_context(cafile="{TLS}/ca.pem")'
_MADE = {
    "Async.Barrier": "C(1)",
    "Csv.DictWriter": 'C(Io.StringIO(), ["a"])',
    "Filecmp.dircmp": 'C(".", ".")',
    "Gettext.GNUTranslations": 'C(Path("a.mo").open("rb"))',
    "Hmac.HMAC": 'C(b"key", digestmod="sha256")',
    "Http.client.HTTPConnection": 'C("localhost")',
    "Http.client.HTTPSConnection": 'C("localhost")',
    "Http.server.HTTPServer": _SERVER,
    "Http.server.HTTPSServer": f'{_SERVER[:-1]}, certfile="{TLS}/localhost.pem", '
    f'keyfile="{TLS}/localhost.key")',
    "Http.server.ThreadingHTTPSServer": f"{_SERVER[:-1]}, "
    f'certfile="{TLS}/localhost.pem", keyfile="{TLS}/localhost.key")',
    "Imaplib.IMAP4": 'C("127.0.0.1", {port})',
    "Imaplib.IMAP4_SSL": f'C("localhost", {{port}}, ssl_context={_TRUSTING})',
    "Imaplib.IMAP4_stream": 'C("sh imap.sh")',
    "Ipaddress.IPv4Network": 'C("192.0.2.0/24")',
    "Ipaddress.IPv6Network": 'C("2001:db8::/32")',
    "Logging.FileHandler": 'C("log")',
    "Logging.Logger": 'C("app")',
    "Logging.handlers.BaseRotatingHandler": 'C("log", "a")',
    "Logging.handlers.BufferingHandler": "C(2)",
    "Logging.handlers.DatagramHandler": 'C("localhost", 9)',
    "Logging.handlers.HTTPHandler": 'C("localhost", "/")',
    "Logging.handlers.MemoryHandler": "C(2)",
    "Logging.handlers.QueueHandler": "C(Queue.Queue())",
    "Logging.handlers.QueueListener": "C(Queue.Queue())",
    "Logging.handlers.RotatingFileHandler": 'C("log")',
    "Logging.handlers.SMTPHandler": 'C("localhost", "a@x.org", ["b@x.org"], "hi")',
    "Logging.handlers.SocketHandler": 'C("localhost", 9)',
    "Logging.handlers.TimedRotatingFileHandler": 'C("log")',
    "Logging.handlers.WatchedFileHandler": 'C("log")',
    "Mailbox.MH": 'C("mh")',
    "Mailbox.MMDF": 'C("mmdf")',
    "Mailbox.Maildir": 'C("maildir")',
    "Mailbox.mbox": 'C("mbox")',
    "Path": 'C("a")',
    "Poplib.POP3": 'C("127.0.0.1", {port})',
    "Poplib.POP3_SSL": f'C("localhost", {{port}}, context={_TRUSTING})',
    "Socketserver.ForkingUnixDatagramServer": _UNIX,
    "Socketserver.ForkingUnixStreamServer": _UNIX,
    "Socketserver.ThreadingUnixDatagramServer": _UNIX,
    "Socketserver.ThreadingUnixStreamServer": _UNIX,
    "Socketserver.UnixDatagramServer": _UNIX,
    "Socketserver.UnixStreamServer": _UNIX,
    "Socketserver.TCPServer": _SERVER,
    "Socketserver.UDPServer": _SERVER,
    "Socketserver.ForkingTCPServer": _SERVER,
    "Socketserver.ForkingUDPServer": _SERVER,
    "Socketserver.ThreadingTCPServer": _SERVER,
    "Socketserver.ThreadingUDPServer": _SERVER,
    "Http.server.ThreadingHTTPServer": _SERVER,
    "Subprocess.Popen": 'C(["true"])',
    "Tarfile.TarFile": 'C("a.tar", "w")',
    "Urllib.request.Request": 'C("http://localhost/")',
    "Wave.Wave_read": 'C("a.wav")',
    "Wave.Wave_write": 'C("b.wav")',
    "Xmlrpc.server.DocXMLRPCServer": 'C(("127.0.0.1", 0))',
    "Xmlrpc.server.SimpleXMLRPCServer": 'C(("127.0.0.1", 0))',
    "Zipfile.Path": 'C(Zipfile.ZipFile("a.zip", "w"))',
    "Zipfile.ZipFile": 'C("a.zip", "w")',
}

# The library makes these, so no program has one of a class of its own.
_NEVER_MADE = {
    "Argparse.ArgumentDefaultsHelpFormatter",
    "Argparse.HelpFormatter",
    "Argparse.MetavarTypeHelpFormatter",
    "Argparse.RawDescriptionHelpFormatter",
    "Argparse.RawTextHelpFormatter",
    "Async.Server",
    "Async.StreamReader",
    "Async.StreamWriter",
    "Async.subprocess.Process",
    "Concurrent.futures.Executor",
    "Configparser.SectionProxy",
    "Email.policy.Policy",
    "Http.HTTPMethod",
    "Http.client.HTTPMessage",
    "Mailbox.Mailbox",
    "Selectors.BaseSelector",
    "Shelve.Shelf",
    "Socketserver.BaseServer",
    "Socketserver.ForkingMixIn",
}

# These send themselves the messages in POOP's own code: what they hold is a
# Python value, or nothing. `test_python_parity.py` runs a program of each.
_ITS_OWN = {
    "ChainMap",
    "Counter",
    "Fraction",
    "Json.JSONDecoder",
    "Json.JSONEncoder",
    "Logging.LoggerAdapter",
    "Multiprocessing.Process",
    "String.Formatter",
    "Threading.Thread",
    "Threading.Timer",
    "Unittest.IsolatedAsyncioTestCase",
    "Unittest.TestCase",
    "Weakref.WeakKeyDictionary",
    "Weakref.WeakSet",
    "Weakref.WeakValueDictionary",
}


# These the mirror sends itself, before the native object is asked: the message
# that holds them is written in POOP.
_SENT_BY_THE_MIRROR = {
    "Concurrent.futures.ThreadPoolExecutor": {"shutdown", "submit"},
    "Difflib.SequenceMatcher": {"set_seq1", "set_seq2", "set_seqs"},
    "Logging.Logger": {"critical", "error", "warning"},
    "Selectors.DefaultSelector": {"close", "get_map"},
    "Selectors.PollSelector": {"close", "get_map"},
    "Selectors.SelectSelector": {"close", "get_map"},
}


def _capable(line: str, _session: object) -> bytes:
    """An IMAP server's answer to any command: `CAPABILITY`, which opening asks."""
    return f"* CAPABILITY IMAP4rev1\r\n{line.split(maxsplit=1)[0]} OK done\r\n".encode()


def _listening(path: str) -> LineServer | None:
    """The server a session opens a connection to as it is made."""
    script = {"Imaplib": _capable, "Poplib": lambda _line, _session: b"+OK\r\n"}
    module, _, name = path.partition(".")
    if module not in script or name == "IMAP4_stream":
        return None
    greeting = b"* OK ready\r\n" if module == "Imaplib" else b"+OK ready\r\n"
    context = server_context() if name.endswith("SSL") else None
    return LineServer(greeting, script[module], context)


def _made(path: str, names: frozenset[str] = frozenset(), port: int = 0) -> Any:
    overrides = "".join(
        f"    def {name}(self, *args, **kwargs):\n"
        f"        return super().{name}(*args, **kwargs)\n\n"
        for name in sorted(names)
    )
    making = _MADE.get(path, "C()").replace("{port}", str(port))
    if path.endswith("RequestHandler"):
        making = "C"
    source = f"class C({path}):\n{overrides or '    pass'}\n\nmade = {making}"
    poop = Interpreter()
    namespace = poop.new_namespace()
    poop.run_source_repl(source, namespace)
    return namespace["made"]


def _kind(made: Any) -> type:
    """The class of the native object that works for `made`."""
    if isinstance(made, type):
        return made._native_handler()
    held = made._native
    # What `ipaddress` answers stands under another name.
    return type(made._value if isinstance(held, type) else held)


@pytest.fixture
def _files(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The files `_MADE` opens, in the working directory."""
    monkeypatch.chdir(tmp_path)
    pathlib.Path("a.mo").write_bytes(
        struct.pack("<7I", 0x950412DE, 0, 0, 28, 28, 0, 28)
    )
    pathlib.Path("imap.sh").write_text(
        r"printf '* OK ready\r\n'; while read tag rest; do "
        r"printf '* CAPABILITY IMAP4rev1\r\n%s OK done\r\n' $tag; done",
        encoding="utf-8",
    )
    with wave.open("a.wav", "wb") as made:
        made.setnchannels(1)
        made.setsampwidth(2)
        made.setframerate(8000)


def _missed(path: str, *, in_the_class: bool) -> set[str]:
    """What the native object behind `path` still sends to Python's own method."""
    mirror, twin, asked = ASKED[path]
    answered = {n for n in asked if any(n in vars(k) for k in mirror.__mro__)}
    written = frozenset(answered if in_the_class else ())
    if (server := _listening(path)) is None:
        kind = _kind(_made(path, written))
    else:
        with server:
            kind = _kind(_made(path, written, server.port))
    return {n for n in answered if getattr(kind, n) is getattr(twin, n)}


_REACHED = pytest.mark.parametrize(
    "path", sorted(ASKED.keys() - _NEVER_MADE - _ITS_OWN)
)


@pytest.mark.usefixtures("_files")
@_REACHED
def test_what_a_python_class_sends_itself_reaches_the_override(path: str) -> None:
    missed = _missed(path, in_the_class=True)
    assert missed == _SENT_BY_THE_MIRROR.get(path, set())


@pytest.mark.usefixtures("_files")
@_REACHED
def test_it_reaches_an_override_set_on_the_object(path: str) -> None:
    # The class writes nothing, and the native object asks all the same: what
    # a program sets once it is made stands in front of its class (ADR 336).
    missed = _missed(path, in_the_class=False)
    # A policy refuses to be written to, in Python too: `clone` makes another.
    # A mock sends `configure_mock` as it is made, before an object can hold one.
    never = {"header_factory"} if path == "Email.policy.EmailPolicy" else set()
    if path.startswith("Unittest.mock."):
        never = {"configure_mock"}
    assert missed == _SENT_BY_THE_MIRROR.get(path, set()) | never


# A class, what is set on its object or on the class afterwards, and a message
# that makes Python's own code send it.
_SET_LATER = [
    ("Argparse.ArgumentParser", "error", 'o.parse_args(["--zz"])'),
    ("Cmd.Cmd", "default", 'o.onecmd("foo bar")'),
    ("Cmd.Cmd", "do_foo", 'o.onecmd("foo bar")'),
    ("Random.Random", "random", "o.uniform(0, 10)"),
    ("Textwrap.TextWrapper", "wrap", 'o.fill("a b")'),
    ("Logging.Handler", "emit", "o.handle(Logging.makeLogRecord({}))"),
    (
        "Logging.Formatter",
        "formatTime",
        'o.format(Logging.makeLogRecord({"msg": "m"}))',
    ),
    ("Reprlib.Repr", "repr_list", "o.repr([1])"),
    ("Reprlib.Repr", "repr_K", "o.repr(K())"),
    ("Configparser.ConfigParser", "optionxform", 'o.read_string("[a]\\nb=1")'),
    ("Json.JSONEncoder", "default", "o.encode(K())"),
    ("Csv.DictWriter", "writerow", "o.writeheader()"),
    ("Threading.Thread", "run", "(o.start(), o.join())"),
    ("Unittest.TestCase", "fail", "o.assertIsNone(1)"),
    ("Calendar.TextCalendar", "formatweekday", "o.formatmonth(2026, 1)"),
]


@pytest.mark.parametrize(("path", "name", "sends"), _SET_LATER)
@pytest.mark.parametrize("holder", ["o", "C"])
def test_an_override_set_later_is_sent(
    path: str, name: str, sends: str, holder: str
) -> None:
    making = _MADE.get(path, "C('%(asctime)s')" if "Formatter" in path else "C()")
    poop = Interpreter()
    namespace: dict[str, Any] = poop.new_namespace()
    poop.run_source_repl(
        "class K:\n    pass\n\n"
        f"class C({path}):\n    pass\n\n"
        f"o = {making}\nseen = []\n"
        f"{holder}.{name} = lambda *sent: seen.append(1)\n"
        f"Try(lambda: {sends}).except_(BaseException, lambda e: None).run()",
        namespace,
    )
    assert list(namespace["seen"])


def test_what_is_set_on_one_object_is_not_sent_to_another() -> None:
    poop = Interpreter()
    namespace: dict[str, Any] = poop.new_namespace()
    poop.run_source_repl(
        """
class C(Textwrap.TextWrapper):
    pass

one = C()
two = C()
one.wrap = lambda text: ["mine"]
filled = [one.fill("a b"), two.fill("a b")]
""",
        namespace,
    )
    assert [str(text) for text in namespace["filled"]] == ["mine", "a b"]


@pytest.mark.usefixtures("_files")
@_REACHED
def test_a_plain_value_of_a_native_class_stays_one(path: str) -> None:
    # `Maildir.colon` is a `str` that `mailbox` reads, and no message.
    twin = ASKED[path][1]
    if (server := _listening(path)) is None:
        kind = _kind(_made(path))
    else:
        with server:
            kind = _kind(_made(path, port=server.port))
    plain = {
        name
        for name in dir(twin)
        if is_message(name) and isinstance(getattr(twin, name), str | int | None)
    }
    # A `Cmd`'s are read off the program's object, by a property.
    held = {n: getattr(kind, n) for n in plain}
    assert not [n for n, value in held.items() if callable(value)]


def test_a_setting_assigned_to_the_class_reaches_an_open_session() -> None:
    poop = Interpreter()
    namespace: dict[str, Any] = poop.new_namespace()
    poop.run_source_repl(
        """
class F(Ftplib.FTP):
    pass

f = F()
read = [f.passiveserver]
F.passiveserver = False
read.append(f.passiveserver)
f.passiveserver = True
read.append(f.passiveserver)
read.append(F().passiveserver)
""",
        namespace,
    )
    assert [bool(value) for value in namespace["read"]] == [True, False, True, False]
    assert namespace["f"]._native.passiveserver
    assert not namespace["F"]()._native.passiveserver


def test_the_tables_name_classes_python_has() -> None:
    named = _MADE.keys() | _NEVER_MADE | _ITS_OWN | _SENT_BY_THE_MIRROR.keys()
    assert named <= ASKED.keys()
