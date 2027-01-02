"""What a program does in Python, its POOP translation does too.

`MIGRATION.md` writes some hundred and thirty idioms both ways, a Python snippet
and the POOP that replaces it. Here both run and must show the same values, end
with the same status and leave the same files, so a difference from Python fails
even where no one thought to write a test about it. `_PROGRAMS` adds whole
programs of the same shape: a bug found by comparing the two languages belongs
there. How the two sides run is `tests/_parity.py`'s.

A recipe that runs as written needs nothing here, so a new one is compared from
the day it is documented. One that leans on names, files or servers it does not
show gets them in `_RECIPES`, and one that cannot run is in `_NOT_COMPARED`,
with the reason.

A difference is one of two things:

- decided, and then `Differs` states it, the ADR that decided it and what each
  side shows, so the test fails if either side changes;
- a bug, and then `bug` names it, and the test is an expected failure until the
  fix lands, when it fails for having passed.
"""

import bz2
import http.client
import io
import json
import lzma
import plistlib
import re
import socket
import time
import wave
from compression import zstd
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

import pytest

from tests._parity import (
    Outcome,
    PoopRunner,
    Program,
    as_text,
    echoed,
    run_python,
)
from tests._servers import TLS, LineServer, Session, free_port, server_context
from tests._support import REPO_ROOT

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

    from _pytest.mark.structures import ParameterSet


@dataclass(frozen=True)
class Differs:
    """A value the two languages show differently, by a decision."""

    adr: int
    python: str
    poop: str


@dataclass(frozen=True)
class Recipe:
    """What a pair needs to run, and what it is held to.

    `{port}` in a source or in `swap` is the port of `server`, or of the server
    the program itself is.
    """

    # Lines before the snippet: both sides', then each side's own.
    setup: str = ""
    python_setup: str = ""
    poop_setup: str = ""
    # Print what each statement answered, for a fragment that prints nothing.
    echo: bool = False
    # Expressions printed at the end, spelled alike in both languages.
    show: tuple[str, ...] = ()
    # Lines after the snippet, Python's and POOP's.
    then: tuple[str, str] = ("", "")
    # Text replaced in whichever side has it.
    swap: tuple[tuple[str, str], ...] = ()
    argv: tuple[str, ...] = ()
    stdin: str = ""
    files: tuple[tuple[str, str | bytes], ...] = ()
    # A server the program is a client of, or a client of the program's.
    server: Callable[[], LineServer] | None = None
    client: Callable[[int], bytes] | None = None
    # The status it ends with. A failure no `Try` catches is 1 in Python and 4
    # in POOP (ADR 72), so `fails` stands for the pair.
    status: int = 0
    fails: bool = False
    # Which lines of standard error to compare: none, unless it says.
    errors: slice = slice(0)
    # What a run draws, times or numbers, never the same twice.
    mask: tuple[str, ...] = ()
    differs: tuple[Differs, ...] = ()
    bug: str = ""


@dataclass(frozen=True)
class Pair:
    """The two sides of one comparison."""

    python: str
    poop: str
    recipe: Recipe = Recipe()


# --- The servers a mail or web recipe talks to ------------------------------


def _pop3(line: str, _session: Session) -> bytes:
    return b"+OK 2 320\r\n" if line == "STAT" else b"+OK\r\n"


def _smtp(line: str, session: Session) -> bytes:
    match line.split(maxsplit=1)[0].upper():
        case "EHLO":
            return b"250-here\r\n250 AUTH PLAIN\r\n"
        case "AUTH":
            return b"235 ok\r\n"
        case "DATA":
            session.handler.wfile.write(b"354 go on\r\n")
            session.read_until(".")
        case "QUIT":
            return b"221 bye\r\n"
    return b"250 ok\r\n"


def _imap(line: str, _session: Session) -> bytes:
    tag, command = line.split()[:2]
    untagged = {
        "CAPABILITY": b"* CAPABILITY IMAP4rev1\r\n",
        "SELECT": b"* 3 EXISTS\r\n",
        "SEARCH": b"* SEARCH 1 2 3\r\n",
    }
    return untagged.get(command, b"") + f"{tag} OK done\r\n".encode()


def _http(line: str, _session: Session) -> bytes:
    # A request ends at its first blank line, and only then is it answered.
    return b"" if line else b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nhi"


def _connected(port: int) -> socket.socket:
    """A connection to the program's server, once it listens."""
    for _ in range(500):
        try:
            return socket.create_connection(("127.0.0.1", port), timeout=10)
        except ConnectionRefusedError:
            time.sleep(0.02)
    pytest.fail(f"the program never listened on port {port}")


def _asks_for_a_page(port: int) -> bytes:
    connection = http.client.HTTPConnection("127.0.0.1", port)
    connection.sock = _connected(port)
    connection.request("GET", "/page")
    response = connection.getresponse()
    return f"{response.status} {response.getheader('Server')} ".encode() + (
        response.read()
    )


def _says_hello(port: int) -> bytes:
    with _connected(port) as connection:
        connection.sendall(b"hello\n")
        return connection.recv(100)


def _tone() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as tone:
        tone.setnchannels(1)
        tone.setsampwidth(2)
        tone.setframerate(8000)
        tone.writeframes(b"\1\2" * 50)
    return buffer.getvalue()


# --- MIGRATION.md's recipes, by heading -------------------------------------

_MESSAGE = "handle = lambda e: {}"

_RECIPES: dict[str, Recipe] = {
    "`if` / `else`": Recipe(
        setup=(
            "class User:\n    def is_admin(self):\n        return False\n"
            'user = User()\nhandle_admin = lambda: "admin"\n'
            'handle_guest = lambda: "guest"'
        ),
        echo=True,
    ),
    "Single-branch `if`": Recipe(
        setup="balance = -1", fails=True, errors=slice(-1, None)
    ),
    "`and` / `or` / `not`": Recipe(
        setup="is_admin = True\nis_locked = True\nis_owner = False", echo=True
    ),
    "`for` loop": Recipe(
        setup='items = [1, "b", None]',
        python_setup="process = print",
        poop_setup="process = lambda item: item.print()",
    ),
    "List / set / dict comprehension": Recipe(setup="xs = [3, -1, 2]", echo=True),
    "`enumerate` / `zip`": Recipe(
        setup='names = ["ana", "bia"]\nxs = [1, 2]\nys = "ab"',
        swap=(
            (
                "in enumerate(names):\n    ...",
                "in enumerate(names):\n    print(i, name)",
            ),
            ("in zip(xs, ys):\n    ...", "in zip(xs, ys):\n    print(a, b)"),
            ("lambda i, name: ...", "lambda i, name: (i, name).print()"),
            ("lambda a, b: ...", "lambda a, b: (a, b).print()"),
        ),
    ),
    "Async generators (`async def` with `yield`, `async for`)": Recipe(
        python_setup="import asyncio",
        then=("asyncio.run(Ticker().main())", "Async.run(Ticker().main())"),
    ),
    "Free functions on objects": Recipe(
        setup="class MyClass:\n    pass\nxs = [3, 1, 2]\nx = -5", echo=True
    ),
    "First match, with a fallback": Recipe(
        setup="xs = [1, 5, 9]\np = lambda x: x > 3\nd = 0", echo=True
    ),
    "Operators that look procedural": Recipe(setup="x = 5\na, b = -17, 5", echo=True),
    "Subscripting and slicing": Recipe(setup="xs = [0, 1, 2, 3, 4, 5]", echo=True),
    "Membership": Recipe(setup='xs = [1, 2, 3]\ns = "food"\nd = {"key": 1}', echo=True),
    "Identity (`is`, `is None`)": Recipe(
        setup="x = 1\ny = x\nf = lambda n: n + 1\nd = 0", echo=True
    ),
    "Templates (f-strings, `%` and `str.format`)": Recipe(
        setup=(
            'class Client:\n    name = "ana"\n'
            'client = Client()\nname = "bo"\ntotal = 3.14159\nbill = {"due": 5}'
        ),
        echo=True,
    ),
    "`del`": Recipe(
        setup=(
            "class Box:\n    pass\n"
            'self = Box()\nself.cache = 1\ntotal = 2\nscores = {"ann": 1, "bo": 2}'
        ),
        show=("scores",),
        then=('print(hasattr(self, "cache"))', 'self.has_attr("cache").print()'),
    ),
    "Raise / try / except": Recipe(
        setup='risky = lambda: int("x")',
        python_setup=_MESSAGE.format("print(e)"),
        poop_setup=_MESSAGE.format("e.message().print()"),
        # A sentence that names a Python call is reworded.
        differs=(
            Differs(
                44,
                "invalid literal for int() with base 10: 'x'",
                "'x' is not a valid int",
            ),
            Differs(
                44,
                "\"invalid literal for int() with base 10: 'x'\"",
                "\"'x' is not a valid int\"",
            ),
        ),
    ),
    "Exception groups (`except*`)": Recipe(
        differs=(Differs(63, "(ValueError('a'),)", "(ValueError: a,)"),)
    ),
    "Context managers (`with`)": Recipe(
        python_setup=(
            "import threading\nlock = threading.Lock()\n"
            "critical_section = lambda: print(lock.locked())"
        ),
        poop_setup=(
            "lock = Threading.Lock()\ncritical_section = lambda: lock.locked().print()"
        ),
        then=("print(lock.locked())", "lock.locked().print()"),
    ),
    "Decorators": Recipe(
        python_setup="import functools",
        then=(
            "t = Thermometer()\nt.celsius = 3\nprint(t.celsius, t.slow(1))",
            "t = Thermometer()\nt.celsius = 3\n(t.celsius, t.slow(1)).print()",
        ),
    ),
    "The `enum` module": Recipe(
        differs=(
            Differs(103, "<Color.RED: 1>", "Color.RED"),
            Differs(103, "<Color.GREEN: 2>", "Color.GREEN"),
        )
    ),
    "The `datetime` module": Recipe(
        differs=(Differs(101, "datetime.date(2027, 1, 6)", "Date(2027, 1, 6)"),)
    ),
    "The `secrets` module": Recipe(
        mask=(r"[\w-]{43}", "rock|paper|scissors", r'(?<=")\d+(?=")')
    ),
    "Ending the program: `exit()` and `quit()`": Recipe(setup="balance = -1", status=2),
    "Ending the program: `exit()` and `quit()` (2)": Recipe(
        python_setup="def work():\n    raise KeyboardInterrupt",
        poop_setup="work = lambda: KeyboardInterrupt.raise_()",
    ),
    "The `argparse` module": Recipe(argv=("ana", "-n", "3")),
    "The `logging` module": Recipe(errors=slice(None)),
    "The `tomllib` module": Recipe(files=(("app.toml", "debug = true\n"),)),
    "The `http` module": Recipe(
        differs=(Differs(103, "<HTTPMethod.GET>", "HTTPMethod.GET"),)
    ),
    "The `http.client` and `http.cookies` modules": Recipe(
        server=lambda: LineServer(b"", _http),
        swap=(('"example.com"', '"127.0.0.1", {port}'),),
    ),
    "The `http.server` module": Recipe(
        client=_asks_for_a_page,
        swap=(("8000", "{port}"), ("serve_forever", "handle_request")),
    ),
    "The `copy` module": Recipe(
        setup=(
            "@dataclass\nclass Point:\n    x: int\n    y: int = 0\n"
            "point = Point(1)\nboard = [[1], [2]]"
        ),
        python_setup="from dataclasses import dataclass",
        echo=True,
    ),
    "The `bz2` module": Recipe(files=(("notes.txt.bz2", bz2.compress(b"hi\n")),)),
    "The `lzma` module": Recipe(files=(("notes.txt.xz", lzma.compress(b"hi\n")),)),
    "The `tempfile` module": Recipe(
        python_setup="from pathlib import Path",
        swap=(
            (
                '(Path(name) / "a.txt").write_text("hi")',
                'print((Path(name) / "a.txt").write_text("hi"))',
            ),
            (
                '.joinpath("a.txt").write_text("hi")',
                '.joinpath("a.txt").write_text("hi").print()',
            ),
            ('    f.write("draft")', '    print(f.write("draft"))'),
            ('lambda f: f.write("draft")', 'lambda f: f.write("draft").print()'),
        ),
    ),
    "The `shutil` module": Recipe(
        files=(("a.txt", "one\n"), ("site/x.js", "x"), ("site/x.map", "m")),
        swap=(('rmtree("backup")', 'move("backup", "kept")'),),
    ),
    "The `zipfile` module": Recipe(files=(("notes.txt", "one\n"),)),
    "The `tarfile` module": Recipe(files=(("site/a.txt", "one\n"),)),
    "The `configparser` module": Recipe(
        files=(("app.ini", "[db]\nport = 5432\nurl = db://x\n"),), show=("port",)
    ),
    "The `contextlib` module": Recipe(
        setup='settings = {}\nnames = ["a.txt", "b.txt"]',
        files=(("a.txt", "one"), ("b.txt", "two")),
        show=("settings",),
    ),
    "The `filecmp` module": Recipe(
        files=(("a.txt", "1"), ("b.txt", "2"), ("old/x", ""), ("new/y", ""))
    ),
    "The `quopri` module": Recipe(setup='text = "café = 1"', show=("body",)),
    "The `reprlib` module": Recipe(
        setup="rows = [1, 2, 3, 4, 5, 6, 7, 8]",
        python_setup=(
            "import logging\nlogging.basicConfig(level=logging.INFO)\n"
            'log = logging.getLogger("app")'
        ),
        poop_setup=(
            'Logging.basicConfig(level=Logging.INFO)\nlog = Logging.getLogger("app")'
        ),
        errors=slice(None),
    ),
    "The `plistlib` module": Recipe(
        files=(("Info.plist", plistlib.dumps({"CFBundleName": "Poop"})),)
    ),
    "The `dbm` module": Recipe(setup='html = "<p>"'),
    "The `locale` module": Recipe(
        setup='names = ["b", "a"]',
        # `currency` needs a locale the machine may not have installed.
        swap=(
            (
                "locale.currency(1234.5, grouping=True)",
                'locale.format_string("%.1f", 1234.5)',
            ),
            (
                "Locale.currency(1234.5, grouping=True)",
                'Locale.format_string("%.1f", 1234.5)',
            ),
        ),
        show=("names",),
    ),
    "The `gettext` module": Recipe(setup="n = 2"),
    "The `codecs` module": Recipe(
        setup='chunks = [b"\\xc3", b"\\xa9"]\ndata = b"\\xef\\xbb\\xbfhi"',
        show=("data",),
    ),
    "The `pickle` module": Recipe(setup='scores = {"ana": [1, 2.5]}', show=("scores",)),
    "The `poplib` module": Recipe(
        server=lambda: LineServer(b"+OK ready\r\n", _pop3),
        swap=(('"mail.example.com"', '"127.0.0.1", {port}'),),
    ),
    "The `smtplib` module": Recipe(
        server=lambda: LineServer(b"220 ready\r\n", _smtp),
        swap=(('"mail.example.com"', '"127.0.0.1", {port}'),),
    ),
    "The `imaplib` module": Recipe(
        server=lambda: LineServer(b"* OK ready\r\n", _imap),
        swap=(('"mail.example.com"', '"127.0.0.1", {port}'),),
    ),
    "The `socketserver` module": Recipe(
        client=_says_hello,
        swap=(("9000", "{port}"), ("serve_forever", "handle_request")),
    ),
    "The `stat` module": Recipe(files=(("notes/a.txt", ""),)),
    "The `getpass` module": Recipe(stdin="hunter2\n", echo=True),
    "The `netrc` module": Recipe(
        files=((".netrc", "machine ftp.example.com login ana password secret\n"),),
        echo=True,
    ),
    "The `compression.zstd` module": Recipe(
        files=(("notes.txt.zst", zstd.compress(b"hi\n")),)
    ),
    "The `keyword` module": Recipe(setup='name = "class"', show=("name",)),
    "The `sched` module": Recipe(
        # The same turns, without the seconds between them.
        swap=(("enter(1, 1", "enter(0.01, 1"), ("enter(2, 1", "enter(0.02, 1"))
    ),
    "The `mailbox` module": Recipe(mask=("(?<=MAILER-DAEMON ).*",)),
    "The `wave` module": Recipe(files=(("tone.wav", _tone()),)),
    "The `traceback` module": Recipe(errors=slice(-1, None)),
    "The `ssl` module": Recipe(
        server=lambda: LineServer(b"", _http, server_context()),
        files=(("ca.pem", (TLS / "ca.pem").read_bytes()),),
        swap=(("intranet.example", "localhost:{port}"),),
    ),
    "The `timeit` module": Recipe(show=("cost > 0", "best > 0", "start > 0")),
    "The `os` module": Recipe(mask=(r"(?<=\()\d+(?=, 0\))",), show=("names",)),
    "The `unittest` module": Recipe(errors=slice(None), mask=(r"in \d\.\d+s",)),
    "The `cmd` module": Recipe(stdin="greet ana\nquit\n"),
    "The `stringprep` module": Recipe(setup='c = " "', show=("c",)),
    "The `pickletools` module": Recipe(
        setup='data = b"\\x80\\x04K\\x01."',
        swap=(("print(opcode.name, arg)", 'print(f"{opcode.name} {arg}")'),),
    ),
    "The `linecache` module": Recipe(
        files=(("notes.txt", "one\ntwo\n"),), show=("line",)
    ),
    "The `fileinput` module": Recipe(files=(("notes.txt", "one\ntwo\n"),)),
    "The `pwd` module": Recipe(show=("home",)),
    "The `grp` module": Recipe(show=("name",)),
    "The `termios` module": Recipe(show=("mode", "echo")),
    "The `tty` module": Recipe(show=("before", "key")),
    "The `queue` module": Recipe(setup='job = "x"', show=("job",)),
    "The `mmap` module": Recipe(files=(("data.bin", "jello"),)),
    "The `threading` module": Recipe(
        then=("print(sorted(done))", "done.sorted().print()")
    ),
    "The `sys` module": Recipe(
        argv=("a",), stdin="x\ny\n", status=1, errors=slice(None)
    ),
}

_NOT_COMPARED: dict[str, str] = {
    "The `ftplib` module": (
        "the recipe names no port, and only root may serve FTP's own, 21; "
        "test_ftplib.py runs it against a server"
    ),
    "The `xmlrpc` package": (
        "the snippet is a client and its server, one after the other, and not one "
        "program; test_xmlrpc.py runs both"
    ),
    "The `webbrowser` module": "it opens a browser",
}


def _recipes() -> dict[str, Pair]:
    """`MIGRATION.md`'s pairs, by heading; a heading's second pair is `… (2)`."""
    text = (REPO_ROOT / "MIGRATION.md").read_text(encoding="utf-8")
    pairs: dict[str, Pair] = {}
    heading = python = ""
    for match in re.finditer(
        r"^#+ ([^\n]+)$|^```python\n(.*?)^```$", text, re.MULTILINE | re.DOTALL
    ):
        title, snippet = match.groups()
        if title and title not in {"Python", "POOP"}:
            heading = title
        elif snippet and snippet.startswith("# Python\n"):
            python = snippet
        elif snippet and snippet.startswith("# POOP\n") and python:
            name = heading
            count = 1
            while name in pairs:
                count += 1
                name = f"{heading} ({count})"
            pairs[name] = Pair(python, snippet, _RECIPES.get(name, Recipe()))
            python = ""
    return pairs


# --- Programs of this file's own --------------------------------------------


# The bugs of the review of 2026-12-17, each found by comparing the languages
# while the suite passed. Two were a refusal's sentence, which has no Python
# side: ADR 291's is here as the program its sentence suggests, and ADR 292's,
# about an import, is `test_no_import.py`'s.
def _seen_smtp(line: str, session: Session) -> bytes:
    """`_smtp`, refusing `nobody` and answering `VRFY` and `HELP` apart."""
    command = line.split(maxsplit=1)[0].upper()
    if command == "RCPT" and "nobody" in line:
        return b"550 no such user\r\n"
    return {"VRFY": b"252 maybe\r\n", "HELP": b"214 ask\r\n"}.get(
        command, b""
    ) or _smtp(line, session)


def _ftp(line: str, _session: Session) -> bytes:
    command, _, argument = line.partition(" ")
    if command == "CDUP" or argument == "missing":
        return b"500 no\r\n" if command == "CDUP" else b"550 no such place\r\n"
    return {"PASS": b"230 in\r\n", "USER": b"331 password\r\n"}.get(
        command, b"250 ok\r\n"
    )


_PROGRAMS: dict[str, Pair] = {
    "pages read by a parser and its overrides (ADR 361)": Pair(
        python="""
from html.parser import HTMLParser
from html import entities

class Outline(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
    def reset(self):
        super().reset()
        self.seen = []
    def handle_starttag(self, tag, attrs):
        print("start", tag, attrs, self.getpos(), self.get_starttag_text())
    def handle_endtag(self, tag):
        print("end", tag)
    def handle_data(self, data):
        self.seen.append(data)
        print("data", "[" + data + "]")
    def handle_entityref(self, name):
        print("named", name, chr(entities.name2codepoint[name]))
    def handle_charref(self, name):
        print("numbered", name)
    def handle_comment(self, data):
        print("comment", data)
    def handle_decl(self, decl):
        print("decl", decl)
    def handle_pi(self, data):
        print("pi", data)
    def unknown_decl(self, data):
        print("unknown", data)

p = Outline()
p.feed("<!DOCTYPE html><!-- hi --><?php x ?><![CDATA[raw]]>")
p.feed('<p class="a b" hidden>caf&eacute; &#233;\\n<br/><a hre')
print(p.rawdata, p.lasttag)
p.feed('f=/x>y</a><script>1 < 2 && "<b>"</script><title>a &lt; b</title></p>')
p.close()
print(p.seen, p.getpos(), p.cdata_elem)
p.reset()
print(p.seen, p.rawdata == "")

class Text(HTMLParser):
    CDATA_CONTENT_ELEMENTS = ("code",)
    def handle_startendtag(self, tag, attrs):
        print("empty", tag)
        super().handle_startendtag(tag, attrs)
    def handle_starttag(self, tag, attrs):
        print("start", tag, dict(attrs))
        if tag == "raw":
            self.set_cdata_mode(tag)
    def handle_data(self, data):
        print("data", "[" + data + "]")

t = Text(scripting=True)
print(t.convert_charrefs, t.scripting, Text.CDATA_CONTENT_ELEMENTS, HTMLParser.RCDATA_CONTENT_ELEMENTS)
t.feed('<hr a="&amp;"/><code><i></code><raw><i>&lt;</raw><noscript><i></noscript>a &amp; b')
t.close()
print(entities.html5["eacute;"], entities.codepoint2name[233], entities.entitydefs["lt"], len(entities.html5))
""",
        poop="""
class Outline(Html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
    def reset(self):
        super().reset()
        self.seen = []
    def handle_starttag(self, tag, attrs):
        ("start", tag, attrs, self.getpos(), self.get_starttag_text()).print()
    def handle_endtag(self, tag):
        ("end", tag).print()
    def handle_data(self, data):
        self.seen.append(data)
        ("data", "[" + data + "]").print()
    def handle_entityref(self, name):
        ("named", name, Html.entities.name2codepoint.at(name).chr()).print()
    def handle_charref(self, name):
        ("numbered", name).print()
    def handle_comment(self, data):
        ("comment", data).print()
    def handle_decl(self, decl):
        ("decl", decl).print()
    def handle_pi(self, data):
        ("pi", data).print()
    def unknown_decl(self, data):
        ("unknown", data).print()

p = Outline()
p.feed("<!DOCTYPE html><!-- hi --><?php x ?><![CDATA[raw]]>")
p.feed('<p class="a b" hidden>caf&eacute; &#233;\\n<br/><a hre')
(p.rawdata, p.lasttag).print()
p.feed('f=/x>y</a><script>1 < 2 && "<b>"</script><title>a &lt; b</title></p>')
p.close()
(p.seen, p.getpos(), p.cdata_elem).print()
p.reset()
(p.seen, p.rawdata == "").print()

class Text(Html.parser.HTMLParser):
    CDATA_CONTENT_ELEMENTS = ("code",)
    def handle_startendtag(self, tag, attrs):
        ("empty", tag).print()
        super().handle_startendtag(tag, attrs)
    def handle_starttag(self, tag, attrs):
        ("start", tag, dict(attrs)).print()
        (tag == "raw").if_true(lambda: self.set_cdata_mode(tag))
    def handle_data(self, data):
        ("data", "[" + data + "]").print()

t = Text(scripting=True)
(t.convert_charrefs, t.scripting, Text.CDATA_CONTENT_ELEMENTS, Html.parser.HTMLParser.RCDATA_CONTENT_ELEMENTS).print()
t.feed('<hr a="&amp;"/><code><i></code><raw><i>&lt;</raw><noscript><i></noscript>a &amp; b')
t.close()
(Html.entities.html5.at("eacute;"), Html.entities.codepoint2name.at(233), Html.entities.entitydefs.at("lt"), Html.entities.html5.len()).print()
""",
    ),
    "log files that rotate, and the overrides that move them (ADR 359)": Pair(
        python="""
import logging, logging.handlers, os, re, datetime

log = logging.getLogger("rot")
log.setLevel("INFO")
log.propagate = False
h = logging.handlers.RotatingFileHandler("app.log", maxBytes=20, backupCount=2)
h.namer = lambda name: name.replace(".log", ".txt")
log.addHandler(h)
for i in range(6):
    log.info("line %d", i)
print(h.maxBytes, h.backupCount, h.rotation_filename("a.log"), h.rotator)
h.doRollover()
h.close()

class Mine(logging.handlers.RotatingFileHandler):
    def rotator(self, source, dest):
        print("moving", os.path.basename(dest))
        os.replace(source, dest)
    def shouldRollover(self, record):
        return record.levelno > 20 and super().shouldRollover(record)

m = Mine("mine.log", maxBytes=1, backupCount=1)
log.handlers.clear()
log.addHandler(m)
log.info("one")
log.info("two")
log.warning("three")
m.close()

t = logging.handlers.TimedRotatingFileHandler("t.log", when="midnight", utc=True, backupCount=3, atTime=datetime.time(3, 0))
print(t.when, t.interval, t.suffix, t.utc, t.atTime.hour, t.computeRollover(0), t.computeRollover(20000))
print(t.extMatch.fullmatch("2026-01-31") is not None, t.getFilesToDelete())
w = logging.handlers.TimedRotatingFileHandler("w.log", when="w2", delay=True)
print(w.when, w.dayOfWeek, w.interval)
for bad in ("w9", "x"):
    try:
        logging.handlers.TimedRotatingFileHandler("t.log", when=bad, delay=True)
    except ValueError as e:
        print(e)
t.close()
log.handlers.clear()
f = logging.handlers.WatchedFileHandler("seen.log")
log.addHandler(f)
log.info("before")
os.replace("seen.log", "moved.log")
log.info("after")
f.close()
""",
        poop="""
log = Logging.getLogger("rot")
log.setLevel("INFO")
log.propagate = False
h = Logging.handlers.RotatingFileHandler("app.log", maxBytes=20, backupCount=2)
h.namer = lambda name: name.replace(".log", ".txt")
log.addHandler(h)
range(6).do(lambda i: log.info("line %d", i))
(h.maxBytes, h.backupCount, h.rotation_filename("a.log"), h.rotator).print()
h.doRollover()
h.close()

class Mine(Logging.handlers.RotatingFileHandler):
    def rotator(self, source, dest):
        ("moving", Os.path.basename(dest)).print()
        Os.replace(source, dest)
    def shouldRollover(self, record):
        should = super().shouldRollover(record)
        return (record.levelno > 20).and_(lambda: should)

m = Mine("mine.log", maxBytes=1, backupCount=1)
log.handlers.clear()
log.addHandler(m)
log.info("one")
log.info("two")
log.warning("three")
m.close()

t = Logging.handlers.TimedRotatingFileHandler("t.log", when="midnight", utc=True, backupCount=3, atTime=Time(3, 0))
(t.when, t.interval, t.suffix, t.utc, t.atTime.hour, t.computeRollover(0), t.computeRollover(20000)).print()
(t.extMatch.fullmatch("2026-01-31").not_none(), t.getFilesToDelete()).print()
w = Logging.handlers.TimedRotatingFileHandler("w.log", when="w2", delay=True)
(w.when, w.dayOfWeek, w.interval).print()
("w9", "x").do(lambda bad: Try(
    lambda: Logging.handlers.TimedRotatingFileHandler("t.log", when=bad, delay=True)
).except_(ValueError, lambda e: e.message().print()).run())
t.close()
log.handlers.clear()
f = Logging.handlers.WatchedFileHandler("seen.log")
log.addHandler(f)
log.info("before")
Os.replace("seen.log", "moved.log")
log.info("after")
f.close()
""",
    ),
    "records held in memory and on a queue (ADR 359)": Pair(
        python="""
import logging, logging.handlers, queue, sys

log = logging.getLogger("held")
log.setLevel("DEBUG")
log.propagate = False
out = logging.StreamHandler(sys.stdout)
out.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
memory = logging.handlers.MemoryHandler(3, target=out)
log.addHandler(memory)
log.info("one")
log.info("two")
print(len(memory.buffer), memory.buffer[0].getMessage(), memory.target is out)
log.error("three")
print(len(memory.buffer), memory.flushLevel, memory.flushOnClose)
memory.setTarget(None)
log.error("kept")
print(len(memory.buffer))
memory.close()

class Batch(logging.handlers.BufferingHandler):
    def flush(self):
        print([r.getMessage() for r in self.buffer])
        self.buffer = []

log.handlers.clear()
batch = Batch(2)
log.addHandler(batch)
log.info("a")
log.info("b")
log.info("c")
batch.close()

q = queue.Queue()
handler = logging.handlers.QueueHandler(q)
log.handlers.clear()
log.addHandler(handler)
log.info("to %s", "queue")
r = q.get()
print(r.msg, r.args, r.getMessage(), handler.queue is q, handler.listener)

class Tagged(logging.handlers.QueueListener):
    def prepare(self, record):
        record.msg = "tagged " + record.msg
        return record

out.setLevel("INFO")
listener = Tagged(q, out, respect_handler_level=True)
listener.start()
try:
    listener.start()
except RuntimeError as e:
    print(e)
log.debug("dropped")
log.info("said")
listener.stop()
with logging.handlers.QueueListener(q, out) as again:
    log.info("in a block")
print(q.empty(), len(again.handlers), again.respect_handler_level)
""",
        poop="""
log = Logging.getLogger("held")
log.setLevel("DEBUG")
log.propagate = False
out = Logging.StreamHandler(Sys.stdout)
out.setFormatter(Logging.Formatter("%(levelname)s %(message)s"))
memory = Logging.handlers.MemoryHandler(3, target=out)
log.addHandler(memory)
log.info("one")
log.info("two")
(memory.buffer.len(), memory.buffer.at(0).getMessage(), memory.target.is_identical(out)).print()
log.error("three")
(memory.buffer.len(), memory.flushLevel, memory.flushOnClose).print()
memory.setTarget(None)
log.error("kept")
memory.buffer.len().print()
memory.close()

class Batch(Logging.handlers.BufferingHandler):
    def flush(self):
        list(self.buffer.map(lambda r: r.getMessage())).repr().print()
        self.buffer = []

log.handlers.clear()
batch = Batch(2)
log.addHandler(batch)
log.info("a")
log.info("b")
log.info("c")
batch.close()

q = Queue.Queue()
handler = Logging.handlers.QueueHandler(q)
log.handlers.clear()
log.addHandler(handler)
log.info("to %s", "queue")
r = q.get()
(r.msg, r.args, r.getMessage(), handler.queue.is_identical(q), handler.listener).print()

class Tagged(Logging.handlers.QueueListener):
    def prepare(self, record):
        record.msg = "tagged " + record.msg
        return record

out.setLevel("INFO")
listener = Tagged(q, out, respect_handler_level=True)
listener.start()
Try(lambda: listener.start()).except_(RuntimeError, lambda e: e.message().print()).run()
log.debug("dropped")
log.info("said")
listener.stop()
again = Logging.handlers.QueueListener(q, out)
With(lambda: again).do(lambda listener: log.info("in a block"))
(q.empty(), again.handlers.len(), again.respect_handler_level).print()
""",
    ),
    "records sent over a socket (ADR 359)": Pair(
        python="""
import logging, logging.handlers, pickle, socket, struct

log = logging.getLogger("net")
log.setLevel("INFO")
log.propagate = False
server = socket.create_server(("127.0.0.1", 0))
h = logging.handlers.SocketHandler("127.0.0.1", server.getsockname()[1])
print(h.host, h.sock, h.closeOnError, h.retryStart, h.retryMax, h.retryFactor)
log.addHandler(h)
log.info("over %s", "tcp", extra={"who": "ana"})
conn, _ = server.accept()
size = struct.unpack(">L", conn.recv(4))[0]
got = logging.makeLogRecord(pickle.loads(conn.recv(size)))
print(got.getMessage(), got.levelname, got.who)
h.close()
conn.close()
print(h.sock)
server.close()

udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp.bind(("127.0.0.1", 0))
s = logging.handlers.SysLogHandler(udp.getsockname(), facility="local1")
s.ident = "app: "
log.handlers.clear()
log.addHandler(s)
log.warning("odd")
print(udp.recv(100))
print(s.encodePriority("user", "info"), s.encodePriority(s.LOG_MAIL, s.LOG_ERR), s.mapPriority("ERROR"), s.mapPriority("ODD"))
s.close()

class Plain(logging.handlers.DatagramHandler):
    def makePickle(self, record):
        return self.format(record).encode()

log.handlers.clear()
d = Plain(*udp.getsockname())
log.addHandler(d)
log.info("bare")
print(udp.recv(100))
d.close()
udp.close()
""",
        poop="""
log = Logging.getLogger("net")
log.setLevel("INFO")
log.propagate = False
server = Socket.create_server(("127.0.0.1", 0))
h = Logging.handlers.SocketHandler("127.0.0.1", server.getsockname().at(1))
(h.host, h.sock, h.closeOnError, h.retryStart, h.retryMax, h.retryFactor).print()
log.addHandler(h)
log.info("over %s", "tcp", extra={"who": "ana"})
conn = server.accept().at(0)
size = Struct.unpack(">L", conn.recv(4)).at(0)
got = Logging.makeLogRecord(Pickle.loads(conn.recv(size)))
(got.getMessage(), got.levelname, got.who).print()
h.close()
conn.close()
h.sock.print()
server.close()

udp = Socket.socket(Socket.AF_INET, Socket.SOCK_DGRAM)
udp.bind(("127.0.0.1", 0))
s = Logging.handlers.SysLogHandler(udp.getsockname(), facility="local1")
s.ident = "app: "
log.handlers.clear()
log.addHandler(s)
log.warning("odd")
udp.recv(100).print()
(s.encodePriority("user", "info"), s.encodePriority(s.LOG_MAIL, s.LOG_ERR), s.mapPriority("ERROR"), s.mapPriority("ODD")).print()
s.close()

class Plain(Logging.handlers.DatagramHandler):
    def makePickle(self, record):
        return self.format(record).encode()

log.handlers.clear()
d = Plain(*udp.getsockname())
log.addHandler(d)
log.info("bare")
udp.recv(100).print()
d.close()
udp.close()
""",
    ),
    "logging configured by a dict (ADR 360)": Pair(
        python="""
import logging, logging.config

class Tee(logging.Handler):
    def __init__(self, prefix, options=None):
        super().__init__()
        self.prefix = prefix
        self.options = options
    def emit(self, record):
        print(self.prefix + self.format(record))

class Quiet(logging.Filter):
    def filter(self, record):
        return "secret" not in record.getMessage()

def only(word):
    return lambda record: word in record.getMessage()

old = logging.getLogger("old")
logging.config.dictConfig({
    "version": 1,
    "formatters": {
        "short": {"format": "%(levelname)s:%(message)s"},
        "made": {"()": "logging.Formatter", "format": "made %(message)s"},
        "braces": {"format": "{app} {message}", "style": "{", "defaults": {"app": "web"}},
    },
    "filters": {"quiet": {"()": Quiet}, "web": {"name": "web"}, "only": {"()": only, "word": "o"}},
    "handlers": {
        "tee": {"class": "__main__.Tee", "prefix": "> ", "options": ["a", {"b": 1}], "formatter": "short", "filters": ["quiet"]},
        "out": {"class": "logging.StreamHandler", "stream": "ext://sys.stdout", "formatter": "made", "level": "ERROR", ".": {"terminator": "!\\n"}},
        "braces": {"()": Tee, "prefix": "cfg://names.brace", "formatter": "braces", "filters": ["web", "only"]},
        "all": {"class": "logging.handlers.MemoryHandler", "capacity": 1, "target": "out"},
        "queued": {"class": "logging.handlers.QueueHandler", "queue": {"()": "queue.Queue", "maxsize": 5}, "handlers": ["tee"]},
    },
    "names": {"brace": "~ "},
    "root": {"level": "INFO", "handlers": ["tee", "all"]},
    "loggers": {"web": {"handlers": ["braces"], "propagate": False}, "q": {"handlers": ["queued"], "propagate": False}},
})
log = logging.getLogger("app")
log.debug("no")
log.info("a secret")
log.info("yes")
log.error("bad")
logging.getLogger("web").info("ok")
logging.getLogger("web").info("nil")
print(old.disabled, logging.getHandlerByName("tee").options, logging.getHandlerByName("tee").name)
queued = logging.getHandlerByName("queued")
queued.listener.start()
logging.getLogger("q").info("through")
queued.listener.stop()
print(queued.queue.maxsize)
logging.config.dictConfig({"version": 1, "incremental": True, "handlers": {"tee": {"level": "ERROR"}}, "root": {"level": "DEBUG"}})
print(logging.getHandlerByName("tee").level, logging.root.level)
for bad in ({}, {"version": 2}, {"version": 1, "root": {"handlers": ["none"]}}, {"version": 1, "handlers": {"h": {"class": "logging.StreamHandler", "formatter": "f"}}}):
    try:
        logging.config.dictConfig(bad)
    except ValueError as e:
        print(e)
""",
        poop="""
class Tee(Logging.Handler):
    def __init__(self, prefix, options=None):
        super().__init__()
        self.prefix = prefix
        self.options = options
    def emit(self, record):
        (self.prefix + self.format(record)).print()

class Quiet(Logging.Filter):
    def filter(self, record):
        return record.getMessage().includes("secret").not_()

only = lambda word: lambda record: record.getMessage().includes(word)

old = Logging.getLogger("old")
Logging.config.dictConfig({
    "version": 1,
    "formatters": {
        "short": {"format": "%(levelname)s:%(message)s"},
        "made": {"()": "logging.Formatter", "format": "made %(message)s"},
        "braces": {"format": "{app} {message}", "style": "{", "defaults": {"app": "web"}},
    },
    "filters": {"quiet": {"()": Quiet}, "web": {"name": "web"}, "only": {"()": only, "word": "o"}},
    "handlers": {
        "tee": {"class": "__main__.Tee", "prefix": "> ", "options": ["a", {"b": 1}], "formatter": "short", "filters": ["quiet"]},
        "out": {"class": "logging.StreamHandler", "stream": "ext://sys.stdout", "formatter": "made", "level": "ERROR", ".": {"terminator": "!\\n"}},
        "braces": {"()": Tee, "prefix": "cfg://names.brace", "formatter": "braces", "filters": ["web", "only"]},
        "all": {"class": "logging.handlers.MemoryHandler", "capacity": 1, "target": "out"},
        "queued": {"class": "logging.handlers.QueueHandler", "queue": {"()": "queue.Queue", "maxsize": 5}, "handlers": ["tee"]},
    },
    "names": {"brace": "~ "},
    "root": {"level": "INFO", "handlers": ["tee", "all"]},
    "loggers": {"web": {"handlers": ["braces"], "propagate": False}, "q": {"handlers": ["queued"], "propagate": False}},
})
log = Logging.getLogger("app")
log.debug("no")
log.info("a secret")
log.info("yes")
log.error("bad")
Logging.getLogger("web").info("ok")
Logging.getLogger("web").info("nil")
(old.disabled, Logging.getHandlerByName("tee").options, Logging.getHandlerByName("tee").name).print()
queued = Logging.getHandlerByName("queued")
queued.listener.start()
Logging.getLogger("q").info("through")
queued.listener.stop()
queued.queue.maxsize.print()
Logging.config.dictConfig({"version": 1, "incremental": True, "handlers": {"tee": {"level": "ERROR"}}, "root": {"level": "DEBUG"}})
(Logging.getHandlerByName("tee").level, Logging.root.level).print()
({}, {"version": 2}, {"version": 1, "root": {"handlers": ["none"]}}, {"version": 1, "handlers": {"h": {"class": "logging.StreamHandler", "formatter": "f"}}}).do(
    lambda bad: Try(lambda: Logging.config.dictConfig(bad)).except_(ValueError, lambda e: e.message().print()).run()
)
""",
    ),
    "logging configured by a file (ADR 360)": Pair(
        python="""
import configparser, logging, logging.config

class Tee(logging.Handler):
    def __init__(self, prefix, times=1):
        super().__init__()
        self.prefix = prefix
        self.times = times
    def emit(self, record):
        print((self.prefix + self.format(record)) * self.times)

logging.config.fileConfig("log.ini", defaults={"greeting": "hello"})
logging.info("root")
logging.getLogger("a.b").warning("child")
print(not logging.getLogger("a.b").propagate)
parser = configparser.ConfigParser({"greeting": "again"})
parser.read("log.ini")
logging.config.fileConfig(parser, disable_existing_loggers=False)
logging.info("root")
for bad in ("none.ini", "empty.ini"):
    try:
        logging.config.fileConfig(bad)
    except (FileNotFoundError, RuntimeError) as e:
        print(e)
""",
        poop="""
class Tee(Logging.Handler):
    def __init__(self, prefix, times=1):
        super().__init__()
        self.prefix = prefix
        self.times = times
    def emit(self, record):
        ((self.prefix + self.format(record)) * self.times).print()

Logging.config.fileConfig("log.ini", defaults={"greeting": "hello"})
Logging.info("root")
Logging.getLogger("a.b").warning("child")
Logging.getLogger("a.b").propagate.not_().print()
parser = Configparser.ConfigParser({"greeting": "again"})
parser.read("log.ini")
Logging.config.fileConfig(parser, disable_existing_loggers=False)
Logging.info("root")
("none.ini", "empty.ini").do(lambda bad: Try(
    lambda: Logging.config.fileConfig(bad)
).except_((FileNotFoundError, RuntimeError), lambda e: e.message().print()).run())
""",
        recipe=Recipe(
            files=(
                ("empty.ini", ""),
                (
                    "log.ini",
                    """[loggers]
keys=root,ab

[handlers]
keys=out,tee,mem

[formatters]
keys=short

[logger_root]
level=INFO
handlers=out,mem

[logger_ab]
qualname=a.b
propagate=0
handlers=tee

[handler_out]
class=StreamHandler
formatter=short
args=(sys.stdout,)

[handler_tee]
class=__main__.Tee
level=WARNING
args=('%(greeting)s ',)
kwargs={'times': 2}

[handler_mem]
class=handlers.MemoryHandler
args=(1, ERROR)
target=out

[formatter_short]
format=%(levelname)s %(message)s
""",
                ),
            )
        ),
    ),
    "a mail session's overrides (ADR 332)": Pair(
        python="""
import smtplib
from email.message import EmailMessage

class Dry(smtplib.SMTP):
    default_port = {port}
    def connect(self, host="localhost", port=0, source_address=None):
        print("to", host)
        return super().connect(host, port)
    def sendmail(self, from_addr, to_addrs, msg, mail_options=(), rcpt_options=()):
        print("not sent", from_addr, to_addrs)
        return {}

class Fenced(smtplib.SMTP):
    def rcpt(self, recip, options=()):
        print("fenced", recip)
        return (550, b"fenced")
    def auth(self, mechanism, authobject, *, initial_response_ok=True):
        print(mechanism, authobject().split("\\0"))
        return super().auth(mechanism, authobject)

m = EmailMessage()
m["From"] = "me@x"
m["To"] = "you@x"
m.set_content("hi")
dry = Dry("127.0.0.1", local_hostname="me")
print(dry.send_message(m), dry.default_port == Dry.default_port)
fenced = Fenced("127.0.0.1", {port}, "me")
print(fenced.login("ana", "secret"))
try:
    fenced.sendmail("me@x", ["you@x"], "hi")
except smtplib.SMTPRecipientsRefused as e:
    print(e.recipients)
""",
        poop="""
class Dry(Smtplib.SMTP):
    default_port = {port}
    def connect(self, host="localhost", port=0, source_address=None):
        ("to", host).print()
        return super().connect(host, port)
    def sendmail(self, from_addr, to_addrs, msg, mail_options=(), rcpt_options=()):
        ("not sent", from_addr, to_addrs).print()
        return {}

class Fenced(Smtplib.SMTP):
    def rcpt(self, recip, options=()):
        ("fenced", recip).print()
        return (550, b"fenced")
    def auth(self, mechanism, authobject, *, initial_response_ok=True):
        (mechanism, authobject().split("\\0")).print()
        return super().auth(mechanism, authobject)

m = Email.message.EmailMessage()
m.at_put("From", "me@x")
m.at_put("To", "you@x")
m.set_content("hi")
dry = Dry("127.0.0.1", local_hostname="me")
(dry.send_message(m), dry.default_port == Dry.default_port).print()
fenced = Fenced("127.0.0.1", {port}, "me")
fenced.login("ana", "secret").print()
Try(lambda: fenced.sendmail("me@x", ["you@x"], "hi")).except_(
    Smtplib.SMTPRecipientsRefused, lambda e: e.recipients.print()
).run()
""",
        recipe=Recipe(server=lambda: LineServer(b"220 ready\r\n", _seen_smtp)),
    ),
    "a file session's overrides (ADR 332)": Pair(
        python="""
import ftplib

class Loud(ftplib.FTP):
    port = {port}
    def login(self, user="", passwd="", acct=""):
        print("login", user)
        return super().login(user, passwd, acct)
    def voidcmd(self, cmd):
        print("send", cmd)
        return super().voidcmd(cmd)
    def getline(self):
        line = super().getline()
        print("got", line)
        return line

f = Loud("127.0.0.1", "ana", "secret")
print(f.port == Loud.port)
print(f.cwd(".."))
try:
    f.cwd("missing")
except ftplib.error_perm as e:
    print(e)
""",
        poop="""
class Loud(Ftplib.FTP):
    port = {port}
    def login(self, user="", passwd="", acct=""):
        ("login", user).print()
        return super().login(user, passwd, acct)
    def voidcmd(self, cmd):
        ("send", cmd).print()
        return super().voidcmd(cmd)
    def getline(self):
        line = super().getline()
        ("got", line).print()
        return line

f = Loud("127.0.0.1", "ana", "secret")
(f.port == Loud.port).print()
f.cwd("..").print()
Try(lambda: f.cwd("missing")).except_(
    Ftplib.error_perm, lambda e: e.message().print()
).run()
""",
        recipe=Recipe(server=lambda: LineServer(b"220 ready\r\n", _ftp)),
    ),
    "a mailbox session's overrides (ADR 332)": Pair(
        python="""
import imaplib

class Loud(imaplib.IMAP4):
    def send(self, data):
        print(data.split(b" ", 1)[1])
        super().send(data)
    def logout(self):
        print("leaving")
        return super().logout()

with Loud("127.0.0.1", {port}) as imap:
    imap.login("ana", "secret")
""",
        poop="""
class Loud(Imaplib.IMAP4):
    def send(self, data):
        data.split(b" ", 1).at(1).print()
        super().send(data)
    def logout(self):
        "leaving".print()
        return super().logout()

With(lambda: Loud("127.0.0.1", {port})).do(
    lambda imap: imap.login("ana", "secret")
)
""",
        recipe=Recipe(server=lambda: LineServer(b"* OK ready\r\n", _imap)),
    ),
    "a pop session's overrides (ADR 332)": Pair(
        python="""
import poplib

class Loud(poplib.POP3):
    def close(self):
        print("closing")
        super().close()

print(Loud("127.0.0.1", {port}).quit())
""",
        poop="""
class Loud(Poplib.POP3):
    def close(self):
        "closing".print()
        super().close()

Loud("127.0.0.1", {port}).quit().print()
""",
        recipe=Recipe(server=lambda: LineServer(b"+OK ready\r\n", _pop3)),
    ),
    "a connection's overrides (ADR 332)": Pair(
        python="""
from http.client import HTTPConnection

class Loud(HTTPConnection):
    default_port = {port}
    def putheader(self, header, *values):
        print("header", header)
        super().putheader(header, *values)

h = Loud("127.0.0.1")
h.request("GET", "/", headers={"X": "y"})
print(h.getresponse().read())
""",
        poop="""
class Loud(Http.client.HTTPConnection):
    default_port = {port}
    def putheader(self, header, *values):
        ("header", header).print()
        super().putheader(header, *values)

h = Loud("127.0.0.1")
h.request("GET", "/", headers={"X": "y"})
h.getresponse().read().print()
""",
        recipe=Recipe(server=lambda: LineServer(b"", _http)),
    ),
    "a session's attributes assigned (ADR 332)": Pair(
        python="""
import ftplib
import smtplib

f = ftplib.FTP()
f.encoding = "latin-1"
f.passiveserver = False
f.timeout = 3
print(f.encoding, f.passiveserver, f.timeout, ftplib.FTP.passiveserver)
s = smtplib.SMTP()
s.timeout = None
s.local_hostname = "me"
s.debuglevel = 0
print(s.timeout, s.local_hostname, s.debuglevel, smtplib.SMTP.default_port)
""",
        poop="""
f = Ftplib.FTP()
f.encoding = "latin-1"
f.passiveserver = False
f.timeout = 3
(f.encoding, f.passiveserver, f.timeout, Ftplib.FTP.passiveserver).print()
s = Smtplib.SMTP()
s.timeout = None
s.local_hostname = "me"
s.debuglevel = 0
(s.timeout, s.local_hostname, s.debuglevel, Smtplib.SMTP.default_port).print()
""",
    ),
    "an imap command's named arguments": Pair(
        python="""
import imaplib

imap = imaplib.IMAP4("127.0.0.1", {port})
imap.login(user="ana", password="secret")
print(imap.select("INBOX", readonly=True))
print(imap.search(None, "ALL"))
""",
        poop="""
imap = Imaplib.IMAP4("127.0.0.1", {port})
imap.login(user="ana", password="secret")
imap.select("INBOX", readonly=True).print()
imap.search(None, "ALL").print()
""",
        recipe=Recipe(server=lambda: LineServer(b"* OK ready\r\n", _imap)),
    ),
    "a secure file session's plain login": Pair(
        python="""
import ftplib

f = ftplib.FTP_TLS()
f.connect("127.0.0.1", {port})
print(f.login("ana", "secret", secure=False))
""",
        poop="""
f = Ftplib.FTP_TLS()
f.connect("127.0.0.1", {port})
f.login("ana", "secret", secure=False).print()
""",
        recipe=Recipe(server=lambda: LineServer(b"220 ready\r\n", _ftp)),
    ),
    "what a failure of ssl says": Pair(
        python="""
import ssl

print(str(ssl.SSLError(1, "wrong")))
print(str(ssl.SSLCertVerificationError(1, "not trusted")))
print(str(ssl.SSLEOFError(8, "ended")))
print(str(ssl.SSLZeroReturnError(6, "closed")))
""",
        poop="""
Ssl.SSLError(1, "wrong").message().print()
Ssl.SSLCertVerificationError(1, "not trusted").message().print()
Ssl.SSLEOFError(8, "ended").message().print()
Ssl.SSLZeroReturnError(6, "closed").message().print()
""",
    ),
    "the recipients a mail goes to": Pair(
        python="""
import smtplib

s = smtplib.SMTP("127.0.0.1", {port}, "me")
print(s.sendmail("me@x", {"you@x"}, "hi"))
print(s.sendmail("me@x", {"you@x": 1, "nobody@x": 2}.keys(), "hi"))
print(s.sendmail("me@x", ["you@x"], bytearray(b"hi")))
""",
        poop="""
s = Smtplib.SMTP("127.0.0.1", {port}, "me")
s.sendmail("me@x", {"you@x"}, "hi").print()
s.sendmail("me@x", {"you@x": 1, "nobody@x": 2}.keys(), "hi").print()
s.sendmail("me@x", ["you@x"], bytearray(b"hi")).print()
""",
        recipe=Recipe(server=lambda: LineServer(b"220 ready\r\n", _seen_smtp)),
    ),
    "a session's other messages": Pair(
        python="""
import imaplib
import smtplib

s = smtplib.SMTP("127.0.0.1", {port}, "me")
print(s.vrfy("ana"), s.help(), s.help("NOOP"))
s.ehlo()
s.user = "ana"
s.password = "secret"
print(s.auth_plain().split("\\0"), s.auth("PLAIN", s.auth_plain))
print(s.auth_login(), s.auth_cram_md5(b"<1@x>"))
""",
        poop="""
s = Smtplib.SMTP("127.0.0.1", {port}, "me")
(s.vrfy("ana"), s.help(), s.help("NOOP")).print()
s.ehlo()
s.user = "ana"
s.password = "secret"
(s.auth_plain().split("\\0"), s.auth("PLAIN", s.auth_plain)).print()
(s.auth_login(), s.auth_cram_md5(b"<1@x>")).print()
""",
        recipe=Recipe(server=lambda: LineServer(b"220 ready\r\n", _seen_smtp)),
    ),
    "an ftp session's control line": Pair(
        python="""
import ftplib

f = ftplib.FTP()
f.connect("127.0.0.1", {port})
f.putcmd("NOOP")
print(f.getresp())
f.putline("NOOP")
print(f.voidresp())
f.putcmd("NOOP")
print(f.getmultiline(), f.sanitize("PASS abc"))
""",
        poop="""
f = Ftplib.FTP()
f.connect("127.0.0.1", {port})
f.putcmd("NOOP")
f.getresp().print()
f.putline("NOOP")
f.voidresp().print()
f.putcmd("NOOP")
(f.getmultiline(), f.sanitize("PASS abc")).print()
""",
        recipe=Recipe(server=lambda: LineServer(b"220 ready\r\n", _ftp)),
    ),
    "an imap command in capitals": Pair(
        python="""
import imaplib

imap = imaplib.IMAP4("127.0.0.1", {port})
print(imap.LOGIN("ana", "secret"))
print(imap.SELECT("INBOX", readonly=True))
imap.debug = 0
print(imap.debug)
""",
        poop="""
imap = Imaplib.IMAP4("127.0.0.1", {port})
imap.LOGIN("ana", "secret").print()
imap.SELECT("INBOX", readonly=True).print()
imap.debug = 0
imap.debug.print()
""",
        recipe=Recipe(server=lambda: LineServer(b"* OK ready\r\n", _imap)),
    ),
    "a class's conversions (ADR 331)": Pair(
        python="""
import cmath
import math

class A:
    def __int__(self):
        return 3
    def __float__(self):
        return 1.5
    def __complex__(self):
        return 1j
    def __bytes__(self):
        return b"q"

class I:
    def __index__(self):
        return 4

class N(int):
    def __int__(self):
        return 9
    def __float__(self):
        return 9.5

class G(float):
    def __float__(self):
        return 9.5

print(int(A()))
print(int(I()))
print(int(N(1)))
print(float(A()))
print(float(I()))
print(float(N(1)))
print(float(G(1)))
print(complex(A()))
print(complex(N(1)))
print(complex(G(1)))
print(complex(A(), 1))
print(bytes(A()))
print("%d %f" % (A(), A()))
print("%d %f" % (N(1), G(1)))
print(b"%b" % A())
print(math.sqrt(A()))
print(math.sqrt(N(4)))
print(math.sqrt(G(4)))
print(math.floor(N(4)))
print(math.log2(N(4)))
print(cmath.sqrt(A()))
""",
        poop="""

class A:
    def __int__(self):
        return 3
    def __float__(self):
        return 1.5
    def __complex__(self):
        return 1j
    def __bytes__(self):
        return b"q"

class I:
    def __index__(self):
        return 4

class N(int):
    def __int__(self):
        return 9
    def __float__(self):
        return 9.5

class G(float):
    def __float__(self):
        return 9.5

(int(A())).print()
(int(I())).print()
(int(N(1))).print()
(float(A())).print()
(float(I())).print()
(float(N(1))).print()
(float(G(1))).print()
(complex(A())).print()
(complex(N(1))).print()
(complex(G(1))).print()
(complex(A(), 1)).print()
(bytes(A())).print()
("%d %f" % (A(), A())).print()
("%d %f" % (N(1), G(1))).print()
(b"%b" % A()).print()
(Math.sqrt(A())).print()
(Math.sqrt(N(4))).print()
(Math.sqrt(G(4))).print()
(Math.floor(N(4))).print()
(Math.log2(N(4))).print()
(Cmath.sqrt(A())).print()
""",
    ),
    "a class's protocol methods (ADR 287)": Pair(
        python="""
class Countdown:
    def __init__(self, n):
        self.n = n
    def __iter__(self):
        return self
    def __next__(self):
        if self.n == 0:
            raise StopIteration
        self.n = self.n - 1
        return self.n + 1

class Grid:
    def __init__(self):
        self.cells = {}
    def __contains__(self, k):
        return k in self.cells
    def __getitem__(self, k):
        return self.cells[k]
    def __setitem__(self, k, v):
        self.cells[k] = v
    def __reversed__(self):
        return iter([2, 1])

class Money:
    def __init__(self, n):
        self.n = n
    def __abs__(self):
        return "abs"
    def __round__(self, n=None):
        return ("round", n)
    def __divmod__(self, other):
        return (self.n, other)
    def __pow__(self, e, m=None):
        return (e, m)
    def __invert__(self):
        return "invert"

c = Countdown(2)
print(next(c), next(c), next(c, "spent"))
try:
    next(c)
except StopIteration:
    print("over")
print([x * 10 for x in Countdown(3)])
g = Grid()
g["a"] = 1
print("a" in g, "b" in g, g["a"], list(reversed(g)))
m = Money(7)
print(abs(m), round(m), round(m, 2), divmod(m, 3), pow(m, 2), pow(m, 2, 5), ~m)
""",
        poop="""
class Countdown:
    def __init__(self, n):
        self.n = n
    def __iter__(self):
        return self
    def __next__(self):
        (self.n == 0).if_true(lambda: StopIteration.raise_())
        self.n = self.n - 1
        return self.n + 1

class Grid:
    def __init__(self):
        self.cells = {}
    def __contains__(self, k):
        return self.cells.includes(k)
    def __getitem__(self, k):
        return self.cells.at(k)
    def __setitem__(self, k, v):
        self.cells.at_put(k, v)
    def __reversed__(self):
        return [2, 1].iter()

class Money:
    def __init__(self, n):
        self.n = n
    def __abs__(self):
        return "abs"
    def __round__(self, n=None):
        return ("round", n)
    def __divmod__(self, other):
        return (self.n, other)
    def __pow__(self, e, m=None):
        return (e, m)
    def __invert__(self):
        return "invert"

c = Countdown(2)
(c.next(), c.next(), c.next("spent")).print()
Try(lambda: c.next()).except_(StopIteration, lambda e: "over".print()).run()
list(Countdown(3).iter().map(lambda x: x * 10)).print()
g = Grid()
g.at_put("a", 1)
(g.includes("a"), g.includes("b"), g.at("a"), list(g.reversed())).print()
m = Money(7)
(m.abs(), m.round(), m.round(2), m.divmod(3), m.pow(2), m.pow(2, 5), m.bit_invert()).print()
""",
    ),
    "membership of an enum and a flag (ADR 288)": Pair(
        python="""
from enum import Enum, Flag
class Color(Enum):
    RED = 1
    GREEN = 2
class Perm(Flag):
    R = 4
    W = 2
    X = 1
print(Color.RED in Color, 2 in Color, 7 in Color)
print(Perm.R in (Perm.R | Perm.W), Perm.X in (Perm.R | Perm.W))
""",
        poop="""
class Color(Enum):
    RED = 1
    GREEN = 2
class Perm(Flag):
    R = 4
    W = 2
    X = 1
(Color.includes(Color.RED), Color.includes(2), Color.includes(7)).print()
((Perm.R | Perm.W).includes(Perm.R), (Perm.R | Perm.W).includes(Perm.X)).print()
""",
    ),
    "a builtin's name in an annotation (ADR 289)": Pair(
        python="""
class Shape:
    pass
class Factory:
    kind: type = Shape
    def build(self, kind: type[Shape]) -> Shape:
        return kind()
print(type(Factory().build(Shape)).__name__, Factory.kind.__name__)
""",
        poop="""
class Shape:
    pass
class Factory:
    kind: type = Shape
    def build(self, kind: type[Shape]) -> Shape:
        return kind()
(Factory().build(Shape).class_name(), Factory.kind.name()).print()
""",
    ),
    "a class that writes only __repr__ (ADR 290)": Pair(
        python="""
class R:
    def __repr__(self):
        return "R!"
class S(R):
    def __str__(self):
        return "s"
class E(Exception):
    def __repr__(self):
        return "E!"
print(R(), S(), [R(), S()], str(R()), str(E("boom")), f"{R()}")
""",
        poop="""
class R:
    def __repr__(self):
        return "R!"
class S(R):
    def __str__(self):
        return "s"
class E(Exception):
    def __repr__(self):
        return "E!"
(R(), S(), [R(), S()], str(R()), str(E("boom")), f"{R()}").print()
""",
    ),
    "the yield a refusal suggests (ADR 291)": Pair(
        python="""
class Even:
    def of(self, xs):
        for x in xs:
            if x % 2 == 0:
                yield x
print(list(Even().of([1, 2, 3, 4])))
""",
        poop="""
class Even:
    def of(self, xs):
        yield from xs.filter(lambda x: x % 2 == 0)
list(Even().of([1, 2, 3, 4])).print()
""",
    ),
    "register reads the class off an annotation (ADR 293)": Pair(
        python="""
from functools import singledispatchmethod
class Show:
    @singledispatchmethod
    def show(self, x):
        return "thing"
    @show.register
    def show_int(self, x: int):
        return "int"
    @show.register
    def show_list(self, x: list) -> str:
        return "list"
s = Show()
print(s.show(1), s.show([1]), s.show("a"), s.show(True))
""",
        poop="""
class Show:
    @Functools.singledispatchmethod
    def show(self, x):
        return "thing"
    @show.register
    def show_int(self, x: int):
        return "int"
    @show.register
    def show_list(self, x: list) -> str:
        return "list"
s = Show()
(s.show(1), s.show([1]), s.show("a"), s.show(True)).print()
""",
        # Python's `bool` is an `int`, and POOP's stands beside it.
        recipe=Recipe(
            differs=(Differs(47, "int", "thing"), Differs(47, "'int'", "'thing'"))
        ),
    ),
    "BaseException, UnboundLocalError and IOError (ADR 294)": Pair(
        python="""
class Stop(BaseException):
    pass
class Early:
    def read(self):
        x = later
        later = 1
        return x
try:
    exit(3)
except BaseException as e:
    print(type(e).__name__)
try:
    try:
        raise Stop("s")
    except Exception:
        print("wrong")
except BaseException as e:
    print(e)
try:
    Early().read()
except NameError as e:
    print(type(e).__name__)
try:
    open("missing")
except IOError as e:
    print(type(e).__name__)
print(IOError == OSError, EnvironmentError == OSError)
print(issubclass(SystemExit, BaseException), issubclass(UnboundLocalError, NameError))
""",
        poop="""
class Stop(BaseException):
    pass
class Early:
    def read(self):
        x = later
        later = 1
        return x
kind = lambda e: e.class_name().print()
Try(lambda: exit(3)).except_(BaseException, kind).run()
Try(
    lambda: Try(lambda: Stop.raise_("s")).except_(
        Exception, lambda e: "wrong".print()
    ).run()
).except_(BaseException, lambda e: e.message().print()).run()
Try(lambda: Early().read()).except_(NameError, kind).run()
Try(lambda: Path("missing").open()).except_(IOError, kind).run()
(IOError == OSError, EnvironmentError == OSError).print()
(SystemExit.is_subclass(BaseException), UnboundLocalError.is_subclass(NameError)).print()
""",
    ),
    "generators of random numbers a program holds (ADR 295)": Pair(
        python="""
import random
r = random.Random(7)
print(r.random(), r.randint(1, 100), r.choice("abc"), r.gauss(0, 1))
state = r.getstate()
first = r.random()
r.setstate(state)
print(r.random() == first)
class Dice(random.Random):
    def roll(self):
        return self.randint(1, 6)
print(Dice(3).roll(), random.SystemRandom().randint(4, 4))
""",
        poop="""
r = Random.Random(7)
(r.random(), r.randint(1, 100), r.choice("abc"), r.gauss(0, 1)).print()
state = r.getstate()
first = r.random()
r.setstate(state)
(r.random() == first).print()
class Dice(Random.Random):
    def roll(self):
        return self.randint(1, 6)
(Dice(3).roll(), Random.SystemRandom().randint(4, 4)).print()
""",
    ),
    "a sum of numbers (ADR 315)": Pair(
        python="""
import decimal
import fractions
print(sum([0.1] * 10), sum([0.1, 0.2, 0.3]), sum([1e16, 1.0, -1e16]))
print(sum([1j, 0.1, 0.2]), sum([1, 2, 0.1, 0.2, 3]), sum([0.1, 0.2, 0.3], 0.5))
print(sum([True]), sum([True, True]), sum([-0.0]), sum([0.1, 0.2], True))
print(sum([decimal.Decimal("0.1"), 1]))
print(sum([0.1, 0.2, 0.3, fractions.Fraction(1, 2), 0.1, 0.1, 0.1]))
class Half(float):
    def __radd__(self, other):
        return float(other) / 2
class Whole(int):
    def __radd__(self, other):
        return -1
print(sum([1.0, Half(2), 0.1, 0.2]), sum([1, Whole(2)]), sum([1.0, Whole(2), 0.1]))
""",
        poop="""
([0.1] * 10).sum().print(end=" ")
([0.1, 0.2, 0.3].sum(), [1e16, 1.0, -1e16].sum()).print()
([1j, 0.1, 0.2].sum(), [1, 2, 0.1, 0.2, 3].sum(), [0.1, 0.2, 0.3].sum(0.5)).print()
([True].sum(), [True, True].sum(), [-0.0].sum(), [0.1, 0.2].sum(True)).print()
[Decimal("0.1"), 1].sum().print()
[0.1, 0.2, 0.3, Fraction(1, 2), 0.1, 0.1, 0.1].sum().print()
class Half(float):
    def __radd__(self, other):
        return float(other) / 2
class Whole(int):
    def __radd__(self, other):
        return -1
([1.0, Half(2), 0.1, 0.2].sum(), [1, Whole(2)].sum(), [1.0, Whole(2), 0.1].sum()).print()
""",
    ),
    "a test case that shares its tests": Pair(
        python="""
import unittest
class Shared:
    def setUp(self):
        print("set up")
    def test_shared(self):
        self.assertEqual(self.answer(), 1)
class Slow(unittest.TestCase):
    def test_slow(self):
        self.fail("slow")
class TestQuick(Shared, Slow):
    test_slow = None
    def answer(self):
        return 2
unittest.main()
""",
        poop="""
class Shared:
    def setUp(self):
        "set up".print()
    def test_shared(self):
        self.assertEqual(self.answer(), 1)
class Slow(Unittest.TestCase):
    def test_slow(self):
        self.fail("slow")
class TestQuick(Shared, Slow):
    test_slow = None
    def answer(self):
        return 2
Unittest.main()
""",
        recipe=Recipe(
            errors=slice(-3, None), mask=(r"in \d\.\d+s",), fails=False, status=1
        ),
    ),
    "a web server that writes its own steps (ADR 316)": Pair(
        python="""
import http.server, threading, urllib.request, urllib.error, socketserver
class SH(http.server.SimpleHTTPRequestHandler):
    timeout = 5
    index_pages = ("a.txt",)
    extensions_map = {".txt": "text/x"}
    protocol_version = "HTTP/1.1"
    def setup(self):
        super().setup()
        self.count = 0
    def handle(self):
        print("handle")
        super().handle()
        print("handled", self.count)
    def do_GET(self):
        self.count += 1
        if self.path == "/moved": self.path = "/a.txt"
        super().do_GET()
    def send_head(self):
        print("head", self.path)
        f = super().send_head()
        print(f is None)
        return f
    def end_headers(self):
        self.send_header("X-A", "*")
        super().end_headers()
    def send_header(self, k, v):
        if k != "Date" and k != "Last-Modified" and k != "Server": print("header", k, v)
        super().send_header(k, v)
    def date_time_string(self, timestamp=None): return "now"
    def send_error(self, code, message=None, explain=None):
        print("error", int(code), message)
        super().send_error(code, message, explain)
    def log_message(self, f, *a): print("log", f, len(a))
    def list_directory(self, p):
        self.send_error(403, "no listing")
        return None
    def copyfile(self, s, o):
        o.write(b"HI")
class S(http.server.HTTPServer):
    def verify_request(self, r, a):
        print("verify"); return True
    def finish_request(self, r, a):
        print("finish"); super().finish_request(r, a)
s = S(("127.0.0.1", 0), SH)
s.timeout = 5
u = "http://127.0.0.1:" + str(s.server_address[1]) + "/"
def ask(path):
    def go():
        try:
            r = urllib.request.urlopen(u + path, timeout=5)
            out.append((r.status, r.read(), r.headers["X-A"], r.headers["Content-Type"], r.headers["Date"]))
        except urllib.error.HTTPError as e:
            out.append(("HTTPError", e.code, e.headers["Date"]))
    out = []
    t = threading.Thread(target=go)
    t.start()
    s.handle_request()
    t.join()
    print(repr(out[0]))
ask("a.txt"); ask("moved"); ask(""); ask("sub/"); ask("none")
s.server_close()
class Echo(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        print(self.server is t, self.client_address[0])
        self.send_response(204)
        self.end_headers()
    def log_message(self, f, *a): None
    def parse_request(self):
        r = super().parse_request()
        print("parsed", r, self.command)
        return r
with socketserver.TCPServer(("127.0.0.1", 0), Echo) as t:
    s = t
    s.timeout = 5
    u = "http://127.0.0.1:" + str(s.server_address[1]) + "/"
    print(isinstance(t, http.server.HTTPServer), issubclass(http.server.HTTPServer, socketserver.TCPServer))
    ask("")
""",
        poop="""
class SH(Http.server.SimpleHTTPRequestHandler):
    timeout = 5
    index_pages = ("a.txt",)
    extensions_map = {".txt": "text/x"}
    protocol_version = "HTTP/1.1"
    def setup(self):
        super().setup()
        self.count = 0
    def handle(self):
        "handle".print()
        super().handle()
        ("handled", self.count).print()
    def do_GET(self):
        self.count += 1
        (self.path == "/moved").if_true(lambda: self.set_attr("path", "/a.txt"))
        super().do_GET()
    def send_head(self):
        ("head", self.path).print()
        f = super().send_head()
        f.is_none().print()
        return f
    def end_headers(self):
        self.send_header("X-A", "*")
        super().end_headers()
    def send_header(self, k, v):
        ["Date", "Last-Modified", "Server"].includes(k).if_false(lambda: ("header", k, v).print())
        super().send_header(k, v)
    def date_time_string(self, timestamp=None): return "now"
    def send_error(self, code, message=None, explain=None):
        ("error", int(code), message).print()
        super().send_error(code, message, explain)
    def log_message(self, f, *a): ("log", f, a.len()).print()
    def list_directory(self, p):
        self.send_error(403, "no listing")
        return None
    def copyfile(self, s, o):
        o.write(b"HI")
class S(Http.server.HTTPServer):
    def verify_request(self, r, a):
        "verify".print()
        return True
    def finish_request(self, r, a):
        "finish".print()
        super().finish_request(r, a)
s = S(("127.0.0.1", 0), SH)
s.timeout = 5
u = "http://127.0.0.1:" + str(s.server_address.at(1)) + "/"
class Asker(Object):
    def ok(self, u, path):
        r = Urllib.request.urlopen(u + path, timeout=5)
        return (r.status, r.read(), r.headers.at("X-A"), r.headers.at("Content-Type"), r.headers.at("Date"))
    def go(self, u, path, s):
        out = []
        t = Threading.Thread(target=lambda: Try(lambda: out.append(self.ok(u, path))).except_(Urllib.error.HTTPError, lambda e: out.append(("HTTPError", e.code, e.headers.at("Date")))).run())
        t.start()
        s.handle_request()
        t.join()
        out.at(0).repr().print()
ask = lambda path: Asker().go(u, path, s)
ask("a.txt")
ask("moved")
ask("")
ask("sub/")
ask("none")
s.server_close()
class Echo(Http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        (self.server.is_identical(t), self.client_address.at(0)).print()
        self.send_response(204)
        self.end_headers()
    def log_message(self, f, *a): None
    def parse_request(self):
        r = super().parse_request()
        ("parsed", r, self.command).print()
        return r
t = Socketserver.TCPServer(("127.0.0.1", 0), Echo)
(t.is_instance(Http.server.HTTPServer), Http.server.HTTPServer.is_subclass(Socketserver.TCPServer)).print()
Asker().go("http://127.0.0.1:" + str(t.server_address.at(1)) + "/", "", t)
t.server_close()
""",
        recipe=Recipe(
            files=(("a.txt", "hi"), ("sub/b.txt", "b")),
            mask=(r"\w+, \d+ \w+ \d+ [\d:]+ GMT",),
        ),
    ),
    "a file read again after seek": Pair(
        python="""
import io
f = io.StringIO("a\\nb\\n")
print(len(list(f)), len(list(f)))
f.seek(0)
print(list(f))
f.write("c\\n")
f.seek(4)
print(next(f), next(f, "end"))
with open("log.txt", "w+") as g:
    g.write("x\\ny\\n")
    g.seek(0)
    print(sum(1 for line in g))
    g.seek(2)
    print([line for line in g])
""",
        poop="""
f = Io.StringIO("a\\nb\\n")
(list(f).len(), list(f).len()).print()
f.seek(0)
list(f).print()
f.write("c\\n")
f.seek(4)
(f.next(), f.next("end")).print()
g = Path("log.txt").open("w+")
g.write("x\\ny\\n")
g.seek(0)
g.map(lambda line: 1).sum().print()
g.seek(2)
list(g).print()
g.close()
""",
    ),
    "exceptions Python builds from their parts (ADR 318)": Pair(
        python="""
import asyncio, argparse, calendar, configparser, http.client, json, netrc, re, smtplib, subprocess, tomllib, urllib.error, xmlrpc.client
def show(exc, *fields):
    print(str(exc))
    for name in fields:
        print(name, getattr(exc, name))
show(subprocess.CalledProcessError(3, ["a"], "out"), "returncode", "cmd", "output", "stdout", "stderr")
show(subprocess.CalledProcessError(-9, "a"))
show(subprocess.TimeoutExpired(["a"], 2), "timeout", "cmd")
show(smtplib.SMTPDataError(5, "m"), "smtp_code", "smtp_error")
show(smtplib.SMTPSenderRefused(5, b"m", "s"), "sender")
show(smtplib.SMTPRecipientsRefused({"a": (1, b"x")}), "recipients")
show(netrc.NetrcParseError("m", "f", 1), "msg", "filename", "lineno")
show(http.client.IncompleteRead(b"a", 3), "partial", "expected")
show(http.client.BadStatusLine("l"), "line")
show(http.client.LineTooLong("header"))
show(http.client.UnknownProtocol("9"), "version")
show(xmlrpc.client.Fault(402, "saldo"), "faultCode", "faultString")
show(xmlrpc.client.ProtocolError("u", 1, "m", {"a": "b"}), "url", "errcode", "errmsg", "headers")
show(asyncio.IncompleteReadError(b"a", 3), "partial", "expected")
show(asyncio.LimitOverrunError("m", 2), "consumed")
show(re.PatternError("m", "pp", 1), "msg", "pattern", "pos", "lineno", "colno")
show(argparse.ArgumentError(None, "m"), "argument_name")
show(argparse.ArgumentError(argparse.ArgumentParser().add_argument("--n"), "m"), "argument_name")
show(json.JSONDecodeError("m", "doc", 1), "msg", "doc", "pos", "lineno", "colno")
show(tomllib.TOMLDecodeError("m", "doc", 1), "msg", "doc", "pos", "lineno", "colno")
show(calendar.IllegalMonthError(13), "month")
show(calendar.IllegalWeekdayError(9), "weekday")
show(configparser.NoSectionError("a"), "section")
show(configparser.NoOptionError("o", "s"), "option", "section")
show(configparser.DuplicateOptionError("s", "o", source="f", lineno=2), "source", "lineno")
show(configparser.DuplicateSectionError("s"), "section", "source")
show(configparser.InterpolationMissingOptionError("o", "s", "raw", "ref"), "reference")
show(configparser.MissingSectionHeaderError("f", 1, "l"), "source", "line")
show(configparser.ParsingError("f"), "errors")
show(urllib.error.URLError("why"), "reason")
show(urllib.error.HTTPError("u", 404, "NF", {}, None), "code", "reason")
class Broke(subprocess.CalledProcessError):
    def __init__(self, code):
        super().__init__(code, "job")
        self.note = "n"
try:
    raise Broke(4)
except subprocess.CalledProcessError as e:
    show(e, "returncode", "note")
    e.returncode = 5
    show(e, "returncode")
try:
    json.loads("{")
except json.JSONDecodeError as e:
    show(e, "lineno", "msg", "doc")
try:
    configparser.ConfigParser().get("s", "o")
except configparser.NoSectionError as e:
    show(e, "section")
try:
    re.compile("(")
except re.PatternError as e:
    show(e, "pos", "pattern")
""",
        poop="""
class Shown(Object):
    def show(self, exc, *fields):
        exc.message().print()
        fields.do(lambda name: (name, exc.get_attr(name)).print())
Shown().show(Subprocess.CalledProcessError(3, ["a"], "out"), "returncode", "cmd", "output", "stdout", "stderr")
Shown().show(Subprocess.CalledProcessError(-9, "a"))
Shown().show(Subprocess.TimeoutExpired(["a"], 2), "timeout", "cmd")
Shown().show(Smtplib.SMTPDataError(5, "m"), "smtp_code", "smtp_error")
Shown().show(Smtplib.SMTPSenderRefused(5, b"m", "s"), "sender")
Shown().show(Smtplib.SMTPRecipientsRefused({"a": (1, b"x")}), "recipients")
Shown().show(Netrc.NetrcParseError("m", "f", 1), "msg", "filename", "lineno")
Shown().show(Http.client.IncompleteRead(b"a", 3), "partial", "expected")
Shown().show(Http.client.BadStatusLine("l"), "line")
Shown().show(Http.client.LineTooLong("header"))
Shown().show(Http.client.UnknownProtocol("9"), "version")
Shown().show(Xmlrpc.client.Fault(402, "saldo"), "faultCode", "faultString")
Shown().show(Xmlrpc.client.ProtocolError("u", 1, "m", {"a": "b"}), "url", "errcode", "errmsg", "headers")
Shown().show(Async.IncompleteReadError(b"a", 3), "partial", "expected")
Shown().show(Async.LimitOverrunError("m", 2), "consumed")
Shown().show(Re.PatternError("m", "pp", 1), "msg", "pattern", "pos", "lineno", "colno")
Shown().show(Argparse.ArgumentError(None, "m"), "argument_name")
Shown().show(Argparse.ArgumentError(Argparse.ArgumentParser().add_argument("--n"), "m"), "argument_name")
Shown().show(Json.JSONDecodeError("m", "doc", 1), "msg", "doc", "pos", "lineno", "colno")
Shown().show(Tomllib.TOMLDecodeError("m", "doc", 1), "msg", "doc", "pos", "lineno", "colno")
Shown().show(Calendar.IllegalMonthError(13), "month")
Shown().show(Calendar.IllegalWeekdayError(9), "weekday")
Shown().show(Configparser.NoSectionError("a"), "section")
Shown().show(Configparser.NoOptionError("o", "s"), "option", "section")
Shown().show(Configparser.DuplicateOptionError("s", "o", source="f", lineno=2), "source", "lineno")
Shown().show(Configparser.DuplicateSectionError("s"), "section", "source")
Shown().show(Configparser.InterpolationMissingOptionError("o", "s", "raw", "ref"), "reference")
Shown().show(Configparser.MissingSectionHeaderError("f", 1, "l"), "source", "line")
Shown().show(Configparser.ParsingError("f"), "errors")
Shown().show(Urllib.error.URLError("why"), "reason")
Shown().show(Urllib.error.HTTPError("u", 404, "NF", {}, None), "code", "reason")
class Broke(Subprocess.CalledProcessError):
    def __init__(self, code):
        super().__init__(code, "job")
        self.note = "n"
Try(lambda: Broke(4).raise_()).except_(
    Subprocess.CalledProcessError, lambda e: Shown().show(e, "returncode", "note")
).run()
b = Broke(4)
b.returncode = 5
Shown().show(b, "returncode")
Try(lambda: Json.loads("{")).except_(
    Json.JSONDecodeError, lambda e: Shown().show(e, "lineno", "msg", "doc")
).run()
Try(lambda: Configparser.ConfigParser().get("s", "o")).except_(
    Configparser.NoSectionError, lambda e: Shown().show(e, "section")
).run()
Try(lambda: Re.compile("(")).except_(
    Re.PatternError, lambda e: Shown().show(e, "pos", "pattern")
).run()
""",
    ),
    "a fault a program's server raises (ADR 318)": Pair(
        python="""
import threading, xmlrpc.client, xmlrpc.server
class Bank:
    def pay(self, n):
        raise xmlrpc.client.Fault(402, "saldo")
    def broken(self):
        raise ValueError("x")
s = xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0), logRequests=False)
s.register_instance(Bank())
p = xmlrpc.client.ServerProxy("http://127.0.0.1:" + str(s.server_address[1]))
def ask(call):
    t = threading.Thread(target=s.handle_request)
    t.start()
    try:
        call()
    except xmlrpc.client.Fault as e:
        print(e.faultCode, e.faultString, "|", str(e))
    t.join()
ask(lambda: p.pay(1))
ask(lambda: p.broken())
s.server_close()
print(xmlrpc.client.dumps(xmlrpc.client.Fault(4, "x")) == xmlrpc.client.dumps(xmlrpc.client.Fault(4, "x"), methodresponse=True))
""",
        poop="""
class Bank(Object):
    def pay(self, n):
        Xmlrpc.client.Fault(402, "saldo").raise_()
    def broken(self):
        ValueError.raise_("x")
s = Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0), logRequests=False)
s.register_instance(Bank())
p = Xmlrpc.client.ServerProxy("http://127.0.0.1:" + str(s.server_address.at(1)))
class Client(Object):
    def ask(self, call):
        t = Threading.Thread(target=lambda: s.handle_request())
        t.start()
        Try(call).except_(
            Xmlrpc.client.Fault,
            lambda e: (e.faultCode, e.faultString, "|", e.message()).print(),
        ).run()
        t.join()
Client().ask(lambda: p.pay(1))
Client().ask(lambda: p.broken())
s.server_close()
(Xmlrpc.client.dumps(Xmlrpc.client.Fault(4, "x")) == Xmlrpc.client.dumps(Xmlrpc.client.Fault(4, "x"), methodresponse=True)).print()
""",
    ),
    "a class found by either of its spellings": Pair(
        python="""
import functools
class Stack(list): pass
class Tall(Stack): pass
class Id(int): pass
class Name(str): pass
class Conf(dict): pass
f = functools.singledispatch(lambda x: "other")
f.register(list, lambda x: "list")
f.register(int, lambda x: "int")
f.register(str, lambda x: "str")
f.register(dict, lambda x: "dict")
print(f(Stack()), f(Tall()), f(Id(1)), f(Name("a")), f(Conf()), f(()), f([]))
f.register(Stack, lambda x: "stack")
print(f(Tall()), f([]), f.dispatch(Tall)(1), f.dispatch(Conf)(1))
class Shower:
    @functools.singledispatchmethod
    def show(self, x):
        return "other"
    @show.register
    def _(self, x: list):
        return "list"
print(Shower().show(Stack()), Shower().show(1))
sizes = {list: "l", int: "i"}
print(sizes[type([])], sizes[type(1)], type("a") in {str, int}, [type(1)].index(int))
""",
        poop="""
class Stack(list): pass
class Tall(Stack): pass
class Id(int): pass
class Name(str): pass
class Conf(dict): pass
f = Functools.singledispatch(lambda x: "other")
f.register(list, lambda x: "list")
f.register(int, lambda x: "int")
f.register(str, lambda x: "str")
f.register(dict, lambda x: "dict")
(f(Stack()), f(Tall()), f(Id(1)), f(Name("a")), f(Conf()), f(()), f([])).print()
f.register(Stack, lambda x: "stack")
(f(Tall()), f([]), f.dispatch(Tall)(1), f.dispatch(Conf)(1)).print()
class Shower(Object):
    @Functools.singledispatchmethod
    def show(self, x):
        return "other"
    @show.register
    def _(self, x: list):
        return "list"
(Shower().show(Stack()), Shower().show(1)).print()
sizes = {list: "l", int: "i"}
(sizes.at([].class_()), sizes.at((1).class_()), {str, int}.includes("a".class_()), [(1).class_()].index(int)).print()
""",
    ),
    "the managers an ExitStack holds": Pair(
        python="""
import asyncio
import contextlib
class Lock:
    def __init__(self, name, drops=False):
        self.name = name
        self.drops = drops
    def __enter__(self):
        print("in", self.name)
        return self.name
    def __exit__(self, kind, error, trace):
        print("out", self.name, kind is None, error is None, trace is None if error is None else str(error))
        return self.drops
class Door:
    async def __aenter__(self):
        print("open")
        return "door"
    async def __aexit__(self, kind, error, trace):
        print("shut", kind is None, error is None)
        return False
with contextlib.ExitStack() as s:
    print(s.enter_context(Lock("a")))
    s.push(Lock("b"))
with contextlib.ExitStack() as s:
    s.enter_context(Lock("c", True))
    s.enter_context(Lock("d"))
    raise ValueError("bad")
class Program:
    async def ok(self):
        async with contextlib.AsyncExitStack() as s:
            print(await s.enter_async_context(Door()))
            s.enter_context(Lock("e"))
            s.push(Lock("f"))
            s.push_async_exit(Door())
    async def bad(self):
        async with contextlib.AsyncExitStack() as s:
            s.enter_context(Lock("g", True))
            await s.enter_async_context(Door())
            raise ValueError("worse")
asyncio.run(Program().ok())
asyncio.run(Program().bad())
""",
        poop="""
class Lock(Object):
    def __init__(self, name, drops=False):
        self.name = name
        self.drops = drops
    def __enter__(self):
        ("in", self.name).print()
        return self.name
    def __exit__(self, kind, error, trace):
        shown = error.is_none().if_true_if_false(
            lambda: trace.is_none(), lambda: error.message()
        )
        ("out", self.name, kind.is_none(), error.is_none(), shown).print()
        return self.drops
class Door(Object):
    async def __aenter__(self):
        "open".print()
        return "door"
    async def __aexit__(self, kind, error, trace):
        ("shut", kind.is_none(), error.is_none()).print()
        return False
class Program(Object):
    def unwound(self, s):
        s.enter_context(Lock("a")).print()
        s.push(Lock("b"))
    def dropped(self, s):
        s.enter_context(Lock("c", True))
        s.enter_context(Lock("d"))
        ValueError.raise_("bad")
    async def ok(self, s):
        s.enter_async_context(Door()).await_().print()
        s.enter_context(Lock("e"))
        s.push(Lock("f"))
        s.push_async_exit(Door())
    async def bad(self, s):
        s.enter_context(Lock("g", True))
        s.enter_async_context(Door()).await_()
        ValueError.raise_("worse")
    async def main(self, body):
        AsyncWith(lambda: Contextlib.AsyncExitStack()).do(body).await_()
p = Program()
With(lambda: Contextlib.ExitStack()).do(lambda s: p.unwound(s))
With(lambda: Contextlib.ExitStack()).do(lambda s: p.dropped(s))
Async.run(p.main(lambda s: p.ok(s)))
Async.run(p.main(lambda s: p.bad(s)))
""",
    ),
    "an iterator whose element failed gives the next one": Pair(
        python="""
import itertools
def half(n):
    if n == 2:
        raise ValueError("two")
    return n * 10
def walked(it):
    got = []
    while True:
        try:
            got.append(next(it))
        except StopIteration:
            return " | ".join(map(str, got))
        except ValueError as e:
            got.append(str(e))
class Steps:
    def __init__(self):
        self.failed = False
    def __getitem__(self, i):
        if i == 1 and not self.failed:
            self.failed = True
            raise ValueError("once")
        if i == 3:
            raise IndexError("end")
        return i
xs = [1, 2, 3]
print(walked(map(half, xs)))
print(walked(filter(half, xs)))
print(walked(enumerate(map(half, xs))))
print(walked(zip(map(half, xs), "abc")))
print(walked(itertools.starmap(lambda a: half(a), [[1], [2], [3]])))
print(walked(itertools.takewhile(half, xs)))
print(walked(itertools.pairwise(map(half, [1, 2, 3, 4]))))
print(walked(itertools.chain.from_iterable(map(lambda n: [half(n)], xs))))
print(walked(iter(Steps())))
""",
        poop="""
class Program(Object):
    def half(self, n):
        (n == 2).if_true(lambda: ValueError.raise_("two"))
        return n * 10
    def walked(self, it):
        got = []
        step = lambda: Try(lambda: got.append(it.next())).except_(
            ValueError, lambda e: got.append(e.message())
        ).run()
        more = lambda: Try(lambda: (step(), True).at(1)).except_(
            StopIteration, lambda e: False
        ).run()
        more.while_true(lambda: None)
        return " | ".join(got.map(str))
class Steps(Object):
    def __init__(self):
        self.failed = False
    def __getitem__(self, i):
        (i == 1).and_(lambda: self.failed.not_()).if_true(lambda: self.fail())
        (i == 3).if_true(lambda: IndexError.raise_("end"))
        return i
    def fail(self):
        self.failed = True
        ValueError.raise_("once")
p = Program()
half = lambda n: p.half(n)
xs = [1, 2, 3]
p.walked(xs.map(half)).print()
p.walked(xs.filter(half)).print()
p.walked(xs.map(half).enumerate()).print()
p.walked(xs.map(half).zip("abc")).print()
p.walked(Itertools.starmap(half, [[1], [2], [3]])).print()
p.walked(Itertools.takewhile(half, xs)).print()
p.walked(Itertools.pairwise([1, 2, 3, 4].map(half))).print()
p.walked(Itertools.chain.from_iterable(xs.map(lambda n: [half(n)]))).print()
p.walked(Steps().iter()).print()
""",
    ),
    "an object read twice is one object": Pair(
        python="""
import decimal
import email
import re
import xml.etree.ElementTree as ET
root = ET.fromstring("<a><b/><c/></a>")
print(root[0] is root[0], root.find("b") is root[0], list(root)[1] is root[1], list(root.iter())[0] is root)
print(root[0] is root[1], ET.ElementTree(root).getroot() is root)
made = ET.Element("d")
root.append(made)
print(root[2] is made, ET.SubElement(root, "e") is root[3])
p = re.compile("a")
print(p.match("a").re is p, p.match("a").re is re.compile("b"))
m = email.message_from_string("Content-Type: multipart/mixed; boundary=x\\n\\n--x\\n\\nhi\\n--x--\\n")
print(m.get_payload(0) is m.get_payload(0), next(m.walk()) is m)
print(decimal.getcontext() is decimal.getcontext())
mine = decimal.Context(prec=5)
decimal.setcontext(mine)
print(decimal.getcontext() is mine)
""",
        poop="""
root = ElementTree.fromstring("<a><b/><c/></a>")
(root.at(0).is_identical(root.at(0)), root.find("b").is_identical(root.at(0)), list(root).at(1).is_identical(root.at(1)), list(root.iter()).at(0).is_identical(root)).print()
(root.at(0).is_identical(root.at(1)), ElementTree.ElementTree(root).getroot().is_identical(root)).print()
made = ElementTree.Element("d")
root.append(made)
(root.at(2).is_identical(made), ElementTree.SubElement(root, "e").is_identical(root.at(3))).print()
p = Re.compile("a")
(p.match("a").re.is_identical(p), p.match("a").re.is_identical(Re.compile("b"))).print()
m = Email.message_from_string("Content-Type: multipart/mixed; boundary=x\\n\\n--x\\n\\nhi\\n--x--\\n")
(m.get_payload(0).is_identical(m.get_payload(0)), m.walk().next().is_identical(m)).print()
Decimal.getcontext().is_identical(Decimal.getcontext()).print()
mine = Decimal.Context(prec=5)
Decimal.setcontext(mine)
Decimal.getcontext().is_identical(mine).print()
""",
    ),
    "a constructor reads bytes, a bool and an index": Pair(
        python="""
class Two:
    def __index__(self):
        return 2
def shown(run):
    try:
        print(run())
    except (TypeError, ValueError) as e:
        print(type(e).__name__)
shown(lambda: int(b"12"))
shown(lambda: int(bytearray(b"ff"), 16))
shown(lambda: int(b"zz"))
shown(lambda: float(b" 1.5 "))
shown(lambda: float(b"x"))
shown(lambda: complex(True))
shown(lambda: complex(True, False))
shown(lambda: bytes(True))
shown(lambda: bytearray(False))
shown(lambda: bytes([True, Two()]))
shown(lambda: bytes(Two()))
shown(lambda: bytes([None]))
""",
        poop="""
class Two:
    def __index__(self):
        return 2
shown = lambda run: Try(lambda: run().print()).except_(
    (TypeError, ValueError), lambda e: e.class_name().print()
).run()
shown(lambda: int(b"12"))
shown(lambda: int(bytearray(b"ff"), 16))
shown(lambda: int(b"zz"))
shown(lambda: float(b" 1.5 "))
shown(lambda: float(b"x"))
shown(lambda: complex(True))
shown(lambda: complex(True, False))
shown(lambda: bytes(True))
shown(lambda: bytearray(False))
shown(lambda: bytes([True, Two()]))
shown(lambda: bytes(Two()))
shown(lambda: bytes([None]))
""",
    ),
    "a collection in a template": Pair(
        python="""
from collections import Counter, OrderedDict, deque, namedtuple
P = namedtuple("P", "x y")
print(f"{P(1, 2)} {[P(1, 2)]} {Counter('aab')} {OrderedDict(a=1)}")
print("%s %s" % (P(1, 2), Counter("a")))
print("{0.x} {1[a]} {2[1][0]}".format(P(1, 2), {"a": [1]}, [1, [5]]))
xs = [1]
xs.append(xs)
print("{} {!r} {[0]}".format(xs, xs, xs) + " " + "%s" % (xs,))
d = {}
d["d"] = d
print(f"{d}")
try:
    print("b" % deque("a"))
except TypeError:
    print("no field")
""",
        poop="""
P = namedtuple("P", "x y")
f"{P(1, 2)} {[P(1, 2)]} {Counter('aab')} {OrderedDict(a=1)}".print()
("%s %s" % (P(1, 2), Counter("a"))).print()
"{0.x} {1[a]} {2[1][0]}".format(P(1, 2), {"a": [1]}, [1, [5]]).print()
xs = [1]
xs.append(xs)
("{} {!r} {[0]}".format(xs, xs, xs) + " " + "%s" % (xs,)).print()
d = {}
d.at_put("d", d)
f"{d}".print()
Try(lambda: ("b" % deque("a")).print()).except_(
    TypeError, lambda e: "no field".print()
).run()
""",
    ),
    "named tuples Python answers, and Counter ^ (ADR 320)": Pair(
        python="""
from collections import Counter
from datetime import date
from decimal import Decimal
day = date(2024, 2, 29).isocalendar()
print(f"{day.year} {day.week} {day.weekday} {day == (2024, 9, 4)}")
parts = Decimal("-1.10").as_tuple()
print(f"{parts} {parts.digits} {Decimal(parts)}")
c = Counter("aab") ^ Counter("abb")
print(c)
c ^= Counter("c")
print(c)
""",
        poop="""
day = Date(2024, 2, 29).isocalendar()
f"{day.year} {day.week} {day.weekday} {day == (2024, 9, 4)}".print()
parts = Decimal("-1.10").as_tuple()
f"{parts} {parts.digits} {Decimal(parts)}".print()
c = Counter("aab") ^ Counter("abb")
c.print()
c ^= Counter("c")
c.print()
""",
    ),
    "a template with no field for its value": Pair(
        python="""
import pathlib
class Plain:
    def __str__(self):
        return "plain"
class Keyed:
    def __getitem__(self, key):
        return "at " + str(key)
class Word(str):
    def __str__(self):
        return "word"
class Row(list):
    def __str__(self):
        return "row"
def shown(run):
    try:
        print(run())
    except TypeError as e:
        print("TypeError")
error = ValueError("bad")
shown(lambda: "a" % Plain())
shown(lambda: b"a" % Plain())
shown(lambda: "a%s" % Plain())
shown(lambda: "a" % error)
shown(lambda: "a%s" % error)
shown(lambda: "a" % pathlib.Path("b"))
shown(lambda: "a" % Word("b"))
shown(lambda: "a%s" % Word("b"))
shown(lambda: "a" % Row([1]))
shown(lambda: "a%s" % Row([1]))
shown(lambda: "a" % Keyed())
shown(lambda: "a%(k)s" % Keyed())
shown(lambda: "a%(k)s" % Plain())
shown(lambda: "a" % [1])
shown(lambda: "a" % {"b": 1})
shown(lambda: "a" % (Plain(),))
shown(lambda: "a" % 1)
shown(lambda: "a" % "b")
""",
        poop="""
class Plain(Object):
    def __str__(self):
        return "plain"
class Keyed(Object):
    def __getitem__(self, key):
        return "at " + str(key)
class Word(str):
    def __str__(self):
        return "word"
class Row(list):
    def __str__(self):
        return "row"
shown = lambda run: Try(lambda: run().print()).except_(TypeError, lambda e: "TypeError".print()).run()
error = ValueError("bad")
shown(lambda: "a" % Plain())
shown(lambda: b"a" % Plain())
shown(lambda: "a%s" % Plain())
shown(lambda: "a" % error)
shown(lambda: "a%s" % error)
shown(lambda: "a" % Path("b"))
shown(lambda: "a" % Word("b"))
shown(lambda: "a%s" % Word("b"))
shown(lambda: "a" % Row([1]))
shown(lambda: "a%s" % Row([1]))
shown(lambda: "a" % Keyed())
shown(lambda: "a%(k)s" % Keyed())
shown(lambda: "a%(k)s" % Plain())
shown(lambda: "a" % [1])
shown(lambda: "a" % {"b": 1})
shown(lambda: "a" % (Plain(),))
shown(lambda: "a" % 1)
shown(lambda: "a" % "b")
""",
    ),
    "how a library's objects and their subclasses print": Pair(
        python="""
import dataclasses,array,uuid,logging,io
@dataclasses.dataclass
class D:
    x: int
    y: str = "a"
    z: list = dataclasses.field(default_factory=list, metadata={"k": 1}, doc="d")
for f in dataclasses.fields(D): print(str(f))
class A(array.array): pass
print(A("i", [1]))
class U(uuid.UUID): pass
print(repr(U(int=1)))
class S(logging.StreamHandler): pass
print(S(io.StringIO()))
class F(logging.FileHandler): pass
print(F("/dev/null"))
class L(logging.Logger): pass
print(L("a"))
print(array.array("d"))
""",
        poop="""
@dataclass
class D:
    x: int
    y: str = "a"
    z: list = Dataclasses.field(default_factory=list, metadata={"k": 1}, doc="d")
Dataclasses.fields(D).do(lambda f: str(f).print())
class A(Array): pass
A("i", [1]).print()
class U(Uuid.UUID): pass
U(int=1).repr().print()
class S(Logging.StreamHandler): pass
S(Io.StringIO()).print()
class F(Logging.FileHandler): pass
F("/dev/null").print()
class L(Logging.Logger): pass
L("a").print()
Array("d").print()
""",
    ),
    "an exception's args and notes (ADR 328)": Pair(
        python="""
import traceback
class Field(Exception):
    def __init__(self, name, code):
        self.name = name
        super().__init__(name, code)
def report(e):
    print(e.args)
    print(e.args[1])
    e.add_note("while reading the form")
    e.args = [*e.args, "again"]
    print(str(e))
    print(traceback.format_exception_only(e)[-1], end="")
try:
    raise Field("age", 7)
except Field as e:
    report(e)
try:
    "é".encode("ascii")
except UnicodeEncodeError as e:
    print(e.args)
print(ValueError().args)
""",
        poop="""
class Field(Exception):
    def __init__(self, name, code):
        self.name = name
        super().__init__(name, code)
class Reporter:
    def report(self, e):
        e.args.repr().print()
        e.args.at(1).print()
        e.add_note("while reading the form")
        e.args = [*e.args, "again"]
        e.message().print()
        Traceback.format_exception(e).at(-1).print(end="")
Try(lambda: Field.raise_("age", 7)).except_(Field, Reporter().report).run()
Try(lambda: "é".encode("ascii")).except_(
    UnicodeEncodeError, lambda e: e.args.repr().print()
).run()
ValueError().args.repr().print()
""",
    ),
    "a sequence bisect reads by message (ADR 321)": Pair(
        python="""
import bisect
from collections import deque

class Squares:
    def __getitem__(self, i):
        return i * i

class Backwards(list):
    def __getitem__(self, i):
        return -super().__getitem__(i)

class Noted:
    def __init__(self):
        self.items = [1, 5]
    def __len__(self):
        return len(self.items)
    def __getitem__(self, i):
        return self.items[i]
    def insert(self, i, x):
        self.items.insert(i, x)

print(bisect.bisect(Squares(), 50, 0, 100))
print(bisect.bisect(Backwards([3, 2, 1]), -2), bisect.bisect_left("abcd", "c"))
d = deque([1, 3])
bisect.insort(d, 2)
print(list(d))
noted = Noted()
bisect.insort(noted, 3)
print(noted.items)
ys = Backwards([3, 2, 1])
bisect.insort(ys, -2)
print(list(ys))
""",
        poop="""
class Squares(object):
    def __getitem__(self, i):
        return i * i

class Backwards(list):
    def __getitem__(self, i):
        return super().at(i).negated()

class Noted(object):
    def __init__(self):
        self.items = [1, 5]
    def __len__(self):
        return self.items.len()
    def __getitem__(self, i):
        return self.items.at(i)
    def insert(self, i, x):
        self.items.insert(i, x)

Bisect.bisect(Squares(), 50, 0, 100).print()
(Bisect.bisect(Backwards([3, 2, 1]), -2), Bisect.bisect_left("abcd", "c")).print()
d = deque([1, 3])
Bisect.insort(d, 2)
list(d).print()
noted = Noted()
Bisect.insort(noted, 3)
noted.items.print()
ys = Backwards([3, 2, 1])
Bisect.insort(ys, -2)
list(ys).print()
""",
    ),
    "an adapter's process, nested and merged (ADR 322)": Pair(
        python="""
import logging

class Request(logging.LoggerAdapter):
    def process(self, msg, kwargs):
        kwargs["extra"] = {"user": "eva"}
        return ("[" + self.extra["id"] + "] " + msg, kwargs)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(user)s %(message)s")
log = logging.getLogger("web")
ana = logging.LoggerAdapter(log, {"user": "ana"})
ana.info("in %d", 5)
ana.debug("quiet")
Request(ana, {"id": "7"}).warning("nested")
Request(log, {"id": "8"}).error("own")
logging.LoggerAdapter(log, {"user": "ana"}, merge_extra=True).info("m", extra={"user": "bia"})
print(ana, ana.name)
""",
        poop="""
class Request(Logging.LoggerAdapter):
    def process(self, msg, kwargs):
        kwargs.at_put("extra", {"user": "eva"})
        return ("[" + self.extra.at("id") + "] " + msg, kwargs)

Logging.basicConfig(level=Logging.INFO, format="%(levelname)s %(user)s %(message)s")
log = Logging.getLogger("web")
ana = Logging.LoggerAdapter(log, {"user": "ana"})
ana.info("in %d", 5)
ana.debug("quiet")
Request(ana, {"id": "7"}).warning("nested")
Request(log, {"id": "8"}).error("own")
Logging.LoggerAdapter(log, {"user": "ana"}, merge_extra=True).info("m", extra={"user": "bia"})
(ana, ana.name).print()
""",
    ),
    "an action argparse runs (ADR 323)": Pair(
        python="""
import argparse

class Pair(argparse.Action):
    def __init__(self, option_strings, dest, sep="=", **kwargs):
        self.sep = sep
        super().__init__(option_strings, dest, **kwargs)
    def __call__(self, parser, namespace, values, option_string=None):
        setattr(namespace, self.dest, (option_string, values.split(self.sep)))

parser = argparse.ArgumentParser(prog="app", description="Sets.")
action = parser.add_argument("--set", action=Pair, sep=":", metavar="K:V", help="a pair", default="none")
parser.add_argument("rest", nargs="*", type=int)
print(action.sep, action.dest, action.option_strings, action.required)
print(repr(parser.parse_args(["--set", "a:b", "1", "2"]).set))
print(parser.parse_args([]).set)
print(parser.format_help())
""",
        poop="""
class Pair(Argparse.Action):
    def __init__(self, option_strings, dest, sep="=", **kwargs):
        self.sep = sep
        super().__init__(option_strings, dest, **kwargs)
    def __call__(self, parser, namespace, values, option_string=None):
        namespace.set_attr(self.dest, (option_string, values.split(self.sep)))

parser = Argparse.ArgumentParser(prog="app", description="Sets.")
action = parser.add_argument("--set", action=Pair, sep=":", metavar="K:V", help="a pair", default="none")
parser.add_argument("rest", nargs="*", type=int)
(action.sep, action.dest, action.option_strings, action.required).print()
parser.parse_args(["--set", "a:b", "1", "2"]).set.repr().print()
parser.parse_args([]).set.print()
parser.format_help().print()
""",
    ),
    "a test that checks many values (ADR 324)": Pair(
        python="""
import unittest
class TestMany(unittest.TestCase):
    def test_many(self):
        for n in [1, 2, 3, 4]:
            with self.subTest("even", n=n):
                self.assertEqual(n % 2, 0)
            print("after", n)
        with self.subTest(n=5):
            self.skipTest("later")
        with self.subTest(xs=[1]):
            1 / 0
unittest.main()
""",
        poop="""
class TestMany(Unittest.TestCase):
    def one(self, n):
        With(lambda: self.subTest("even", n=n)).do(lambda _: self.assertEqual(n % 2, 0))
        ("after", n).print()
    def test_many(self):
        [1, 2, 3, 4].do(lambda n: self.one(n))
        With(lambda: self.subTest(n=5)).do(lambda _: self.skipTest("later"))
        With(lambda: self.subTest(xs=[1])).do(lambda _: 1 / 0)
Unittest.main()
""",
        recipe=Recipe(
            errors=slice(-3, None), mask=(r"in \d\.\d+s",), fails=False, status=1
        ),
    ),
    "a dataclass's required field named as a class's message (ADR 333)": Pair(
        python="""
from dataclasses import dataclass, field, make_dataclass
@dataclass
class Person:
    name: str
    age: int
@dataclass(frozen=True, slots=True)
class Entry:
    size: int
    hash: str
@dataclass
class Child(Person):
    name: int
    superclass: str = "none"
print(Person("Ana", 3), Entry(1, "ab"), Child(1, 2), Entry(1, "ab").hash)
for build in (lambda: Person(3), lambda: Entry(3), lambda: make_dataclass("M", ["name"])()):
    try:
        build()
    except TypeError:
        print("refused")
print(make_dataclass("M", ["name", ("hash", int, field(default=3))])(2))
""",
        poop="""
@dataclass
class Person(Object):
    name: str
    age: int
@dataclass(frozen=True, slots=True)
class Entry(Object):
    size: int
    hash: str
@dataclass
class Child(Person):
    name: int
    superclass: str = "none"
(Person("Ana", 3), Entry(1, "ab"), Child(1, 2), Entry(1, "ab").hash).print()
(lambda: Person(3), lambda: Entry(3), lambda: Dataclasses.make_dataclass("M", ["name"])()).do(
    lambda build: Try(build).except_(TypeError, lambda _: "refused".print()).run()
)
Dataclasses.make_dataclass("M", ["name", ("hash", int, field(default=3))])(2).print()
""",
    ),
    "an argument named as an object's message (ADR 333)": Pair(
        python="""
import argparse
import multiprocessing
parser = argparse.ArgumentParser(prog="app")
parser.add_argument("--format", default="json")
parser.add_argument("--dir")
parser.add_argument("--hash", action="store_true")
args = parser.parse_args(["--dir", "out"])
print(args.format, args.dir, args.hash)
args.format = "text"
print(args.format, args, "format" in args, "print" in args)
print(argparse.Namespace(repr=1).repr)
with multiprocessing.get_context("fork").Manager() as manager:
    shared = manager.Namespace()
    shared.format = "json"
    shared.size = 2
    print(shared.format, shared.size, str(shared))
""",
        poop="""
parser = Argparse.ArgumentParser(prog="app")
parser.add_argument("--format", default="json")
parser.add_argument("--dir")
parser.add_argument("--hash", action="store_true")
args = parser.parse_args(["--dir", "out"])
(args.format, args.dir, args.hash).print()
args.format = "text"
(args.format, args, args.includes("format"), args.includes("print")).print()
Argparse.Namespace(repr=1).repr.print()
class App(Object):
    def run(self, manager):
        shared = manager.Namespace()
        shared.format = "json"
        shared.size = 2
        (shared.format, shared.size, str(shared)).print()
With(lambda: Multiprocessing.get_context("fork").Manager()).do(lambda manager: App().run(manager))
""",
    ),
    "a class that extends a dataclass shows its own fields": Pair(
        python="""
from dataclasses import dataclass
@dataclass
class A: x:int
@dataclass
class B(A): y:int=2
class C(A):
    def __repr__(s): return 'mine'
class D:
    def __str__(s): return 'D!'
@dataclass
class E2(D): y:int=2
@dataclass(repr=False)
class F(B): z:int=1
print(B(1));print(C(1));print(E2());print(F(1))
""",
        poop="""
@dataclass
class A(Object):
    x: int


@dataclass
class B(A):
    y: int = 2


class C(A):
    def __repr__(self):
        return "mine"


class D(Object):
    def __str__(self):
        return "D!"


@dataclass
class E2(D):
    y: int = 2


@dataclass(repr=False)
class F(B):
    z: int = 1


B(1).print()
C(1).print()
E2().print()
F(1).print()
""",
    ),
    "an archive's and a wrapper's overrides (ADR 334)": Pair(
        python="""
import io
import tarfile
import textwrap
import zipfile


class Zip(zipfile.ZipFile):
    def open(self, name, mode="r", pwd=None, *, force_zip64=False):
        print("{} {}".format("opening", mode))
        return super().open(name, mode, pwd, force_zip64=force_zip64)


class Tar(tarfile.TarFile):
    def addfile(self, tarinfo, fileobj=None):
        print("{} {}".format("adding", tarinfo.name))
        super().addfile(tarinfo, fileobj)


z = Zip("a.zip", "w")
z.writestr("b.txt", "hi")
z.close()
z = Zip("a.zip")
print(z.read("b.txt"))
z.close()
with open("c.txt", "w") as f:
    f.write("c")
t = Tar.open("a.tar", "w")
print(type(t).__name__)
t.add("c.txt")
t.close()
for info in tarfile.open("a.tar"):
    print(info.name)


class Marked(textwrap.TextWrapper):
    def wrap(self, text):
        return ["> " + line for line in super().wrap(text)]


print(Marked(width=5).fill("one two"))
""",
        poop="""
class Zip(Zipfile.ZipFile):
    def open(self, name, mode="r", pwd=None, *, force_zip64=False):
        "opening {}".format(mode).print()
        return super().open(name, mode, pwd, force_zip64=force_zip64)


class Tar(Tarfile.TarFile):
    def addfile(self, tarinfo, fileobj=None):
        "adding {}".format(tarinfo.name).print()
        super().addfile(tarinfo, fileobj)


z = Zip("a.zip", "w")
z.writestr("b.txt", "hi")
z.close()
z = Zip("a.zip")
z.read("b.txt").print()
z.close()
Path("c.txt").write_text("c")
t = Tar.open("a.tar", "w")
t.class_name().print()
t.add("c.txt")
t.close()
Tarfile.open("a.tar").do(lambda info: info.name.print())


class Marked(Textwrap.TextWrapper):
    def wrap(self, text):
        return list(super().wrap(text).map(lambda line: "> " + line))


Marked(width=5).fill("one two").print()
""",
    ),
    "a parser's, a translation's and a matcher's overrides (ADR 334)": Pair(
        python="""
import configparser
import csv
import difflib
import gettext
import io


class Upper(configparser.ConfigParser):
    def optionxform(self, optionstr):
        return optionstr.upper()

    def get(self, section, option, **kwargs):
        print("{} {} {}".format("get", section, option))
        return super().get(section, option, **kwargs)


p = Upper()
p.read_string("[a]\\nx = 1\\n")
print("{} {}".format(p.getint("a", "x"), p["a"]["x"]))
p.update({"b": {"y": "2"}})
print("{} {}".format(p.sections(), p.options("b")))


class Shout(gettext.NullTranslations):
    def gettext(self, message):
        return message.upper()


plain = gettext.NullTranslations()
plain.add_fallback(Shout())
print(plain.gettext("hello"))


class Rows(csv.DictWriter):
    def writerow(self, rowdict):
        print("{} {}".format("row", rowdict))
        return super().writerow(rowdict)


out = io.StringIO()
w = Rows(out, ["a"])
w.writeheader()
w.writerows([{"a": 1}])
print(repr(out.getvalue()))


class Blocks(difflib.SequenceMatcher):
    def get_matching_blocks(self):
        print("blocks")
        return super().get_matching_blocks()


print(Blocks(None, "abcd", "bcde").ratio())
""",
        poop="""
class Upper(Configparser.ConfigParser):
    def optionxform(self, optionstr):
        return optionstr.upper()

    def get(self, section, option, **kwargs):
        "get {} {}".format(section, option).print()
        return super().get(section, option, **kwargs)


p = Upper()
p.read_string("[a]\\nx = 1\\n")
"{} {}".format(p.getint("a", "x"), p.at("a").at("x")).print()
p.update({"b": {"y": "2"}})
"{} {}".format(p.sections(), p.options("b")).print()


class Shout(Gettext.NullTranslations):
    def gettext(self, message):
        return message.upper()


plain = Gettext.NullTranslations()
plain.add_fallback(Shout())
plain.gettext("hello").print()


class Rows(Csv.DictWriter):
    def writerow(self, rowdict):
        "row {}".format(rowdict).print()
        return super().writerow(rowdict)


out = Io.StringIO()
w = Rows(out, ["a"])
w.writeheader()
w.writerows([{"a": 1}])
out.getvalue().repr().print()


class Blocks(Difflib.SequenceMatcher):
    def get_matching_blocks(self):
        "blocks".print()
        return super().get_matching_blocks()


Blocks(None, "abcd", "bcde").ratio().print()
""",
    ),
    "a message's, a policy's and a mailbox's overrides (ADR 334)": Pair(
        python="""
import email.message
import email.parser
import email.policy
import mailbox


class Tagged(email.message.EmailMessage):
    def get_content_maintype(self):
        return "text"

    def as_string(self, unixfrom=False, maxheaderlen=None, policy=None):
        print("as_string")
        return super().as_string(unixfrom, maxheaderlen, policy)


class Loud(email.policy.EmailPolicy):
    def header_store_parse(self, name, value):
        return super().header_store_parse(name, value.upper())


m = Tagged()
m["Subject"] = "hi"
m.set_content("body")
print(str(m).splitlines()[0])
print("{} {}".format(bytes(m).startswith(b"Subject: hi"), m.get_body() is m))
loud = email.message.EmailMessage(policy=Loud())
loud["Subject"] = "hi"
print(loud["Subject"])


class Box(mailbox.mbox):
    def get_message(self, key):
        print("{} {}".format("get", key))
        return super().get_message(key)

    def close(self):
        print("closing")
        super().close()


with Box("inbox") as box:
    kept = mailbox.mboxMessage(m)
    kept.set_from("ana Thu Jan  1 00:00:00 2026")
    box.add(kept)
    print("{} {} {}".format(box[0]["Subject"], box.get(9), len(list(box))))
""",
        poop="""
class Tagged(Email.message.EmailMessage):
    def get_content_maintype(self):
        return "text"

    def as_string(self, unixfrom=False, maxheaderlen=None, policy=None):
        "as_string".print()
        return super().as_string(unixfrom, maxheaderlen, policy)


class Loud(Email.policy.EmailPolicy):
    def header_store_parse(self, name, value):
        return super().header_store_parse(name, value.upper())


m = Tagged()
m.at_put("Subject", "hi")
m.set_content("body")
str(m).splitlines().at(0).print()
"{} {}".format(bytes(m).startswith(b"Subject: hi"), m.get_body().is_identical(m)).print()
loud = Email.message.EmailMessage(policy=Loud())
loud.at_put("Subject", "hi")
loud.at("Subject").print()


class Box(Mailbox.mbox):
    def get_message(self, key):
        "get {}".format(key).print()
        return super().get_message(key)

    def close(self):
        "closing".print()
        super().close()


class Reading:
    def read(self, box):
        kept = Mailbox.mboxMessage(m)
        kept.set_from("ana Thu Jan  1 00:00:00 2026")
        box.add(kept)
        "{} {} {}".format(
            box.at(0).at("Subject"), box.get(9), list(box).len()
        ).print()


With(lambda: Box("inbox")).do(lambda box: Reading().read(box))
""",
    ),
    "a queue's, a process's and a lock's overrides (ADR 334)": Pair(
        python="""
import queue
import sched
import subprocess
import tempfile
import threading
import timeit


class Jobs(queue.Queue):
    def put(self, item, block=True, timeout=None):
        print("{} {} {}".format("put", item, block))
        super().put(item, block, timeout)


Jobs().put_nowait("a")


class Agenda(sched.scheduler):
    def enterabs(self, time, priority, action, argument=(), kwargs={}):
        print("{} {}".format("at", time))
        return super().enterabs(time, priority, action, argument, kwargs)


agenda = Agenda(lambda: 10, lambda seconds: None)
print(agenda.enter(5, 1, print).time)


class Program(subprocess.Popen):
    def wait(self, timeout=None):
        print("waiting")
        return super().wait(timeout)


with Program(["true"]) as program:
    pass
print(program.returncode)


class Room(tempfile.TemporaryDirectory):
    def cleanup(self):
        print("cleaning")
        super().cleanup()


with Room() as name:
    print("in")


class Bell(threading.Condition):
    def wait(self, timeout=None):
        print("wait")
        return super().wait(timeout)

    def notify(self, n=1):
        print("{} {}".format("notify", n))
        super().notify(n)


bell = Bell()
with bell:
    bell.notify_all()
    print(bell.wait_for(lambda: False, 0.01))


class Gate(threading.Semaphore):
    def release(self, n=1):
        print("{} {}".format("release", n))
        super().release(n)


with Gate():
    print("through")


class Fixed(timeit.Timer):
    def timeit(self, number=1):
        return 0.5


print(sum(Fixed(lambda: None).repeat(2, 1)))
""",
        poop="""
class Jobs(Queue.Queue):
    def put(self, item, block=True, timeout=None):
        "put {} {}".format(item, block).print()
        super().put(item, block, timeout)


Jobs().put_nowait("a")


class Agenda(Sched.scheduler):
    def enterabs(self, time, priority, action, argument=(), kwargs={}):
        "at {}".format(time).print()
        return super().enterabs(time, priority, action, argument, kwargs)


agenda = Agenda(lambda: 10, lambda seconds: None)
agenda.enter(5, 1, lambda: None).time.print()


class Program(Subprocess.Popen):
    def wait(self, timeout=None):
        "waiting".print()
        return super().wait(timeout)


program = Program(["true"])
With(lambda: program).do(lambda _: None)
program.returncode.print()


class Room(Tempfile.TemporaryDirectory):
    def cleanup(self):
        "cleaning".print()
        super().cleanup()


With(lambda: Room()).do(lambda name: "in".print())


class Bell(Threading.Condition):
    def wait(self, timeout=None):
        "wait".print()
        return super().wait(timeout)

    def notify(self, n=1):
        "notify {}".format(n).print()
        super().notify(n)

    def ring(self):
        self.notify_all()
        self.wait_for(lambda: False, 0.01).print()


bell = Bell()
With(lambda: bell).do(lambda _: bell.ring())


class Gate(Threading.Semaphore):
    def release(self, n=1):
        "release {}".format(n).print()
        super().release(n)


With(lambda: Gate()).do(lambda _: "through".print())


class Fixed(Timeit.Timer):
    def timeit(self, number=1):
        return 0.5


Fixed(lambda: None).repeat(2, 1).sum().print()
""",
    ),
    "a collection's, a date's and a path's overrides (ADR 334)": Pair(
        python="""
import collections
import datetime
import graphlib
import ipaddress
import json
import pathlib
import pprint
import reprlib
import statistics
import uuid
import weakref


class Doubled(collections.Counter):
    def items(self):
        return [(key, count * 2) for key, count in super().items()]


print("{} {}".format(Doubled("aab").most_common(1), Doubled("ab")))


class Layers(collections.ChainMap):
    def items(self):
        return [("shown", 1)]


print(Layers({"a": 1}) == {"shown": 1})


class Kept(weakref.WeakSet):
    def add(self, item):
        print("add")
        super().add(item)


class Thing:
    pass


thing = Thing()
print(len(Kept([thing]) | [thing]))


class Curve(statistics.NormalDist):
    def inv_cdf(self, p):
        return p


print("{} {}".format(Curve(1, 2).quantiles(4), Curve(1, 2)))


class Order(graphlib.TopologicalSorter):
    def get_ready(self):
        ready = super().get_ready()
        print("{} {}".format("ready", ready))
        return ready


print(list(Order({"b": ["a"]}).static_order()))


class Day(datetime.date):
    def isoformat(self):
        return "day " + super().isoformat()

    def strftime(self, format):
        return "as " + super().strftime(format)


day = Day(2026, 1, 2)
print("{} {} {} {}".format(day, f"{day}", f"{day:%Y}", day.ctime()))


class Named(uuid.UUID):
    def __str__(self):
        return "named"


print("{} {}".format(Named(int=1).urn, repr(Named(int=1))))


class Net(ipaddress.IPv4Network):
    def subnets(self, prefixlen_diff=1, new_prefix=None):
        print("subnets")
        return super().subnets(prefixlen_diff, new_prefix)


print(list(Net("10.0.0.0/31").address_exclude(ipaddress.ip_network("10.0.0.0/32"))))


class Short(reprlib.Repr):
    def repr_Thing(self, obj, level):
        return "<thing>"

    def repr_str(self, obj, level):
        return super().repr_str(obj, level).upper()


print(Short().repr([thing, "a"]))


class Hexed(pprint.PrettyPrinter):
    def format(self, object, context, maxlevels, level):
        if isinstance(object, int):
            return hex(object), True, False
        return super().format(object, context, maxlevels, level)


Hexed().pprint([10, "a"])


class Nine(list):
    def __iter__(self):
        return iter([9])


print(json.dumps(Nine([1])))


class Noted(pathlib.Path):
    def open(self, mode="r", buffering=-1, encoding=None, errors=None, newline=None):
        print("{} {}".format("open", mode))
        return super().open(mode, buffering, encoding, errors, newline)

    def with_segments(self, *segments):
        print("made {}".format(" ".join(map(str, segments))))
        return super().with_segments(*segments)


note = Noted("note.txt")
note.write_text("hi")
print("{} {}".format(note.with_suffix(".md"), type(note.parent).__name__))
""",
        poop="""
class Doubled(Counter):
    def items(self):
        return super().items().map(lambda key, count: (key, count * 2))


"{} {}".format(Doubled("aab").most_common(1), Doubled("ab")).print()


class Layers(ChainMap):
    def items(self):
        return [("shown", 1)]


(Layers({"a": 1}) == {"shown": 1}).print()


class Kept(Weakref.WeakSet):
    def add(self, item):
        "add".print()
        super().add(item)


class Thing:
    pass


thing = Thing()
(Kept([thing]) | [thing]).len().print()


class Curve(Statistics.NormalDist):
    def inv_cdf(self, p):
        return p


"{} {}".format(Curve(1, 2).quantiles(4), Curve(1, 2)).print()


class Order(Graphlib.TopologicalSorter):
    def get_ready(self):
        ready = super().get_ready()
        "ready {}".format(ready).print()
        return ready


list(Order({"b": ["a"]}).static_order()).repr().print()


class Day(Date):
    def isoformat(self):
        return "day " + super().isoformat()

    def strftime(self, format):
        return "as " + super().strftime(format)


day = Day(2026, 1, 2)
"{} {} {} {}".format(day, f"{day}", f"{day:%Y}", day.ctime()).print()


class Named(Uuid.UUID):
    def __str__(self):
        return "named"


"{} {}".format(Named(int=1).urn, Named(int=1).repr()).print()


class Net(Ipaddress.IPv4Network):
    def subnets(self, prefixlen_diff=1, new_prefix=None):
        "subnets".print()
        return super().subnets(prefixlen_diff, new_prefix)


list(Net("10.0.0.0/31").address_exclude(Ipaddress.ip_network("10.0.0.0/32"))).repr().print()


class Short(Reprlib.Repr):
    def repr_Thing(self, obj, level):
        return "<thing>"

    def repr_str(self, obj, level):
        return super().repr_str(obj, level).upper()


Short().repr([thing, "a"]).print()


class Hexed(Pprint.PrettyPrinter):
    def format(self, value, context, maxlevels, level):
        plain = super().format(value, context, maxlevels, level)
        return value.is_instance(int).if_true_if_false(
            lambda: (value.hex(), True, False), lambda: plain
        )


Hexed().pprint([10, "a"])


class Nine(list):
    def __iter__(self):
        return [9].iter()


Json.dumps(Nine([1])).print()


class Noted(Path):
    def open(self, mode="r", buffering=-1, encoding=None, errors=None, newline=None):
        "open {}".format(mode).print()
        return super().open(mode, buffering, encoding, errors, newline)

    def with_segments(self, *segments):
        "made {}".format(" ".join(segments.map(str))).print()
        return super().with_segments(*segments)


note = Noted("note.txt")
note.write_text("hi")
"{} {}".format(note.with_suffix(".md"), note.parent.class_name()).print()
""",
    ),
    "cookies a jar keeps and sends back (ADR 365)": Pair(
        python="""
import base64, hashlib, http.server, threading
class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path.removeprefix("http://nowhere.example")
        if p == "/login":
            self.answer(200, [("Set-Cookie", "session=abc; Path=/; HttpOnly"), ("Set-Cookie", "theme=dark; Max-Age=3600"), ("Set-Cookie", "admin=1; Domain=elsewhere.example")], b"welcome")
        elif p == "/me":
            self.answer(200, [], (self.headers.get("Cookie") or "nobody").encode())
        elif p == "/move":
            self.answer(302, [("Location", "/me")], b"")
        elif p == "/loop":
            self.answer(302, [("Location", "/loop")], b"")
        elif p == "/agent":
            self.answer(200, [], (self.headers["User-Agent"] + " " + str(self.headers.get("X-Seen"))).encode())
        elif p == "/basic":
            ok = self.headers.get("Authorization") == "Basic " + base64.b64encode(b"ana:tea").decode()
            self.answer(200 if ok else 401, [] if ok else [("WWW-Authenticate", 'Basic realm="shop"')], b"in" if ok else b"")
        elif p == "/digest":
            ok = (self.headers.get("Authorization") or "").startswith('Digest username="ana", realm="shop", nonce="n1"')
            self.answer(200 if ok else 401, [] if ok else [("WWW-Authenticate", 'Digest realm="shop", nonce="n1", qop="auth"')], b"in" if ok else b"")
        else:
            self.answer(404, [], b"lost")
    def answer(self, code, headers, body):
        self.send_response(code)
        for name, value in headers:
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args):
        pass
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
base = "http://localhost.local:%d".replace("localhost.local", "127.0.0.1") % server.server_address[1]

import os, tempfile
from http.cookiejar import *
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener, urlopen
jar = CookieJar()
opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(jar))
print(opener.open(base + "/me").read(), len(jar))
print(opener.open(base + "/login").read(), len(jar))
print(opener.open(base + "/me").read())
print(opener.open(base + "/move").read())
print(sorted(c.name for c in jar), str(jar))
c = [c for c in jar if c.name == "session"][0]
print(c, c.value, c.domain, c.path, c.port, c.secure, c.expires, c.discard, c.version, c.is_expired())
print(c.has_nonstandard_attr("HttpOnly"), c.has_nonstandard_attr("x"), c.get_nonstandard_attr("x", "none"))
c.value = "changed"
print(opener.open(base + "/me").read())
request = Request(base + "/x")
jar.add_cookie_header(request)
print(request.get_header("Cookie"))
jar.clear_session_cookies()
print([c.name for c in jar], 1)
jar.clear("127.0.0.1", "/", "theme")
print(len(jar))
try:
    jar.clear("127.0.0.1", None, "theme")
except ValueError as e:
    print(e)
class Picky(DefaultCookiePolicy):
    def set_ok(self, cookie, request):
        print("set_ok", cookie.name, request.host == base[7:])
        return cookie.name != "theme" and super().set_ok(cookie, request)
picky = CookieJar(Picky(blocked_domains=["ads.example"]))
response = build_opener(ProxyHandler({})).open(base + "/login")
picky.extract_cookies(response, Request(base + "/login"))
print([c.name for c in picky], len(picky.make_cookies(response, Request(base + "/login"))))
p = DefaultCookiePolicy(allowed_domains=["a.example"], strict_ns_domain=DefaultCookiePolicy.DomainStrict)
print(p.allowed_domains(), p.is_not_allowed("b.example"), p.is_blocked("b.example"), p.blocked_domains(), p.strict_ns_domain, p.netscape, p.rfc2965)
class Never(CookiePolicy):
    netscape = True
    rfc2965 = False
    hide_cookie2 = False
    def set_ok(self, cookie, request):
        return False
    def return_ok(self, cookie, request):
        return False
none = CookieJar(policy=Never())
none.extract_cookies(response, Request(base + "/login"))
print(len(none), Never().domain_return_ok("a", Request(base)))
folder = tempfile.mkdtemp()
def cookie(name, value, **kw):
    args = dict(version=0, name=name, value=value, port=None, port_specified=False, domain="a.example", domain_specified=False, domain_initial_dot=False, path="/", path_specified=True, secure=True, expires=4000000000, discard=False, comment=None, comment_url=None, rest={"HttpOnly": None})
    args.update(kw)
    return Cookie(**args)
for kind in (LWPCookieJar, MozillaCookieJar):
    name = os.path.join(folder, kind.__name__)
    kept = kind(name)
    kept.set_cookie(cookie("a", "1"))
    kept.set_cookie(cookie("b", "2", expires=None, discard=True))
    kept.save()
    again = kind()
    again.load(name)
    print(again)
    kept.save(ignore_discard=True)
    again.revert(name, ignore_discard=True)
    print(len(again), open(name).read())
    open(name, "w").write("nothing")
    try:
        again.load(name)
    except LoadError as e:
        print(isinstance(e, OSError), str(e).replace(folder, ""))
    try:
        kind().save()
    except ValueError as e:
        print(e)
""",
        poop="""
class Page(Http.server.BaseHTTPRequestHandler):
    PAGES = {
        "/login": lambda page: page.answer(200, [("Set-Cookie", "session=abc; Path=/; HttpOnly"), ("Set-Cookie", "theme=dark; Max-Age=3600"), ("Set-Cookie", "admin=1; Domain=elsewhere.example")], b"welcome"),
        "/me": lambda page: page.answer(200, [], page.headers.get("Cookie", "nobody").encode()),
        "/move": lambda page: page.answer(302, [("Location", "/me")], b""),
        "/loop": lambda page: page.answer(302, [("Location", "/loop")], b""),
        "/agent": lambda page: page.answer(200, [], (page.headers.get("User-Agent") + " " + page.headers.get("X-Seen").format()).encode()),
        "/basic": lambda page: page.asks(page.headers.get("Authorization") == "Basic " + Base64.b64encode(b"ana:tea").decode(), 'Basic realm="shop"'),
        "/digest": lambda page: page.asks(page.headers.get("Authorization", "").startswith('Digest username="ana", realm="shop", nonce="n1"'), 'Digest realm="shop", nonce="n1", qop="auth"'),
    }
    def do_GET(self):
        self.PAGES.get(self.path.removeprefix("http://nowhere.example"), lambda page: page.answer(404, [], b"lost"))(self)
    def asks(self, ok, how):
        ok.if_true_if_false(
            lambda: self.answer(200, [], b"in"),
            lambda: self.answer(401, [("WWW-Authenticate", how)], b""),
        )
    def answer(self, code, headers, body):
        self.send_response(code)
        headers.do(lambda pair: self.send_header(pair.at(0), pair.at(1)))
        self.send_header("Content-Length", body.len().format())
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args):
        pass
server = Http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
Threading.Thread(target=lambda: server.serve_forever(0.01), daemon=True).start()
base = "http://127.0.0.1:" + server.server_address.at(1).format()

J = Http.cookiejar
R = Urllib.request
jar = J.CookieJar()
opener = R.build_opener(R.ProxyHandler({}), R.HTTPCookieProcessor(jar))
(opener.open(base + "/me").read(), jar.len()).print()
(opener.open(base + "/login").read(), jar.len()).print()
opener.open(base + "/me").read().print()
opener.open(base + "/move").read().print()
(jar.map(lambda c: c.name).sorted(), jar.format()).print()
c = jar.find(lambda c: c.name == "session")
(c, c.value, c.domain, c.path, c.port, c.secure, c.expires, c.discard, c.version, c.is_expired()).print()
(c.has_nonstandard_attr("HttpOnly"), c.has_nonstandard_attr("x"), c.get_nonstandard_attr("x", "none")).print()
c.value = "changed"
opener.open(base + "/me").read().print()
request = R.Request(base + "/x")
jar.add_cookie_header(request)
request.get_header("Cookie").print()
jar.clear_session_cookies()
(list(jar.map(lambda c: c.name)), 1).print()
jar.clear("127.0.0.1", "/", "theme")
jar.len().print()
Try(lambda: jar.clear("127.0.0.1", None, "theme")).except_(ValueError, lambda e: e.message().print()).run()
class Picky(J.DefaultCookiePolicy):
    def set_ok(self, cookie, request):
        ("set_ok", cookie.name, request.host == base.removeprefix("http://")).print()
        allowed = super().set_ok(cookie, request)
        return allowed.and_(lambda: cookie.name != "theme")
picky = J.CookieJar(Picky(blocked_domains=["ads.example"]))
response = R.build_opener(R.ProxyHandler({})).open(base + "/login")
picky.extract_cookies(response, R.Request(base + "/login"))
(list(picky.map(lambda c: c.name)), picky.make_cookies(response, R.Request(base + "/login")).len()).print()
D = J.DefaultCookiePolicy
p = D(allowed_domains=["a.example"], strict_ns_domain=D.DomainStrict)
(p.allowed_domains(), p.is_not_allowed("b.example"), p.is_blocked("b.example"), p.blocked_domains(), p.strict_ns_domain, p.netscape, p.rfc2965).print()
class Never(J.CookiePolicy):
    netscape = True
    rfc2965 = False
    hide_cookie2 = False
    def set_ok(self, cookie, request):
        return False
    def return_ok(self, cookie, request):
        return False
none = J.CookieJar(policy=Never())
none.extract_cookies(response, R.Request(base + "/login"))
(none.len(), Never().domain_return_ok("a", R.Request(base))).print()
folder = Tempfile.mkdtemp()
cookie = lambda name, value, expires=4000000000, discard=False: J.Cookie(version=0, name=name, value=value, port=None, port_specified=False, domain="a.example", domain_specified=False, domain_initial_dot=False, path="/", path_specified=True, secure=True, expires=expires, discard=discard, comment=None, comment_url=None, rest={"HttpOnly": None})
class Files:
    def run(self, kind):
        name = Os.path.join(folder, kind.name())
        kept = kind(name)
        kept.set_cookie(cookie("a", "1"))
        kept.set_cookie(cookie("b", "2", expires=None, discard=True))
        kept.save()
        again = kind()
        again.load(name)
        again.print()
        kept.save(ignore_discard=True)
        again.revert(name, ignore_discard=True)
        (again.len(), Path(name).read_text()).print()
        Path(name).write_text("nothing")
        Try(lambda: again.load(name)).except_(J.LoadError, lambda e: (e.is_instance(OSError), e.message().replace(folder, "")).print()).run()
        Try(lambda: kind().save()).except_(ValueError, lambda e: e.message().print()).run()
[J.LWPCookieJar, J.MozillaCookieJar].do(lambda kind: Files().run(kind))
""",
    ),
    "openers, their handlers and what a program overrides (ADR 364)": Pair(
        python="""
import base64, hashlib, http.server, threading
class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path.removeprefix("http://nowhere.example")
        if p == "/login":
            self.answer(200, [("Set-Cookie", "session=abc; Path=/; HttpOnly"), ("Set-Cookie", "theme=dark; Max-Age=3600"), ("Set-Cookie", "admin=1; Domain=elsewhere.example")], b"welcome")
        elif p == "/me":
            self.answer(200, [], (self.headers.get("Cookie") or "nobody").encode())
        elif p == "/move":
            self.answer(302, [("Location", "/me")], b"")
        elif p == "/loop":
            self.answer(302, [("Location", "/loop")], b"")
        elif p == "/agent":
            self.answer(200, [], (self.headers["User-Agent"] + " " + str(self.headers.get("X-Seen"))).encode())
        elif p == "/basic":
            ok = self.headers.get("Authorization") == "Basic " + base64.b64encode(b"ana:tea").decode()
            self.answer(200 if ok else 401, [] if ok else [("WWW-Authenticate", 'Basic realm="shop"')], b"in" if ok else b"")
        elif p == "/digest":
            ok = (self.headers.get("Authorization") or "").startswith('Digest username="ana", realm="shop", nonce="n1"')
            self.answer(200 if ok else 401, [] if ok else [("WWW-Authenticate", 'Digest realm="shop", nonce="n1", qop="auth"')], b"in" if ok else b"")
        else:
            self.answer(404, [], b"lost")
    def answer(self, code, headers, body):
        self.send_response(code)
        for name, value in headers:
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args):
        pass
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
base = "http://localhost.local:%d".replace("localhost.local", "127.0.0.1") % server.server_address[1]

import io
import urllib.request
from urllib.error import HTTPError, URLError
from urllib.request import *
direct = ProxyHandler({})
def refused(opener, url):
    try:
        print(opener.open(url).read())
    except HTTPError as e:
        print("HTTPError", e.code, e.reason.replace("\\n", " "), e.read())
    except URLError as e:
        print("URLError", e.reason)
opener = build_opener(direct)
opener.addheaders = [("User-agent", "tests")]
print(opener.open(base + "/agent").read(), opener.addheaders)
opener.addheaders.append(("X-Seen", "yes"))
print(opener.open(base + "/agent").read())
refused(opener, base + "/gone")
refused(opener, base + "/loop")
refused(opener, "foo:bar")
class Seen(BaseHandler):
    handler_order = 450
    def http_request(self, request):
        print("request", request.get_full_url() == base + request.selector, request.get_method())
        request.add_header("X-Seen", "2")
        return request
    def http_response(self, request, response):
        print("response", response.status, response.code, response.msg, response.headers["Content-Length"])
        return response
    def http_error_404(self, req, fp, code, msg, headers):
        print("missing", code, msg, fp.read(), self.parent is mine)
        return io.BytesIO(b"instead")
    def foo_open(self, req):
        print("foo", req.type, req.full_url)
        return io.BytesIO(b"foo!")
mine = build_opener(direct, Seen)
print(mine.open(base + "/agent", timeout=5).read().endswith(b" 2"))
print(mine.open(base + "/gone").read())
print(mine.open("foo:bar").read())
class Stay(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        print("redirect", code, msg, newurl == base + "/me", headers["Location"])
        return None
refused(build_opener(direct, Stay()), base + "/move")
class Few(HTTPRedirectHandler):
    max_repeats = 1
    inf_msg = "stop: "
    def http_error_302(self, *args):
        print("302")
        return super().http_error_302(*args)
refused(build_opener(direct, Few), base + "/loop")
names = [type(h).__name__ for h in build_opener(direct, Few).handlers]
print("Few" in names, "HTTPRedirectHandler" in names)
manager = HTTPPasswordMgr()
manager.add_password("shop", base, "ana", "tea")
print(manager.find_user_password("shop", base + "/basic"), manager.find_user_password("other", base), manager.reduce_uri("http://a.example/x"))
print(manager.is_suburi(("a", "/x"), ("a", "/x/y")))
refused(build_opener(direct), base + "/basic")
refused(build_opener(direct, HTTPBasicAuthHandler(manager)), base + "/basic")
refused(build_opener(direct, HTTPDigestAuthHandler(manager)), base + "/digest")
refused(build_opener(direct, HTTPBasicAuthHandler()), base + "/basic")
class Asked(HTTPPasswordMgrWithDefaultRealm):
    def find_user_password(self, realm, authuri):
        print("asked", realm)
        return super().find_user_password(realm, authuri)
asked = Asked()
asked.add_password(None, [base], "ana", "tea")
handler = HTTPBasicAuthHandler(asked)
print(handler.passwd is asked, handler.auth_header, handler.handler_order)
refused(build_opener(direct, handler), base + "/basic")
prior = HTTPPasswordMgrWithPriorAuth()
prior.add_password(None, base, "ana", "tea", is_authenticated=True)
print(prior.is_authenticated(base + "/basic"), prior.is_authenticated("http://b.example/"))
refused(build_opener(direct, HTTPBasicAuthHandler(prior)), base + "/basic")
class Proxy(ProxyHandler):
    def proxy_open(self, req, proxy, type):
        print("proxy", proxy, type)
        req.set_proxy(base[7:], "http")
through = build_opener(Proxy({"http": "http://proxy.example:1"}))
print(through.open("http://nowhere.example/me").read(), Proxy.handler_order)
install_opener(mine)
print(urlopen("foo:baz").read())
install_opener(None)
import http.client
class Slow(http.client.HTTPConnection):
    def putheader(self, header, *values):
        if header == "X-Seen":
            print(header, values)
        super().putheader(header, *values)
class Own(HTTPHandler):
    def http_open(self, req):
        return self.do_open(Slow, req)
print(build_opener(direct, Own).open(Request(base + "/agent", headers={"X-seen": "3"})).read()[-2:])
print(build_opener(direct).open("data:text/plain,hi").read(), sorted([HTTPErrorProcessor(), ProxyHandler({}), Seen()])[0].handler_order)
""",
        poop="""
class Page(Http.server.BaseHTTPRequestHandler):
    PAGES = {
        "/login": lambda page: page.answer(200, [("Set-Cookie", "session=abc; Path=/; HttpOnly"), ("Set-Cookie", "theme=dark; Max-Age=3600"), ("Set-Cookie", "admin=1; Domain=elsewhere.example")], b"welcome"),
        "/me": lambda page: page.answer(200, [], page.headers.get("Cookie", "nobody").encode()),
        "/move": lambda page: page.answer(302, [("Location", "/me")], b""),
        "/loop": lambda page: page.answer(302, [("Location", "/loop")], b""),
        "/agent": lambda page: page.answer(200, [], (page.headers.get("User-Agent") + " " + page.headers.get("X-Seen").format()).encode()),
        "/basic": lambda page: page.asks(page.headers.get("Authorization") == "Basic " + Base64.b64encode(b"ana:tea").decode(), 'Basic realm="shop"'),
        "/digest": lambda page: page.asks(page.headers.get("Authorization", "").startswith('Digest username="ana", realm="shop", nonce="n1"'), 'Digest realm="shop", nonce="n1", qop="auth"'),
    }
    def do_GET(self):
        self.PAGES.get(self.path.removeprefix("http://nowhere.example"), lambda page: page.answer(404, [], b"lost"))(self)
    def asks(self, ok, how):
        ok.if_true_if_false(
            lambda: self.answer(200, [], b"in"),
            lambda: self.answer(401, [("WWW-Authenticate", how)], b""),
        )
    def answer(self, code, headers, body):
        self.send_response(code)
        headers.do(lambda pair: self.send_header(pair.at(0), pair.at(1)))
        self.send_header("Content-Length", body.len().format())
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args):
        pass
server = Http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
Threading.Thread(target=lambda: server.serve_forever(0.01), daemon=True).start()
base = "http://127.0.0.1:" + server.server_address.at(1).format()

R = Urllib.request
E = Urllib.error
direct = R.ProxyHandler({})
refused = lambda opener, url: Try(lambda: opener.open(url).read().print()).except_(
    E.HTTPError, lambda e: ("HTTPError", e.code, e.reason.replace("\\n", " "), e.read()).print()
).except_(E.URLError, lambda e: ("URLError", e.reason).print()).run()
opener = R.build_opener(direct)
opener.addheaders = [("User-agent", "tests")]
(opener.open(base + "/agent").read(), opener.addheaders).print()
opener.addheaders.append(("X-Seen", "yes"))
opener.open(base + "/agent").read().print()
refused(opener, base + "/gone")
refused(opener, base + "/loop")
refused(opener, "foo:bar")
class Seen(R.BaseHandler):
    handler_order = 450
    def http_request(self, request):
        ("request", request.get_full_url() == base + request.selector, request.get_method()).print()
        request.add_header("X-Seen", "2")
        return request
    def http_response(self, request, response):
        ("response", response.status, response.code, response.msg, response.headers.at("Content-Length")).print()
        return response
    def http_error_404(self, req, fp, code, msg, headers):
        ("missing", code, msg, fp.read(), self.parent.is_identical(mine)).print()
        return Io.BytesIO(b"instead")
    def foo_open(self, req):
        ("foo", req.type, req.full_url).print()
        return Io.BytesIO(b"foo!")
mine = R.build_opener(direct, Seen)
mine.open(base + "/agent", timeout=5).read().endswith(b" 2").print()
mine.open(base + "/gone").read().print()
mine.open("foo:bar").read().print()
class Stay(R.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        ("redirect", code, msg, newurl == base + "/me", headers.at("Location")).print()
        return None
refused(R.build_opener(direct, Stay()), base + "/move")
class Few(R.HTTPRedirectHandler):
    max_repeats = 1
    inf_msg = "stop: "
    def http_error_302(self, *args):
        "302".print()
        return super().http_error_302(*args)
refused(R.build_opener(direct, Few), base + "/loop")
names = list(R.build_opener(direct, Few).handlers.map(lambda h: h.class_name()))
(names.includes("Few"), names.includes("HTTPRedirectHandler")).print()
manager = R.HTTPPasswordMgr()
manager.add_password("shop", base, "ana", "tea")
(manager.find_user_password("shop", base + "/basic"), manager.find_user_password("other", base), manager.reduce_uri("http://a.example/x")).print()
manager.is_suburi(("a", "/x"), ("a", "/x/y")).print()
refused(R.build_opener(direct), base + "/basic")
refused(R.build_opener(direct, R.HTTPBasicAuthHandler(manager)), base + "/basic")
refused(R.build_opener(direct, R.HTTPDigestAuthHandler(manager)), base + "/digest")
refused(R.build_opener(direct, R.HTTPBasicAuthHandler()), base + "/basic")
class Asked(R.HTTPPasswordMgrWithDefaultRealm):
    def find_user_password(self, realm, authuri):
        ("asked", realm).print()
        return super().find_user_password(realm, authuri)
asked = Asked()
asked.add_password(None, [base], "ana", "tea")
handler = R.HTTPBasicAuthHandler(asked)
(handler.passwd.is_identical(asked), handler.auth_header, handler.handler_order).print()
refused(R.build_opener(direct, handler), base + "/basic")
prior = R.HTTPPasswordMgrWithPriorAuth()
prior.add_password(None, base, "ana", "tea", is_authenticated=True)
(prior.is_authenticated(base + "/basic"), prior.is_authenticated("http://b.example/")).print()
refused(R.build_opener(direct, R.HTTPBasicAuthHandler(prior)), base + "/basic")
class Proxy(R.ProxyHandler):
    def proxy_open(self, req, proxy, type):
        ("proxy", proxy, type).print()
        req.set_proxy(base.removeprefix("http://"), "http")
through = R.build_opener(Proxy({"http": "http://proxy.example:1"}))
(through.open("http://nowhere.example/me").read(), Proxy.handler_order).print()
R.install_opener(mine)
R.urlopen("foo:baz").read().print()
R.install_opener(None)
class Slow(Http.client.HTTPConnection):
    def putheader(self, header, *values):
        (header == "X-Seen").if_true(lambda: (header, values).print())
        super().putheader(header, *values)
class Own(R.HTTPHandler):
    def http_open(self, req):
        return self.do_open(Slow, req)
R.build_opener(direct, Own).open(R.Request(base + "/agent", headers={"X-seen": "3"})).read().slice(-2, None).print()
(R.build_opener(direct).open("data:text/plain,hi").read(), [R.HTTPErrorProcessor(), R.ProxyHandler({}), Seen()].sorted().at(0).handler_order).print()
""",
    ),
    "a server's, a cookie's and a test's overrides (ADR 334)": Pair(
        python="""
import http.cookies
import http.server
import logging
import random
import socketserver
import threading
import unittest
import urllib.request


class Greeting(socketserver.TCPServer):
    def verify_request(self, request, client_address):
        print("verify")
        return True

    def service_actions(self):
        pass

    def shutdown_request(self, request):
        print("shutdown")
        super().shutdown_request(request)


class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("X-Page", "1")
        self.end_headers()
        self.wfile.write(b"page")

    def send_header(self, keyword, value):
        if keyword == "X-Page":
            print("{} {}".format("header", value))
        super().send_header(keyword, value)

    def version_string(self):
        return "mine"

    def log_message(self, format, *args):
        print("{} {}".format("log", args[1]))


server = Greeting(("127.0.0.1", 0), Page)
worker = threading.Thread(target=server.handle_request)
worker.start()
with urllib.request.urlopen(f"http://127.0.0.1:{server.server_address[1]}/") as page:
    body = page.read()
    name = page.headers["Server"]
worker.join()
server.server_close()
print("{} {}".format(body, name))


class Jar(http.cookies.SimpleCookie):
    def value_encode(self, val):
        return val, "<" + val + ">"


jar = Jar()
jar["a"] = "b"
print(jar.output())


class Counted(logging.Handler):
    def emit(self, record):
        print("{} {}".format("emit", self.format(record)))

    def format(self, record):
        return "formatted " + super().format(record)


log = logging.getLogger("poop.parity")
log.propagate = False
log.addHandler(Counted())
log.warning("careful")


class Dice(random.Random):
    def random(self):
        return 0.25


print("{} {}".format(Dice().uniform(0, 4), Dice().choice("abcd")))


class Kept(unittest.TestCase):
    def shortDescription(self):
        return "described"

    def assertEqual(self, first, second, msg=None):
        print("{} {} {}".format("equal?", first, second))
        super().assertEqual(first, second, msg)

    def runTest(self):
        self.assertEqual(1, 1)


Kept().runTest()
print(Kept().shortDescription())
""",
        poop="""
class Greeting(Socketserver.TCPServer):
    def verify_request(self, request, client_address):
        "verify".print()
        return True

    def service_actions(self):
        pass

    def shutdown_request(self, request):
        "shutdown".print()
        super().shutdown_request(request)


class Page(Http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("X-Page", "1")
        self.end_headers()
        self.wfile.write(b"page")

    def send_header(self, keyword, value):
        (keyword == "X-Page").if_true(lambda: "header {}".format(value).print())
        super().send_header(keyword, value)

    def version_string(self):
        return "mine"

    def log_message(self, format, *args):
        "log {}".format(args.at(1)).print()


server = Greeting(("127.0.0.1", 0), Page)
worker = Threading.Thread(target=server.handle_request)
worker.start()
With(
    lambda: Urllib.request.urlopen(
        "http://127.0.0.1:{}/".format(server.server_address.at(1))
    )
).do(lambda page: "{} {}".format(page.read(), page.headers.at("Server")).print())
worker.join()
server.server_close()


class Jar(Http.cookies.SimpleCookie):
    def value_encode(self, val):
        return (val, "<" + val + ">")


jar = Jar()
jar.at_put("a", "b")
jar.output().print()


class Counted(Logging.Handler):
    def emit(self, record):
        "emit {}".format(self.format(record)).print()

    def format(self, record):
        return "formatted " + super().format(record)


log = Logging.getLogger("poop.parity")
log.propagate = False
log.addHandler(Counted())
log.warning("careful")


class Dice(Random.Random):
    def random(self):
        return 0.25


"{} {}".format(Dice().uniform(0, 4), Dice().choice("abcd")).print()


class Kept(Unittest.TestCase):
    def shortDescription(self):
        return "described"

    def assertEqual(self, first, second, msg=None):
        "equal? {} {}".format(first, second).print()
        super().assertEqual(first, second, msg)

    def runTest(self):
        self.assertEqual(1, 1)


Kept().runTest()
Kept().shortDescription().print()
""",
    ),
    "a coroutine lock's and a formatter's overrides (ADR 334)": Pair(
        python="""
import asyncio
import contextlib
import string


class Line(asyncio.Queue):
    def put_nowait(self, item):
        print("{} {}".format("put", item))
        super().put_nowait(item)


class Door(asyncio.Lock):
    async def acquire(self):
        print("acquire")
        return await super().acquire()

    def release(self):
        print("release")
        super().release()


async def main():
    line = Line()
    await line.put(1)
    async with Door():
        print("{} {}".format("inside", line.qsize()))


asyncio.run(main())


class Stack(contextlib.ExitStack):
    pass


print(type(Stack().pop_all()).__name__)


class Upper(string.Formatter):
    def format_field(self, value, format_spec):
        return super().format_field(value, format_spec).upper()


print(Upper().format("{} {:>3}", "a", "b"))
""",
        poop="""
class Line(Async.Queue):
    def put_nowait(self, item):
        "put {}".format(item).print()
        super().put_nowait(item)


class Door(Async.Lock):
    async def acquire(self):
        "acquire".print()
        return super().acquire().await_()

    def release(self):
        "release".print()
        super().release()


class Program:
    async def enter(self, line):
        "inside {}".format(line.qsize()).print()

    async def main(self):
        line = Line()
        line.put(1).await_()
        AsyncWith(lambda: Door()).do(lambda _: self.enter(line)).await_()


Async.run(Program().main())


class Stack(Contextlib.ExitStack):
    pass


Stack().pop_all().class_name().print()


class Upper(String.Formatter):
    def format_field(self, value, format_spec):
        return super().format_field(value, format_spec).upper()


Upper().format("{} {:>3}", "a", "b").print()
""",
    ),
    "the messages an override can send to super (ADR 334)": Pair(
        python="""
import cmd
import configparser
import email.message
import email.policy
import http.cookies
import io
import logging
import tarfile
import unittest
import xmlrpc.client
import zipfile

c = configparser.ConfigParser()
c.read_string("[a]\\nx = 1\\ny = 2\\n")
print("{} {} {}".format(c["a"].pop("x"), c["a"].popitem(), c["a"].setdefault("z", "3")))
print("{} {} {} {}".format(c.pop("a").name, c.sections(), c.default_section, c == configparser.ConfigParser()))

jar = http.cookies.SimpleCookie("a=1; b=2")
m = jar.pop("a")
print("{} {} {} {}".format(m.value, m.setdefault("path", "/"), m.setdefault("path", "/x"), len(jar)))
jar.clear()
print("{} {}".format(len(jar), jar.pop("a", None)))


class Quiet(tarfile.TarFile):
    errorlevel = 0


with Quiet("a.tar", "w") as t:
    info = tarfile.TarInfo("b")
    info.pax_headers = {"comment": "hi"}
    t.addfile(info, io.BytesIO(b""))
    print("{} {} {} {} {}".format(t.mode, t.errorlevel, t.debug, t.dereference, t.pax_headers))
with tarfile.open("a.tar") as t:
    print("{} {}".format(t.getmember("b").pax_headers, t.mode))
print(tarfile.TarInfo.frombuf(info.tobuf(tarfile.USTAR_FORMAT), "utf-8", "strict").name)
print(zipfile.ZipFile("a.zip", "w").mode)

one = xmlrpc.client.DateTime("20260101T10:00:00")
print("{} {} {}".format(one < "20260102T10:00:00", one == "20260101T10:00:00", one > xmlrpc.client.DateTime("20250101T10:00:00")))

shell = cmd.Cmd(stdin=io.StringIO("EOF\\n"), stdout=io.StringIO())
shell.cmdqueue = ["help"]
print("{} {}".format(shell.cmdqueue, shell.completenames("he")))


class Loud(logging.Logger):
    def callHandlers(self, record):
        print("{} {}".format("calling", record.getMessage()))

    def isEnabledFor(self, level):
        return True


Loud("loud").debug("quiet %s", 1)


class Broken(Exception):
    pass


class Checks(unittest.TestCase):
    failureException = Broken

    def test_one(self):
        "One is one."
        self.assertTrue(False)


case = Checks("test_one")
print("{} {}".format(case.countTestCases(), case.shortDescription()))
try:
    case.test_one()
except Broken as e:
    print("{} {}".format("Broken", e))

p = email.policy.default
print("{} {}".format(p.header_max_count("To"), p.header_store_parse("To", "a@b.c")))
""",
        poop="""
c = Configparser.ConfigParser()
c.read_string("[a]\\nx = 1\\ny = 2\\n")
a = c.at("a")
"{} {} {}".format(a.pop("x"), a.popitem(), a.setdefault("z", "3")).print()
"{} {} {} {}".format(
    c.pop("a").name, c.sections(), c.default_section, c == Configparser.ConfigParser()
).print()

jar = Http.cookies.SimpleCookie("a=1; b=2")
m = jar.pop("a")
"{} {} {} {}".format(
    m.value, m.setdefault("path", "/"), m.setdefault("path", "/x"), jar.len()
).print()
jar.clear()
"{} {}".format(jar.len(), jar.pop("a", None)).print()


class Quiet(Tarfile.TarFile):
    errorlevel = 0


info = Tarfile.TarInfo("b")
info.pax_headers = {"comment": "hi"}
t = Quiet("a.tar", "w")
t.addfile(info, Io.BytesIO(b""))
"{} {} {} {} {}".format(
    t.mode, t.errorlevel, t.debug, t.dereference, t.pax_headers
).print()
t.close()
t = Tarfile.open("a.tar")
"{} {}".format(t.getmember("b").pax_headers, t.mode).print()
t.close()
Tarfile.TarInfo.frombuf(
    info.tobuf(Tarfile.USTAR_FORMAT), "utf-8", "strict"
).name.print()
Zipfile.ZipFile("a.zip", "w").mode.print()

one = Xmlrpc.client.DateTime("20260101T10:00:00")
"{} {} {}".format(
    one < "20260102T10:00:00",
    one == "20260101T10:00:00",
    one > Xmlrpc.client.DateTime("20250101T10:00:00"),
).print()

shell = Cmd.Cmd(stdin=Io.StringIO("EOF\\n"), stdout=Io.StringIO())
shell.cmdqueue = ["help"]
"{} {}".format(shell.cmdqueue, shell.completenames("he")).print()


class Loud(Logging.Logger):
    def callHandlers(self, record):
        "calling {}".format(record.getMessage()).print()

    def isEnabledFor(self, level):
        return True


Loud("loud").debug("quiet %s", 1)


class Broken(Exception):
    pass


class Checks(Unittest.TestCase):
    failureException = Broken

    def test_one(self):
        "One is one."
        self.assertTrue(False)


case = Checks("test_one")
"{} {}".format(case.countTestCases(), case.shortDescription()).print()
Try(lambda: case.test_one()).except_(
    Broken, lambda e: "Broken {}".format(e.args.at(0)).print()
).run()

p = Email.policy.default
"{} {}".format(p.header_max_count("To"), p.header_store_parse("To", "a@b.c")).print()
""",
    ),
    "a number's own text in a template": Pair(
        python="""
import decimal
import fractions


class D(decimal.Decimal):
    def __str__(self):
        return "D!"


class F(fractions.Fraction):
    def __str__(self):
        return "F!"


class I(int):
    def __str__(self):
        return "I!"


d, f, i = D("1.5"), F(1, 2), I(3)
print(f"{d} {f} {i}")
print(f"{d!s} {f!s} {i!s}")
print(f"{d:.2f} {f:.2f} {i:02}")
print("%s %s %s" % (d, f, i))
print(format(d))
print(format(f, ""))
print(format(i))
""",
        poop="""
class D(Decimal):
    def __str__(self):
        return "D!"


class F(Fraction):
    def __str__(self):
        return "F!"


class I(int):
    def __str__(self):
        return "I!"


d = D("1.5")
f = F(1, 2)
i = I(3)
f"{d} {f} {i}".print()
f"{d!s} {f!s} {i!s}".print()
f"{d:.2f} {f:.2f} {i:02}".print()
("%s %s %s" % (d, f, i)).print()
d.format().print()
f.format("").print()
i.format().print()
""",
    ),
    "a matcher over a text and a list": Pair(
        python="""
import difflib

m = difflib.SequenceMatcher(None, "abc", ["a", "b"])
print(m.ratio())
m.set_seq1(["b", "c"])
print(m.get_opcodes()[0][0])
m.set_seq2("bc")
print(m.ratio())
m.set_seq1("bc")
print(m.ratio())
print(difflib.SequenceMatcher(lambda c: c == " ", ["a", " "], "a b").bjunk)
print(difflib.get_close_matches("ab", [["a", "b"], "abc", ("x",)]))
print(difflib.get_close_matches("ab", ["ab", "abc", "x"]))
""",
        poop="""
m = Difflib.SequenceMatcher(None, "abc", ["a", "b"])
m.ratio().print()
m.set_seq1(["b", "c"])
m.get_opcodes().at(0).at(0).print()
m.set_seq2("bc")
m.ratio().print()
m.set_seq1("bc")
m.ratio().print()
Difflib.SequenceMatcher(lambda c: c == " ", ["a", " "], "a b").bjunk.print()
Difflib.get_close_matches("ab", [["a", "b"], "abc", ("x",)]).repr().print()
Difflib.get_close_matches("ab", ["ab", "abc", "x"]).repr().print()
""",
    ),
    "an array and a list that holds itself, shortened": Pair(
        python="""
import array
import reprlib

print(reprlib.repr(array.array("i", range(9))))
print(reprlib.Repr(maxarray=2).repr([array.array("i", [1, 2, 3])]))


class Bare(reprlib.Repr):
    def repr_array(self, x, level):
        return "array of {}".format(len(x))


print(Bare().repr([array.array("d")]))


class Own(reprlib.Repr):
    def repr1(self, x, level):
        return super().repr1(x, level)


xs = [1]
xs.append(xs)
print(Own().repr(xs))
""",
        poop="""
Reprlib.repr(Array("i", range(9))).print()
Reprlib.Repr(maxarray=2).repr([Array("i", [1, 2, 3])]).print()


class Bare(Reprlib.Repr):
    def repr_array(self, x, level):
        return "array of {}".format(x.len())


Bare().repr([Array("d")]).print()


class Own(Reprlib.Repr):
    def repr1(self, x, level):
        return super().repr1(x, level)


xs = [1]
xs.append(xs)
Own().repr(xs).print()
""",
    ),
    "a group of tasks and a pool of processes stopped": Pair(
        python="""
import asyncio
import concurrent.futures
import multiprocessing
import signal
import time


class Main:
    async def step(self):
        await asyncio.sleep(0)
        print("never")

    async def main(self):
        async with asyncio.TaskGroup() as group:
            task = group.create_task(asyncio.sleep(30))
            group.cancel()
            await self.step()
        print(task.cancelled())
        idle = asyncio.TaskGroup()
        idle.cancel()
        async with idle:
            await self.step()
        print("left")


asyncio.run(Main().main())

if __name__ == "__main__":
    context = multiprocessing.get_context("fork")
    process = context.Process(target=time.sleep, args=(30,))
    process.start()
    process.kill()
    process.join()
    print(process.exitcode)
    pool = concurrent.futures.ProcessPoolExecutor(1, mp_context=context)
    call = pool.submit(time.sleep, 30)
    time.sleep(0.3)
    pool.kill_workers()
    print(type(call.exception()).__name__)
    try:
        pool.submit(time.sleep, 1)
    except RuntimeError as e:
        print("refused")
    idle = concurrent.futures.ProcessPoolExecutor(1, mp_context=context)
    idle.terminate_workers()
    idle.shutdown()
    print("done")
""",
        poop="""
class Main:
    async def step(self):
        Async.sleep(0).await_()
        "never".print()

    async def main(self):
        holder = []
        AsyncWith(lambda: Async.TaskGroup()).do(
            lambda group: self.cancelled(group, holder)
        ).await_()
        holder.at(0).cancelled().print()
        idle = Async.TaskGroup()
        idle.cancel()
        AsyncWith(lambda: idle).do(lambda _: self.step()).await_()
        "left".print()

    async def cancelled(self, group, holder):
        holder.append(group.create_task(Async.sleep(30)))
        group.cancel()
        self.step().await_()


Async.run(Main().main())

context = Multiprocessing.get_context("fork")
process = context.Process(target=Time.sleep, args=(30,))
process.start()
process.kill()
process.join()
process.exitcode.print()
pool = Concurrent.futures.ProcessPoolExecutor(1, mp_context=context)
call = pool.submit(Time.sleep, 30)
Time.sleep(0.3)
pool.kill_workers()
call.exception().class_name().print()
Try(lambda: pool.submit(Time.sleep, 1)).except_(
    RuntimeError, lambda e: "refused".print()
).run()
idle = Concurrent.futures.ProcessPoolExecutor(1, mp_context=context)
idle.terminate_workers()
idle.shutdown()
"done".print()
""",
    ),
    "a change to a list or a dict an object answers (ADR 338)": Pair(
        python="""
import urllib.request, io, logging, argparse, csv, tarfile, email
q = urllib.request.Request("http://localhost/")
q.headers["Authorization"] = "Bearer x"
print("Request.headers:", q.has_header("Authorization"))
s = io.StringIO()
log = logging.getLogger("app")
log.propagate = False
log.addHandler(logging.StreamHandler(s))
log.handlers.clear()
log.addHandler(logging.NullHandler())
log.warning("oi")
print("handlers.clear():", s.getvalue())
p = argparse.ArgumentParser(prog="p")
p.add_argument("files", nargs="*")
args = p.parse_args(["a", "b"])
args.files.append("c")
args.files.remove("a")
print("args.files:", args.files)
out = io.StringIO()
w = csv.DictWriter(out, ["a"], extrasaction="ignore")
w.fieldnames.append("b")
w.writerow({"a": 1, "b": 2})
print("DictWriter.fieldnames:", out.getvalue())
t = tarfile.TarInfo("a")
t.pax_headers["comment"] = "c"
print("pax_headers:", t.pax_headers)
m = email.message_from_string("Content-Type: multipart/mixed; boundary=X\\n\\n--X\\n\\nhi\\n--X--\\n")
m.get_payload().append(email.message_from_string("a: b\\n\\nyo"))
print("get_payload().append:", len(m.get_payload()))
a = p.add_argument("--n", choices=["x"])
a.choices.append("y")
print("Action.choices:", a.choices)
""",
        poop="""
q = Urllib.request.Request("http://localhost/")
q.headers.at_put("Authorization", "Bearer x")
("Request.headers:", q.has_header("Authorization")).print()
s = Io.StringIO()
log = Logging.getLogger("app")
log.propagate = False
log.addHandler(Logging.StreamHandler(s))
log.handlers.clear()
log.addHandler(Logging.NullHandler())
log.warning("oi")
("handlers.clear():", s.getvalue()).print()
p = Argparse.ArgumentParser(prog="p")
p.add_argument("files", nargs="*")
args = p.parse_args(["a", "b"])
args.files.append("c")
args.files.remove("a")
("args.files:", args.files).print()
out = Io.StringIO()
w = Csv.DictWriter(out, ["a"], extrasaction="ignore")
w.fieldnames.append("b")
w.writerow({"a": 1, "b": 2})
("DictWriter.fieldnames:", out.getvalue()).print()
t = Tarfile.TarInfo("a")
t.pax_headers.at_put("comment", "c")
("pax_headers:", t.pax_headers).print()
m = Email.message_from_string("Content-Type: multipart/mixed; boundary=X\\n\\n--X\\n\\nhi\\n--X--\\n")
m.get_payload().append(Email.message_from_string("a: b\\n\\nyo"))
("get_payload().append:", m.get_payload().len()).print()
a = p.add_argument("--n", choices=["x"])
a.choices.append("y")
("Action.choices:", a.choices).print()
""",
    ),
    "logging's settings in a class body (ADR 339)": Pair(
        python="""
import io
import logging
class H(logging.StreamHandler):
    terminator = ""
class F(logging.Formatter):
    default_time_format = "%Y"
    default_msec_format = None
s = io.StringIO()
h = H(s)
h.setFormatter(F("%(asctime)s %(message)s;"))
h.handle(logging.makeLogRecord({"msg": "a", "created": 0}))
h.handle(logging.makeLogRecord({"msg": "b", "created": 0}))
print(repr(s.getvalue()))
""",
        poop="""
class H(Logging.StreamHandler):
    terminator = ""
class F(Logging.Formatter):
    default_time_format = "%Y"
    default_msec_format = None
s = Io.StringIO()
h = H(s)
h.setFormatter(F("%(asctime)s %(message)s;"))
h.handle(Logging.makeLogRecord({"msg": "a", "created": 0}))
h.handle(Logging.makeLogRecord({"msg": "b", "created": 0}))
s.getvalue().repr().print()
""",
    ),
    "a log record's own attributes (ADR 339)": Pair(
        python="""
import io
import logging
class Context(logging.Filter):
    def filter(self, record):
        record.ip = "10.0.0.1"
        return True
s = io.StringIO()
log = logging.getLogger("app")
log.propagate = False
h = logging.StreamHandler(s)
h.setFormatter(logging.Formatter("%(ip)s %(message)s"))
log.addHandler(h)
log.addFilter(Context())
log.warning("oi")
print(s.getvalue())
r = logging.makeLogRecord({"msg": "m"})
r.exc_info = None
print("exc_info:", "ok")
r.user = "ana"
print(r.user, r.exc_info, hasattr(r, "user"))
del r.user
print(hasattr(r, "user"))
""",
        poop="""
class Context(Logging.Filter):
    def filter(self, record):
        record.ip = "10.0.0.1"
        return True
s = Io.StringIO()
log = Logging.getLogger("app")
log.propagate = False
h = Logging.StreamHandler(s)
h.setFormatter(Logging.Formatter("%(ip)s %(message)s"))
log.addHandler(h)
log.addFilter(Context())
log.warning("oi")
s.getvalue().print()
r = Logging.makeLogRecord({"msg": "m"})
r.exc_info = None
("exc_info:", "ok").print()
r.user = "ana"
(r.user, r.exc_info, r.has_attr("user")).print()
r.del_attr("user")
r.has_attr("user").print()
""",
    ),
    "buffers filled and read through the system (ADR 340)": Pair(
        python="""
import array
import mmap
import os
import socket

a = array.array("b", [72, 105])
read, write = os.pipe()
print(os.writev(write, [a, b"x", memoryview(b"y")]))
b = array.array("b", [0, 0])
c = bytearray(2)
print(os.readv(read, [b, c]))
print(b, c)
one, other = socket.socketpair()
print(one.sendmsg([b"a", a]), other.recv_into(b), b)
print(one.send(bytearray(b"hi")), other.recv(5))
print(bytes(array.array("i", [1, 256])))
m = mmap.mmap(-1, 3)
m.write(b"abc")
print(list(m), bytes(m))
view = memoryview(array.array("d", [1.5, 2.5]))
print(view[0], view.tolist())
""",
        poop="""
a = Array("b", [72, 105])
pipe = Os.pipe()
Os.writev(pipe.at(1), [a, b"x", memoryview(b"y")]).print()
b = Array("b", [0, 0])
c = bytearray(2)
Os.readv(pipe.at(0), [b, c]).print()
(b, c).print()
pair = Socket.socketpair()
(pair.at(0).sendmsg([b"a", a]), pair.at(1).recv_into(b), b).print()
(pair.at(0).send(bytearray(b"hi")), pair.at(1).recv(5)).print()
bytes(Array("i", [1, 256])).print()
m = Mmap.mmap(-1, 3)
m.write(b"abc")
(list(m), bytes(m)).print()
view = memoryview(Array("d", [1.5, 2.5]))
(view.at(0), view.tolist()).print()
""",
    ),
    "copies of an enumerate and of a zip (ADR 335)": Pair(
        python="""
import copy

rows = ["a", "b", "c", "d"]
e = enumerate(rows, 5)
next(e)
f = copy.copy(e)
print(next(f), next(e), list(f), list(e))
z = zip(rows, iter(rows))
next(z)
y = copy.copy(z)
print(next(y), next(z), list(z), list(y))
deep = copy.deepcopy(enumerate([[1], [2]]))
print(next(deep), list(copy.deepcopy(zip([1, 2], [3, 4]))))
""",
        poop="""
rows = ["a", "b", "c", "d"]
e = rows.enumerate(5)
e.next()
f = Copy.copy(e)
(f.next(), e.next(), list(f), list(e)).print()
z = rows.zip(rows.iter())
z.next()
y = Copy.copy(z)
(y.next(), z.next(), list(z), list(y)).print()
deep = Copy.deepcopy([[1], [2]].enumerate())
(deep.next(), list(Copy.deepcopy([1, 2].zip([3, 4])))).print()
""",
    ),
    "a managed list sorted by a class of Python's (ADR 250)": Pair(
        python="""
import copy
import multiprocessing
import operator

m = multiprocessing.get_context("fork").Manager()
shared = m.list([10, 9, 1])
print(list(map(str, shared)), max(shared, key=str))
shared.sort(key=str)
print(list(shared))
shared.sort(key=operator.neg)
print(list(shared))
alone = copy.deepcopy(shared)
alone.append(5)
copy.copy(shared).append(7)
print(alone, list(shared), copy.deepcopy([shared])[0])
m.shutdown()
""",
        poop="""
m = Multiprocessing.Manager()
shared = m.list([10, 9, 1])
(list(shared.map(str)), shared.max(key=str)).print()
shared.sort(key=str)
list(shared).print()
shared.sort(key=Operator.neg)
list(shared).print()
alone = Copy.deepcopy(shared)
alone.append(5)
Copy.copy(shared).append(7)
(alone, list(shared), Copy.deepcopy([shared]).at(0)).print()
m.shutdown()
""",
    ),
    "what a subclass, a row and a context answer (ADR 340)": Pair(
        python="""
import contextvars
import sqlite3
from collections import Counter, OrderedDict

class Whole(int):
    pass

class Ratio(float):
    pass

class Frozen(frozenset):
    pass

n = Whole(3)
print(type(n.real).__name__, type(n.numerator).__name__, type(n.conjugate()).__name__)
print(type(Ratio(1.5).real).__name__, type(Frozen([1]).copy()).__name__)
print(Counter("a") | {"b": 1}, type(Counter("a") | OrderedDict(b=1)).__name__)
print(Counter("a") | Counter("ab"))
db = sqlite3.connect(":memory:")
db.row_factory = sqlite3.Row
row = db.execute("select 1 as a").fetchone()
try:
    row["zz"]
except IndexError:
    print("no column")
v = contextvars.ContextVar("v")
v.set(1)
held = contextvars.copy_context()
print([each.name for each in held], len(held))
""",
        poop="""
class Whole(int):
    pass

class Ratio(float):
    pass

class Frozen(frozenset):
    pass

n = Whole(3)
(n.real.class_().name(), n.numerator.class_().name(), n.conjugate().class_().name()).print()
(Ratio(1.5).real.class_().name(), Frozen([1]).copy().class_().name()).print()
(Counter("a") | {"b": 1}, (Counter("a") | OrderedDict(b=1)).class_().name()).print()
(Counter("a") | Counter("ab")).print()
db = Sqlite3.connect(":memory:")
db.row_factory = Sqlite3.Row
row = db.execute("select 1 as a").fetchone()
Try(lambda: row.at("zz")).except_(IndexError, lambda e: "no column".print()).run()
v = Contextvars.ContextVar("v")
v.set(1)
held = Contextvars.copy_context()
(list(held.map(lambda each: each.name)), held.len()).print()
""",
    ),
    "a cookie is given any value": Pair(
        python="""
from http.cookies import BaseCookie, SimpleCookie

jar = SimpleCookie()
jar["n"] = 7
jar["n"]["max-age"] = 60
jar["f"] = 1.5
jar["b"] = True
jar["l"] = [1, "a"]
print(jar.output())
print(repr(jar["n"].value))
plain = BaseCookie()
plain["n"] = 7
print(plain.output())
""",
        poop="""
jar = Http.cookies.SimpleCookie()
jar.at_put("n", 7)
jar.at("n").at_put("max-age", 60)
jar.at_put("f", 1.5)
jar.at_put("b", True)
jar.at_put("l", [1, "a"])
jar.output().print()
jar.at("n").value.repr().print()
plain = Http.cookies.BaseCookie()
plain.at_put("n", 7)
plain.output().print()
""",
    ),
    "a tuple whose list holds it is pickled": Pair(
        python="""
import pickle

xs = []
pair = (xs, 1)
xs.append(pair)
back = pickle.loads(pickle.dumps(pair))
print(back[0][0] is back)
print(back)
twice = pickle.loads(pickle.dumps([pair, pair]))
print(twice[0] is twice[1])
""",
        poop="""
xs = []
pair = (xs, 1)
xs.append(pair)
back = Pickle.loads(Pickle.dumps(pair))
back.at(0).at(0).is_identical(back).print()
back.repr().print()
twice = Pickle.loads(Pickle.dumps([pair, pair]))
twice.at(0).is_identical(twice.at(1)).print()
""",
    ),
    "an enum and a flag are walked": Pair(
        python="""
from enum import Enum, Flag, StrEnum
from functools import reduce

class Color(Enum):
    RED = 3
    GREEN = 1
    CRIMSON = 3
    find = 2

class Size(StrEnum):
    S = "s"
    L = "l"

class Perm(Flag):
    R = 4
    W = 2
    X = 1

print([c.name for c in Color])
print([c.name for c in sorted(Color, key=lambda c: c.value)])
print(max(Color, key=lambda c: c.value).name, min(Color, key=lambda c: c.value).name)
print([c.name for c in reversed(Color)])
print([(n, c.name) for n, c in enumerate(Color, 1)])
print([(c.name, x) for c, x in zip(Color, "ab")])
print(any(c.value > 2 for c in Color), all(c.value > 2 for c in Color))
print(reduce(lambda n, c: n + c.value, Color, 0), Color.find.value)
print([s.upper() for s in Size], [s.name for s in filter(lambda s: s > "m", Size)])
some = Perm.R | Perm.X
print([p.name for p in some], [p.value for p in sorted(some, key=lambda p: p.name)])
print(any(p == Perm.W for p in some), next(iter(some)).name)
""",
        poop="""
class Color(Enum):
    RED = 3
    GREEN = 1
    CRIMSON = 3
    find = 2

class Size(StrEnum):
    S = "s"
    L = "l"

class Perm(Flag):
    R = 4
    W = 2
    X = 1

list(Color.map(lambda c: c.name)).print()
list(Color.sorted(key=lambda c: c.value).map(lambda c: c.name)).print()
(Color.max(key=lambda c: c.value).name, Color.min(key=lambda c: c.value).name).print()
list(Color.reversed().map(lambda c: c.name)).print()
list(Color.enumerate(1).map(lambda n, c: (n, c.name))).print()
list(Color.zip("ab").map(lambda c, x: (c.name, x))).print()
(Color.any(lambda c: c.value > 2), Color.all(lambda c: c.value > 2)).print()
(Color.reduce(0, lambda n, c: n + c.value), Color.find.value).print()
(list(Size.map(lambda s: s.upper())), list(Size.filter(lambda s: s > "m").map(lambda s: s.name))).print()
some = Perm.R | Perm.X
(list(some.map(lambda p: p.name)), list(some.sorted(key=lambda p: p.name).map(lambda p: p.value))).print()
(some.any(lambda p: p == Perm.W), some.iter().next().name).print()
""",
    ),
    "a counter and a getter print what they were built with": Pair(
        python="""
from decimal import Decimal
from functools import partial
from itertools import count, repeat
from operator import attrgetter, itemgetter, methodcaller

counter = count(3)
print(counter)
next(counter)
print(counter, repr(count(Decimal("1.5"), 2)), count(1, 1), count(2**70))
twice = repeat("a", 2)
print(twice)
next(twice)
print(twice, repeat([1]))
print(itemgetter(1, "a"), attrgetter("a.b", "c"), methodcaller("f", 1, k="x"))
print(partial(int, base=2), partial(dict, a=[1]))
""",
        poop="""
counter = Itertools.count(3)
counter.print()
counter.next()
(counter, Itertools.count(Decimal("1.5"), 2), Itertools.count(1, 1), Itertools.count(2**70)).print()
twice = Itertools.repeat("a", 2)
twice.print()
twice.next()
(twice, Itertools.repeat([1])).print()
(Operator.itemgetter(1, "a"), Operator.attrgetter("a.b", "c"), Operator.methodcaller("f", 1, k="x")).print()
(Functools.partial(int, base=2), Functools.partial(dict, a=[1])).print()
""",
    ),
    "an archive is walked by its paths": Pair(
        python="""
import zipfile

with zipfile.ZipFile("a.zip", "w") as made:
    made.writestr("a.txt", "one")
    made.writestr("b/c.txt", "two")
    made.writestr("b/d/e.tar.gz", b"\\x00")

class Mine(zipfile.Path):
    def loud(self):
        return self.read_text(encoding="utf-8").upper()
    def exists(self):
        print("asked")
        return super().exists()

root = zipfile.Path("a.zip")
b = root / "b"
c = b.joinpath("c.txt")
e = root.joinpath("b", "d", "e.tar.gz")
print(root, repr(root), repr(c), e)
print(list(root.iterdir()), list(b.iterdir()))
print(b.name, b.at, c.stem, c.suffix, e.suffixes, repr(c.parent), root.name)
print(str(b.filename), str(root.parent))
print(b.is_dir(), b.is_file(), c.is_file(), (b / "no").exists(), c.is_symlink())
print(list(root.glob("**/*.txt")), list(b.rglob("*.gz")), c.match("*.txt"))
print(c.relative_to(root), c.read_text(encoding="utf-8"), e.read_bytes())
print(b == root / "b", b == zipfile.Path("a.zip", "b/"), {b: 1}[root / "b"], b == 1)
with c.open("rb") as f:
    print(f.read())
print((Mine("a.zip") / "a.txt").loud())
for ask in (b.open, (b / "no").read_text, lambda: list(c.iterdir()),
            lambda: c.open("rb", encoding="utf-8")):
    try:
        ask()
    except Exception as exc:
        print(type(exc).__name__, exc)
""",
        poop="""
With(lambda: Zipfile.ZipFile("a.zip", "w")).do(lambda made: [
    made.writestr("a.txt", "one"),
    made.writestr("b/c.txt", "two"),
    made.writestr("b/d/e.tar.gz", b"\\x00"),
])

class Mine(Zipfile.Path):
    def loud(self):
        return self.read_text(encoding="utf-8").upper()
    def exists(self):
        "asked".print()
        return super().exists()

root = Zipfile.Path("a.zip")
b = root / "b"
c = b.joinpath("c.txt")
e = root.joinpath("b", "d", "e.tar.gz")
(root, root, c, e).print()
(list(root.iterdir()), list(b.iterdir())).print()
(b.name, b.at, c.stem, c.suffix, e.suffixes, c.parent, root.name).print()
("{}".format(b.filename), "{}".format(root.parent)).print()
(b.is_dir(), b.is_file(), c.is_file(), (b / "no").exists(), c.is_symlink()).print()
(list(root.glob("**/*.txt")), list(b.rglob("*.gz")), c.match("*.txt")).print()
(c.relative_to(root), c.read_text(encoding="utf-8"), e.read_bytes()).print()
(b == root / "b", b == Zipfile.Path("a.zip", "b/"), {b: 1}.at(root / "b"), b == 1).print()
With(lambda: c.open("rb")).do(lambda f: f.read().print())
(Mine("a.zip") / "a.txt").loud().print()
[
    lambda: b.open(), lambda: (b / "no").read_text(), lambda: list(c.iterdir()),
    lambda: c.open("rb", encoding="utf-8")
].do(lambda ask: Try(ask).except_(
    Exception, lambda e: (e.class_name(), e.message()).print()
).run())
""",
    ),
    "an async test shares its loop with its fixtures": Pair(
        python="""
import asyncio
import unittest

class Door:
    async def __aenter__(self):
        print("open")
        return 5
    async def __aexit__(self, kind, error, trace):
        print("shut")

class TestAsync(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        print("setUp")
    async def asyncSetUp(self):
        self.later = asyncio.create_task(self.answer())
    async def answer(self):
        await asyncio.sleep(0)
        return 3
    async def bye(self, n):
        await asyncio.sleep(0)
        print("bye", n)
    async def test_a_task(self):
        self.addAsyncCleanup(self.bye, 1)
        self.addCleanup(lambda: print("plain"))
        self.assertEqual(await self.later, 3)
        self.assertEqual(await self.enterAsyncContext(Door()), 5)
    async def test_b_fails(self):
        await asyncio.sleep(0)
        self.assertEqual(await self.later, 4)
    def test_c_plain(self):
        self.assertEqual(asyncio.run(self.answer()), 3)
    async def asyncTearDown(self):
        await self.later
        print("asyncTearDown")
    def tearDown(self):
        print("tearDown")

class TestPlain(unittest.TestCase):
    def tearDown(self):
        print("down")
    def test_a(self):
        self.addCleanup(print, "first added")
        self.addCleanup(print, "last added")

got = unittest.main(exit=False).result
print(got.testsRun, len(got.failures), len(got.errors))
""",
        poop="""
class Door:
    async def __aenter__(self):
        "open".print()
        return 5
    async def __aexit__(self, kind, error, trace):
        "shut".print()

class TestAsync(Unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        "setUp".print()
    async def asyncSetUp(self):
        self.later = Async.create_task(self.answer())
    async def answer(self):
        Async.sleep(0).await_()
        return 3
    async def bye(self, n):
        Async.sleep(0).await_()
        ("bye", n).print()
    async def test_a_task(self):
        self.addAsyncCleanup(self.bye, 1)
        self.addCleanup(lambda: "plain".print())
        self.assertEqual(self.later.await_(), 3)
        self.assertEqual(self.enterAsyncContext(Door()).await_(), 5)
    async def test_b_fails(self):
        Async.sleep(0).await_()
        self.assertEqual(self.later.await_(), 4)
    def test_c_plain(self):
        self.assertEqual(Async.run(self.answer()), 3)
    async def asyncTearDown(self):
        self.later.await_()
        "asyncTearDown".print()
    def tearDown(self):
        "tearDown".print()

class TestPlain(Unittest.TestCase):
    def tearDown(self):
        "down".print()
    def test_a(self):
        self.addCleanup(lambda text: text.print(), "first added")
        self.addCleanup(lambda text: text.print(), "last added")

got = Unittest.main(exit=False).result
(got.testsRun, got.failures.len(), got.errors.len()).print()
""",
    ),
    "a collection given itself": Pair(
        python="""
from collections import deque

x = [1, 2]
x.extend(x)
print(x)
x += x
print(x)
d = deque([1, 2])
d.extend(d)
d.extendleft(d)
print(d)
s = {1, 2}
s.update(s)
print(s)
s.difference_update(s)
print(s)
""",
        poop="""
x = [1, 2]
x.extend(x)
x.print()
x += x
x.print()
d = deque([1, 2])
d.extend(d)
d.extendleft(d)
d.print()
s = {1, 2}
s.update(s)
s.print()
s.difference_update(s)
s.print()
""",
    ),
    "two subclasses of one builtin compare by value": Pair(
        python="""
import plistlib
from collections import deque, namedtuple
from enum import StrEnum
class A(str): pass
class B(str): pass
class C(list): pass
class D(list): pass
class E(tuple): pass
class F(tuple): pass
class G(deque): pass
class H(deque): pass
class I(plistlib.UID): pass
class J(plistlib.UID): pass
class S(StrEnum):
    X = "x"
P = namedtuple("P", "x")
Q = namedtuple("Q", "y")
print(A("x") == B("x"), A("x") != B("y"), A("x") < B("y"), A("x") == S.X)
print({A("x"): 1}[B("x")], B("x") in [A("x")])
print(C([1]) == D([1]), C([1]) < D([2]), E([1]) == F([1]), E([1]) >= F([2]))
print(P(1) == Q(1), P(1) < Q(2), sorted([Q(3), P(2)]))
print(G([1]) == H([1]), G([1]) < H([2]), I(1) == J(1), I(1) == J(2))
""",
        poop="""
class A(str): pass
class B(str): pass
class C(list): pass
class D(list): pass
class E(tuple): pass
class F(tuple): pass
class G(deque): pass
class H(deque): pass
class I(Plistlib.UID): pass
class J(Plistlib.UID): pass
class S(StrEnum):
    X = "x"
P = namedtuple("P", "x")
Q = namedtuple("Q", "y")
(A("x") == B("x"), A("x") != B("y"), A("x") < B("y"), A("x") == S.X).print()
({A("x"): 1}.at(B("x")), [A("x")].includes(B("x"))).print()
(C([1]) == D([1]), C([1]) < D([2]), E([1]) == F([1]), E([1]) >= F([2])).print()
(P(1) == Q(1), P(1) < Q(2), [Q(3), P(2)].sorted()).print()
(G([1]) == H([1]), G([1]) < H([2]), I(1) == J(1), I(1) == J(2)).print()
""",
    ),
    "a dict's views compare with a set on either side": Pair(
        python="""
k, i = {"a": 1}.keys(), {"a": 1}.items()
print({"a"} == k, {"a"} != k, k == {"a"}, frozenset("a") == k, {("a", 1)} == i)
print({"b"} == k, k != {"b"}, {"a", "b"} > k, k <= {"a", "b"}, k < {"a"})
print(k == 1, k == ["a"], k & ["a", "b"], ["a", "b"] & k)
lists, nan = {"a": [1], "b": 2}, float("nan")
print(lists.items() == {"b": 2, "a": [1]}.items(), lists.items() < lists.items())
print(lists.items() <= lists.items(), lists.items() >= {"b": 2}.items())
print(lists.items() ^ {"a": [1], "b": 3}.items() == {("b", 2), ("b", 3)})
print(lists.items().isdisjoint({"a": [2]}.items()))
odd = {"a": nan}
print(("a", nan) in odd.items(), odd.items() == odd.items())
try:
    lists.items() & lists.items()
except TypeError:
    print("unhashable")
""",
        poop="""
k, i = {"a": 1}.keys(), {"a": 1}.items()
({"a"} == k, {"a"} != k, k == {"a"}, frozenset("a") == k, {("a", 1)} == i).print()
({"b"} == k, k != {"b"}, {"a", "b"} > k, k <= {"a", "b"}, k < {"a"}).print()
(k == 1, k == ["a"], k & ["a", "b"], ["a", "b"] & k).print()
lists, nan = {"a": [1], "b": 2}, float("nan")
(lists.items() == {"b": 2, "a": [1]}.items(), lists.items() < lists.items()).print()
(lists.items() <= lists.items(), lists.items() >= {"b": 2}.items()).print()
(lists.items() ^ {"a": [1], "b": 3}.items() == {("b", 2), ("b", 3)}).print()
lists.items().isdisjoint({"a": [2]}.items()).print()
odd = {"a": nan}
(odd.items().includes(("a", nan)), odd.items() == odd.items()).print()
Try(lambda: lists.items() & lists.items()).except_(
    TypeError, lambda e: "unhashable".print()
).run()
""",
    ),
    "a malformed XML's error says where and why": Pair(
        python="""
import xml.etree.ElementTree as ET
try:
    ET.fromstring("<a><b></a>")
except ET.ParseError as e:
    print(e.code, e.position, str(e))
""",
        poop="""
Try(lambda: ElementTree.fromstring("<a><b></a>")).except_(
    ElementTree.ParseError, lambda e: (e.code, e.position, e.message()).print()
).run()
""",
    ),
    "a Counter asks a defaultdict for the count it lacks": Pair(
        python="""
from collections import Counter, defaultdict
c = Counter("aab")
c &= defaultdict(int, a=1)
print(c)
c = Counter("aab")
c ^= defaultdict(int, a=1)
print(c)
""",
        poop="""
c = Counter("aab")
c &= defaultdict(int, a=1)
c.print()
c = Counter("aab")
c ^= defaultdict(int, a=1)
c.print()
""",
    ),
    "a bytearray, a memoryview and an array compare by their bytes": Pair(
        python="""
from array import array
b, m, a = bytearray(b"ab"), memoryview(b"ac"), array("B", b"ac")
wide = array("i", [97, 99])
print(b < m, m > b, b < a, a > b, b == a, a == b, bytearray(a) == a)
print(m == a, a == m, m == wide, wide == m, a == wide, b"ac" == a, a == b"ac")
def refused(ask):
    try:
        print(ask())
    except TypeError:
        print("refused")
refused(lambda: m < m)
refused(lambda: b"a" < m)
refused(lambda: m < a)
""",
        poop="""
b, m, a = bytearray(b"ab"), memoryview(b"ac"), Array("B", b"ac")
wide = Array("i", [97, 99])
(b < m, m > b, b < a, a > b, b == a, a == b, bytearray(a) == a).print()
(m == a, a == m, m == wide, wide == m, a == wide, b"ac" == a, a == b"ac").print()
refused = lambda ask: Try(lambda: ask().print()).except_(
    TypeError, lambda e: "refused".print()
).run()
refused(lambda: m < m)
refused(lambda: b"a" < m)
refused(lambda: m < a)
""",
    ),
    "a bool scales a timedelta from either side": Pair(
        python="""
from datetime import timedelta
day = timedelta(1)
print(True * day == day, day * True == day, False * day == timedelta(0))
print(day / True == day, day // True == day)
""",
        poop="""
day = TimeDelta(1)
(True * day == day, day * True == day, False * day == TimeDelta(0)).print()
(day / True == day, day // True == day).print()
""",
    ),
    "an enum's inherited constructors answer a member": Pair(
        python="""
from enum import Enum, IntEnum, IntFlag
class Level(IntEnum):
    LOW = 1
class Mark(bytes, Enum):
    A = b"a"
class Ratio(float, Enum):
    HALF = 0.5
class Perm(IntFlag):
    R = 1
    W = 2
print(Level.from_bytes(b"\\x01").name, Mark.fromhex("61").name)
print(Ratio.fromhex("0x1p-1").name, Perm.from_bytes(b"\\x03") == Perm.R | Perm.W)
try:
    Level.from_bytes(b"\\x02")
except ValueError as e:
    print(e)
""",
        poop="""
class Level(IntEnum):
    LOW = 1
class Mark(bytes, Enum):
    A = b"a"
class Ratio(float, Enum):
    HALF = 0.5
class Perm(IntFlag):
    R = 1
    W = 2
(Level.from_bytes(b"\\x01").name, Mark.fromhex("61").name).print()
(Ratio.fromhex("0x1p-1").name, Perm.from_bytes(b"\\x03") == Perm.R | Perm.W).print()
Try(lambda: Level.from_bytes(b"\\x02")).except_(
    ValueError, lambda e: e.message().print()
).run()
""",
    ),
    "a view's mapping merges into the kind either side is": Pair(
        python="""
from collections import ChainMap, OrderedDict, defaultdict
m = {"a": 1}.keys().mapping
o = OrderedDict(b=2)
print(m | {"b": 2}, m | o, o | m, m | defaultdict(int, b=2))
print(o.keys().mapping | {"c": 3}, m | o.keys().mapping, m | ChainMap({"b": 2}))
print({"b": 2} | o.keys().mapping)
try:
    m | 5
except TypeError:
    print("refused")
""",
        poop="""
m = {"a": 1}.keys().mapping
o = OrderedDict(b=2)
(m | {"b": 2}, m | o, o | m, m | defaultdict(int, b=2)).print()
(o.keys().mapping | {"c": 3}, m | o.keys().mapping, m | ChainMap({"b": 2})).print()
({"b": 2} | o.keys().mapping).print()
Try(lambda: m | 5).except_(TypeError, lambda e: "refused".print()).run()
""",
    ),
    "a keyword may take any name a parameter could have": Pair(
        python="""
from collections import *
import contextvars, operator, functools, weakref
p = lambda *each: print(each)
def f(**k):
    return k
p(f(self=1, fn=2, cls=3, block=4, args=5, kwargs=6))
p(
    Counter(self=1, iterable=2),
    OrderedDict(self=1, other=2),
    dict(self=1, other=2),
    defaultdict(int, self=1, other=2),
)
d = {}
d.update(self=1, other=2)
p(d)
c = Counter()
c.update(self=1, iterable=3)
p(c)
c.subtract(self=1, iterable=3)
p(c)
d = OrderedDict()
d.update(self=1, other=2)
p(d)
d = ChainMap()
d.update(self=1, other=2)
p(d)
p("{self}{fn}".format(self=1, fn=2))
g = functools.partial(f, self=1, func=2)
p(g(cls=2, fn=3, self=5))
g = functools.lru_cache(f)
p(g(self=1, fn=2))
class A:
    def m(self, /, **k):
        return k
    def __call__(self, /, **k):
        return k
p(A().m(self=2, fn=3))
p(A()(self=2, fn=3))
p(operator.methodcaller("m", name=1, self=2, fn=3)(A()))
p(contextvars.Context().run(f, self=1, block=2, callable=3))
class B(dict):
    def __init__(self, /, **k):
        self.k = k
p(B(self=1, cls=2).k)
class C:
    def __init__(self, /, **k):
        self.k = k
p(C(self=1, cls=2, name=3).k)
""",
        poop="""
p = lambda *each: each.print()
f = lambda **k: k
p(f(self=1, fn=2, cls=3, block=4, args=5, kwargs=6))
p(
    Counter(self=1, iterable=2),
    OrderedDict(self=1, other=2),
    dict(self=1, other=2),
    defaultdict(int, self=1, other=2),
)
d = {}
d.update(self=1, other=2)
p(d)
c = Counter()
c.update(self=1, iterable=3)
p(c)
c.subtract(self=1, iterable=3)
p(c)
d = OrderedDict()
d.update(self=1, other=2)
p(d)
d = ChainMap()
d.update(self=1, other=2)
p(d)
p("{self}{fn}".format(self=1, fn=2))
g = Functools.partial(f, self=1, func=2)
p(g(cls=2, fn=3, self=5))
g = Functools.lru_cache(f)
p(g(self=1, fn=2))
class A:
    def m(self, /, **k):
        return k
    def __call__(self, /, **k):
        return k
p(A().m(self=2, fn=3))
p(A()(self=2, fn=3))
p(Operator.methodcaller("m", name=1, self=2, fn=3)(A()))
p(Contextvars.Context().run(f, self=1, block=2, callable=3))
class B(dict):
    def __init__(self, /, **k):
        self.k = k
p(B(self=1, cls=2).k)
class C:
    def __init__(self, /, **k):
        self.k = k
p(C(self=1, cls=2, name=3).k)
""",
    ),
    "a named tuple's field and an element's attribute may be named self": Pair(
        python="""
from collections import namedtuple
import xml.etree.ElementTree as ET
from dataclasses import *
from typing import NamedTuple
p = lambda *each: print(each)
P = namedtuple("P", "x self")
p(P(1, 2), P(x=1, self=2)._replace(self=3))
e = ET.Element("a", tag="1", self="2")
s = ET.SubElement(e, "b", tag="1", parent="2", attrib={"z": "1"})
p(ET.tostring(e))
""",
        poop="""
p = lambda *each: each.print()
P = namedtuple("P", "x self")
p(P(1, 2), P(x=1, self=2).replace(self=3))
e = ElementTree.Element("a", tag="1", self="2")
s = ElementTree.SubElement(e, "b", tag="1", parent="2", attrib={"z": "1"})
p(ElementTree.tostring(e))
""",
    ),
    "an enum's member is built by the type it mixes in": Pair(
        python="""
from enum import *
p = lambda *each: print(each)
class I(int, Enum):
    A = "10"
    B = 2.7
    C = ("11",)
p(I.A.value, I.B.value, I.C.value, I.A == 10, I.A + 1)
class I(int, Enum):
    A = "10", 2
p(I.A.value, I.A == 2, I.A + 1, I(2).name)
class S(StrEnum):
    B = b"3", "ascii"
    C = ("x",)
p(str(S.B), S.B.value, S("3").name, S.B == "3", S.C.value)
class T(tuple, Enum):
    A = (1, 2)
    B = 1, 2, 3
p(T.A.value, T.B.value, len(T.A), T((1, 2)).name)
class F(IntFlag):
    A = "1", 2
    B = 2
p(F.A.value, (F.A | F.B).value)
class L(list, Enum):
    A = ((1, 2),)
p(L.A.value, len(L.A))
class L(float, Enum):
    A = "1.5"
    B = 2
p(L.A.value, L.B.value, L.A + 1)
class L(str, Enum):
    A = 1
    B = "x"
p(L.A.value, L.B.value, L.A + "1")
""",
        poop="""
p = lambda *each: each.print()
class I(int, Enum):
    A = "10"
    B = 2.7
    C = ("11",)
p(I.A.value, I.B.value, I.C.value, I.A == 10, I.A + 1)
class I(int, Enum):
    A = "10", 2
p(I.A.value, I.A == 2, I.A + 1, I(2).name)
class S(StrEnum):
    B = b"3", "ascii"
    C = ("x",)
p(str(S.B), S.B.value, S("3").name, S.B == "3", S.C.value)
class T(tuple, Enum):
    A = (1, 2)
    B = 1, 2, 3
p(T.A.value, T.B.value, T.A.len(), T((1, 2)).name)
class F(IntFlag):
    A = "1", 2
    B = 2
p(F.A.value, (F.A | F.B).value)
class L(list, Enum):
    A = ((1, 2),)
p(L.A.value, L.A.len())
class L(float, Enum):
    A = "1.5"
    B = 2
p(L.A.value, L.B.value, L.A + 1)
class L(str, Enum):
    A = 1
    B = "x"
p(L.A.value, L.B.value, L.A + "1")
""",
    ),
    "a class written in an enum's body is not a member": Pair(
        python="""
from enum import *
p = lambda *each: print(each)
class O(Enum):
    X = 1
    class I(Enum):
        Z = 2
    class J:
        q = 3
    B = int
p(O.I.Z.value, O.J.q, [m.name for m in O], O.B.value is int)
class G(Flag):
    X = 1
    class I:
        q = 3
p(G.I.q, len(G))
""",
        poop="""
p = lambda *each: each.print()
class O(Enum):
    X = 1
    class I(Enum):
        Z = 2
    class J:
        q = 3
    B = int
p(O.I.Z.value, O.J.q, list(O.map(lambda m: m.name)), O.B.value.is_identical(int))
class G(Flag):
    X = 1
    class I:
        q = 3
p(G.I.q, G.len())
""",
    ),
    "an int enum's member is looked up in a flag as its number": Pair(
        python="""
from enum import *
p = lambda *each: print(each)
class E1(IntEnum):
    X = 1
class F1(IntFlag):
    X = 1
class E2(Enum):
    X = 1
class P(int, Enum):
    X = 1
p(
    E1.X in F1,
    F1.X in E1,
    E1.X in E2,
    E2.X in E1,
    F1.X in F1,
    P.X in F1,
    F1(E1.X).name,
    E2.X in F1,
    True in F1,
    1.0 in E1,
)
class F2(Flag):
    X = 1
p(E1.X in F2, F2(E1.X).name)
""",
        poop="""
p = lambda *each: each.print()
class E1(IntEnum):
    X = 1
class F1(IntFlag):
    X = 1
class E2(Enum):
    X = 1
class P(int, Enum):
    X = 1
p(
    F1.includes(E1.X),
    E1.includes(F1.X),
    E2.includes(E1.X),
    E1.includes(E2.X),
    F1.includes(F1.X),
    F1.includes(P.X),
    F1(E1.X).name,
    F1.includes(E2.X),
    F1.includes(True),
    E1.includes(1.0),
)
class F2(Flag):
    X = 1
p(F2.includes(E1.X), F2(E1.X).name)
""",
    ),
    "pow with a modulus asks the operand when an int cannot answer": Pair(
        python="""
from decimal import Decimal
from fractions import Fraction
p = lambda *each: print(each)
class E:
    def __rpow__(s, o, m=None):
        return ("rp", o, m)
p(
    pow(10, Decimal(2), 7),
    pow(10, E(), 3),
    pow(10, E()),
    pow(10, True, 3),
    pow(True, Decimal(2), 7),
    pow(10, 3, 7),
    pow(True, True, 5),
)
""",
        poop="""
p = lambda *each: each.print()
class E:
    def __rpow__(s, o, m=None):
        return ("rp", o, m)
p(
    (10).pow(Decimal(2), 7),
    (10).pow(E(), 3),
    (10).pow(E()),
    (10).pow(True, 3),
    True.pow(Decimal(2), 7),
    (10).pow(3, 7),
    True.pow(True, 5),
)
""",
    ),
    "a complex is compared with a number as it is": Pair(
        python="""
from decimal import Decimal
from fractions import Fraction
p = lambda *each: print(each)
p(
    (1 + 1j) == 10**10000,
    10**10000 == (1 + 1j),
    complex(2**53) == 2**53 + 1,
    2**53 + 1 == complex(2**53),
    complex(2**53) == 2**53,
    (1 + 1j) != 10**10000,
    complex(float("inf")) == float("inf"),
    complex(1) == True,
)
p(
    complex(0.1) == Fraction(1, 10),
    Fraction(1, 2) == 0.5 + 0j,
    complex(0.5) == Fraction(1, 2),
    complex(0.5) == Decimal(".5"),
    Decimal(".5") == 0.5 + 0j,
    complex(0.1) == Decimal(".1"),
)
class C(complex):
    pass
p(C(1) == 1, 1 == C(1), C(1) == C(1), C(1) == "a")
""",
        poop="""
p = lambda *each: each.print()
p(
    complex(1, 1) == 10**10000,
    10**10000 == complex(1, 1),
    complex(2**53) == 2**53 + 1,
    2**53 + 1 == complex(2**53),
    complex(2**53) == 2**53,
    complex(1, 1) != 10**10000,
    complex(float("inf")) == float("inf"),
    complex(1) == True,
)
p(
    complex(0.1) == Fraction(1, 10),
    Fraction(1, 2) == complex(0.5),
    complex(0.5) == Fraction(1, 2),
    complex(0.5) == Decimal(".5"),
    Decimal(".5") == complex(0.5),
    complex(0.1) == Decimal(".1"),
)
class C(complex):
    pass
p(C(1) == 1, 1 == C(1), C(1) == C(1), C(1) == "a")
""",
    ),
    "a sort refuses a key that changes the list": Pair(
        python="""
p = lambda *each: print(each)
L = [3, 1, 2]
def k(x):
    L.append(9)
    return x
try:
    L.sort(key=k)
except ValueError as e:
    p(str(e))
p(L)
L.sort(reverse=True)
p(L)
""",
        poop="""
p = lambda *each: each.print()
L = [3, 1, 2]
class K:
    def k(self, x):
        L.append(9)
        return x
Try(lambda: L.sort(key=K().k)).except_(ValueError, lambda e: p(e.message())).run()
p(L)
L.sort(reverse=True)
p(L)
""",
    ),
    "str decodes with only errors given": Pair(
        python="""
p = lambda *each: print(each)
p(
    str(b"foo", errors="strict"),
    repr(str(errors="strict")),
    repr(str(encoding="utf8")),
    str(object=b"abc", errors="ignore"),
    str(b"a\\xff", errors="ignore"),
    str(b"a\\xff", "utf8", "replace"),
    str(b"a", "ascii"),
)
""",
        poop="""
p = lambda *each: each.print()
p(
    str(b"foo", errors="strict"),
    str(errors="strict").repr(),
    str(encoding="utf8").repr(),
    str(object=b"abc", errors="ignore"),
    str(b"a\\xff", errors="ignore"),
    str(b"a\\xff", "utf8", "replace"),
    str(b"a", "ascii"),
)
""",
    ),
    "a set with a hash is found by it, and a set in itself prints": Pair(
        python="""
p = lambda *each: print(each)
class H(set):
    def __hash__(self):
        return 7
    def __eq__(self, o):
        return self is o
s = H([1])
f = {3}
f.add(s)
p(s in f, {1} in f, {1} in {frozenset([1])})
f.discard(s)
p(f)
f.add(s)
f.remove(s)
p(f)
class X:
    def __repr__(self):
        return repr(self.s)
class S(set):
    pass
class Fz(frozenset):
    pass
for T in (set, frozenset, S, Fz):
    x = X()
    s = T([x])
    x.s = s
    p(s, x)
d = {}
d[42] = d.values()
p(d, d[42])
d = {}
d[42] = d.items()
p(d, d[42])
d = {}
d[42] = d.keys()
p(d, d[42])
""",
        poop="""
p = lambda *each: each.print()
class H(set):
    def __hash__(self):
        return 7
    def __eq__(self, o):
        return self.is_identical(o)
s = H([1])
f = {3}
f.add(s)
p(f.includes(s), f.includes({1}), {frozenset([1])}.includes({1}))
f.discard(s)
p(f)
f.add(s)
f.remove(s)
p(f)
class X:
    def __repr__(self):
        return self.s.repr()
class S(set):
    pass
class Fz(frozenset):
    pass
class R:
    def go(self, T):
        x = X()
        s = T([x])
        x.s = s
        p(s, x)
[set, frozenset, S, Fz].do(R().go)
d = {}
d.at_put(42, d.values())
p(d, d.at(42))
d = {}
d.at_put(42, d.items())
p(d, d.at(42))
d = {}
d.at_put(42, d.keys())
p(d, d.at(42))
""",
    ),
    "a decimal signal has both its parents": Pair(
        python="""
import decimal
from decimal import Decimal
p = lambda *each: print(each)
D = decimal
p(
    issubclass(D.DivisionByZero, ZeroDivisionError),
    issubclass(D.FloatOperation, TypeError),
    issubclass(D.DivisionUndefined, ZeroDivisionError),
    issubclass(D.InvalidOperation, ZeroDivisionError),
    issubclass(D.InvalidContext, ZeroDivisionError),
)
try:
    Decimal(1) / 0
except Exception as e:
    p(
        isinstance(e, ZeroDivisionError),
        isinstance(e, ArithmeticError),
        isinstance(e, TypeError),
    )
c = decimal.getcontext().copy()
c.traps[D.FloatOperation] = True
decimal.setcontext(c)
try:
    Decimal(1.5)
except TypeError as e:
    p("te", isinstance(e, TypeError))
""",
        poop="""
p = lambda *each: each.print()
D = Decimal
p(
    D.DivisionByZero.is_subclass(ZeroDivisionError),
    D.FloatOperation.is_subclass(TypeError),
    D.DivisionUndefined.is_subclass(ZeroDivisionError),
    D.InvalidOperation.is_subclass(ZeroDivisionError),
    D.InvalidContext.is_subclass(ZeroDivisionError),
)
Try(lambda: Decimal(1) / 0).except_(
    Exception,
    lambda e: p(
        e.is_instance(ZeroDivisionError),
        e.is_instance(ArithmeticError),
        e.is_instance(TypeError),
    ),
).run()
c = D.getcontext().copy()
c.traps.at_put(D.FloatOperation, True)
D.setcontext(c)
Try(lambda: Decimal(1.5)).except_(
    TypeError, lambda e: p("te", e.is_instance(TypeError))
).run()
""",
    ),
    "the middle and the most common are the elements themselves": Pair(
        python="""
from enum import *
import statistics as st
p = lambda *each: print(each)
class E(IntEnum):
    A = 1
    B = 2
class F(float):
    pass
p(
    repr(type(st.mode([E.B, E.B, E.A])).__name__),
    type(st.median([E.A, E.B, E.B])).__name__,
    type(st.median_low([E.A, E.B])).__name__,
    type(st.median_high([F(1), F(2)])).__name__,
)
p(
    st.median([1, 2, 3, 4]),
    st.median([3, 1, 2]),
    st.median_low([1, 2, 3, 4]),
    st.median_high([1, 2, 3, 4]),
    st.median_low([1, 2, 3]),
    st.median_high([1, 2, 3]),
    st.mode("aabbb"),
    st.multimode("aabb"),
    st.multimode([]),
    st.mode([(1, 2), (1, 2)]),
    st.mode([True, 1, 1.0]),
    st.multimode([None, None, 1]),
)
try:
    st.median_low([])
except Exception as e:
    p(str(e))
try:
    st.mode([])
except Exception as e:
    p(str(e))
p(st.median_low(["b", "a", "c"]))
""",
        poop="""
p = lambda *each: each.print()
class E(IntEnum):
    A = 1
    B = 2
class F(float):
    pass
S = Statistics
p(
    S.mode([E.B, E.B, E.A]).class_name().repr(),
    S.median([E.A, E.B, E.B]).class_name(),
    S.median_low([E.A, E.B]).class_name(),
    S.median_high([F(1), F(2)]).class_name(),
)
p(
    S.median([1, 2, 3, 4]),
    S.median([3, 1, 2]),
    S.median_low([1, 2, 3, 4]),
    S.median_high([1, 2, 3, 4]),
    S.median_low([1, 2, 3]),
    S.median_high([1, 2, 3]),
    S.mode("aabbb"),
    S.multimode("aabb"),
    S.multimode([]),
    S.mode([(1, 2), (1, 2)]),
    S.mode([True, 1, 1.0]),
    S.multimode([None, None, 1]),
)
Try(lambda: S.median_low([])).except_(Exception, lambda e: p(e.message())).run()
Try(lambda: S.mode([])).except_(Exception, lambda e: p(e.message())).run()
p(S.median_low(["b", "a", "c"]))
""",
    ),
    "asdict keeps the kind of each collection": Pair(
        python="""
from dataclasses import *
from collections import *
p = lambda *each: print(each)
@dataclass
class I:
    a: int
@dataclass
class O:
    x: object
P = namedtuple("P", "q r")
class L(list):
    pass
class D(dict):
    pass
class T(tuple):
    pass
def show(v):
    for r in (asdict(O(v))["x"], astuple(O(v))[0]):
        p(type(r).__name__, r)
show(frozendict(k=I(1)))
show(P(I(1), 2))
show(L([I(1)]))
show(D(k=I(1)))
show(T([I(1)]))
show(OrderedDict(k=I(1)))
d = defaultdict(list)
d["z"] = I(1)
r = asdict(O(d))["x"]
r["new"].append(1)
p(list(r.items()))
show(Counter(a=2))
show([I(1), (I(2),), {"z": [I(3)]}])
s = {1}
o = O(s)
asdict(o)["x"].add(2)
p(s)
show(None)
""",
        poop="""
p = lambda *each: each.print()
@Dataclasses.dataclass
class I:
    a: int
@Dataclasses.dataclass
class O:
    x: object
P = namedtuple("P", "q r")
class L(list):
    pass
class D(dict):
    pass
class T(tuple):
    pass
show = lambda v: [Dataclasses.asdict(O(v)).at("x"), Dataclasses.astuple(O(v)).at(0)].do(
    lambda r: p(r.class_name(), r)
)
show(frozendict(k=I(1)))
show(P(I(1), 2))
show(L([I(1)]))
show(D(k=I(1)))
show(T([I(1)]))
show(OrderedDict(k=I(1)))
d = defaultdict(list)
d.at_put("z", I(1))
r = Dataclasses.asdict(O(d)).at("x")
r.at("new").append(1)
p(list(r.items()))
show(Counter(a=2))
show([I(1), (I(2),), {"z": [I(3)]}])
s = {1}
o = O(s)
Dataclasses.asdict(o).at("x").add(2)
p(s)
show(None)
""",
    ),
    "pprint shows each kind as its repr does": Pair(
        python="""
from collections import *
from enum import *
import pprint
p = lambda *each: print(each)
f = pprint.pformat
P = namedtuple("P", "x y")
class E(Enum):
    A = 1
class S(set):
    pass
class T(list):
    def __repr__(self):
        return "T!"
class N(int):
    def __repr__(self):
        return "N!"
class L(list):
    pass
class D(dict):
    pass
class ST(list):
    def __str__(self):
        return "zz"
class FZ(frozenset):
    pass
class C2(Counter):
    pass
class FD(frozendict):
    pass
class St(str):
    def __repr__(self):
        return "St!"
for v in [
    Counter("aab"),
    OrderedDict(b=1, a=2),
    defaultdict(int, a=1),
    defaultdict(None, a=1),
    P(1, 2),
    [P(1, "a")],
    S([1]),
    S(),
    T([1]),
    [T([1])],
    N(3),
    [N(3)],
    L([1]),
    D(a=1),
    ST([1]),
    FZ([1]),
    C2("aa"),
    FD(a=1),
    [St("x")],
    {St("x"): 1},
    Counter(),
    OrderedDict(),
    set(),
    frozenset(),
]:
    p(f(v))
    p(f(v, width=5))
    p(pprint.saferepr(v))
    p(pprint.isreadable(v))
d = OrderedDict()
d["a"] = d
p(pprint.isrecursive(d))
p(f({"k" * 30: Counter({"x" * 30: 1, "y" * 30: 22})}))
""",
        poop="""
p = lambda *each: each.print()
f = Pprint.pformat
P = namedtuple("P", "x y")
class E(Enum):
    A = 1
class S(set):
    pass
class T(list):
    def __repr__(self):
        return "T!"
class N(int):
    def __repr__(self):
        return "N!"
class L(list):
    pass
class D(dict):
    pass
class ST(list):
    def __str__(self):
        return "zz"
class FZ(frozenset):
    pass
class C2(Counter):
    pass
class FD(frozendict):
    pass
class St(str):
    def __repr__(self):
        return "St!"
[
    Counter("aab"),
    OrderedDict(b=1, a=2),
    defaultdict(int, a=1),
    defaultdict(None, a=1),
    P(1, 2),
    [P(1, "a")],
    S([1]),
    S(),
    T([1]),
    [T([1])],
    N(3),
    [N(3)],
    L([1]),
    D(a=1),
    ST([1]),
    FZ([1]),
    C2("aa"),
    FD(a=1),
    [St("x")],
    {St("x"): 1},
    Counter(),
    OrderedDict(),
    set(),
    frozenset(),
].do(
    lambda v: [
        p(f(v)),
        p(f(v, width=5)),
        p(Pprint.saferepr(v)),
        p(Pprint.isreadable(v)),
    ]
)
d = OrderedDict()
d.at_put("a", d)
p(Pprint.isrecursive(d))
p(f({"k" * 30: Counter({"x" * 30: 1, "y" * 30: 22})}))
""",
    ),
    "reprlib shortens a subclass by its own repr": Pair(
        python="""
from collections import *
import reprlib
p = lambda *each: print(each)
f = reprlib.repr
P = namedtuple("P", "x")
class S(set):
    pass
class T(list):
    def __repr__(self):
        return "T!"
class N(int):
    def __repr__(self):
        return "N!"
class L(list):
    pass
class Q(str):
    pass
for v in [
    Counter("aab"),
    OrderedDict(b=1, a=2),
    defaultdict(int, a=1),
    P(1),
    [P(1)],
    S([1]),
    T([1]),
    [T([1])],
    {1: T()},
    (N(3),),
    N(3),
    L([1]),
    L(range(30)),
    list(range(30)),
    Q("a" * 50),
    "a" * 50,
    deque([1, 2]),
    {1, 2},
    frozendict(a=1),
    b"a" * 50,
    1.5,
    None,
    True,
]:
    p(f(v))
p(reprlib.Repr().repr_list(L(range(20)), 2))
class R(reprlib.Repr):
    def repr_L(self, x, l):
        return "mine"
p(R().repr([L([1])]))
""",
        poop="""
p = lambda *each: each.print()
f = Reprlib.repr
P = namedtuple("P", "x")
class S(set):
    pass
class T(list):
    def __repr__(self):
        return "T!"
class N(int):
    def __repr__(self):
        return "N!"
class L(list):
    pass
class Q(str):
    pass
[
    Counter("aab"),
    OrderedDict(b=1, a=2),
    defaultdict(int, a=1),
    P(1),
    [P(1)],
    S([1]),
    T([1]),
    [T([1])],
    {1: T()},
    (N(3),),
    N(3),
    L([1]),
    L(range(30)),
    list(range(30)),
    Q("a" * 50),
    "a" * 50,
    deque([1, 2]),
    {1, 2},
    frozendict(a=1),
    b"a" * 50,
    1.5,
    None,
    True,
].do(lambda v: p(f(v)))
p(Reprlib.Repr().repr_list(L(range(20)), 2))
class R(Reprlib.Repr):
    def repr_L(self, x, l):
        return "mine"
p(R().repr([L([1])]))
""",
    ),
    "suppress takes its exceptions out of a group": Pair(
        python="""
import contextlib
p = lambda *each: print(each)
with contextlib.suppress(ValueError):
    raise ExceptionGroup("x", [ValueError(1), ValueError(2)])
try:
    with contextlib.suppress(ValueError):
        raise ExceptionGroup("x", [ValueError(1), KeyError(2)])
except ExceptionGroup as e:
    p(len(e.exceptions))
with contextlib.suppress(ValueError, KeyError):
    raise ExceptionGroup("x", [ValueError(1), KeyError(2)])
p("ok")
""",
        poop="""
p = lambda *each: each.print()
With(lambda: Contextlib.suppress(ValueError)).do(
    lambda c: ExceptionGroup.raise_("x", [ValueError(1), ValueError(2)])
)
Try(
    lambda: With(lambda: Contextlib.suppress(ValueError)).do(
        lambda c: ExceptionGroup.raise_("x", [ValueError(1), KeyError(2)])
    )
).except_(ExceptionGroup, lambda e: p(e.exceptions.len())).run()
With(lambda: Contextlib.suppress(ValueError, KeyError)).do(
    lambda c: ExceptionGroup.raise_("x", [ValueError(1), KeyError(2)])
)
p("ok")
""",
    ),
    "a number's subclass answers for a left operand that does not know it": Pair(
        python="""
from fractions import Fraction

p = lambda *each: print(each)
class Money(float):
    def __radd__(self, other): return ("radd", other)
    def __rpow__(self, other, *modulus): return "rpow"
    def __rdivmod__(self, other): return "rdivmod"
    def __gt__(self, other): return True
    def __eq__(self, other): return True

class Half(Fraction):
    def __rmul__(self, other): return "rmul"
    def __eq__(self, other): return True

class Turn(complex):
    def __radd__(self, other): return "turn"
    def __eq__(self, other): return True

m = Money(2.5)
p(1 + m)
p(True + m)
p(Fraction(1, 2) + m)
p(1 < m)
p(9 == m)
p(9 == Half(1, 2))
p(1j * Half(1, 2))
p(1j == Half(1, 2))
p(Fraction(1, 2) + Turn(1))
p(2 == Turn(1))
p(sum([1, m]))
p(pow(2, m))
p(divmod(7, m))
p(divmod(Fraction(1, 2), m))
""",
        poop="""
p = lambda *each: each.print()
class Money(float):
    def __radd__(self, other): return ("radd", other)
    def __rpow__(self, other, *modulus): return "rpow"
    def __rdivmod__(self, other): return "rdivmod"
    def __gt__(self, other): return True
    def __eq__(self, other): return True

class Half(Fraction):
    def __rmul__(self, other): return "rmul"
    def __eq__(self, other): return True

class Turn(complex):
    def __radd__(self, other): return "turn"
    def __eq__(self, other): return True

m = Money(2.5)
p(1 + m)
p(True + m)
p(Fraction(1, 2) + m)
p(1 < m)
p(9 == m)
p(9 == Half(1, 2))
p(1j * Half(1, 2))
p(1j == Half(1, 2))
p(Fraction(1, 2) + Turn(1))
p(2 == Turn(1))
p([1, m].sum())
p((2).pow(m))
p((7).divmod(m))
p(Fraction(1, 2).divmod(m))
""",
    ),
    "pow and divmod ask a subclass first, and an operand that answers": Pair(
        python="""
from decimal import Decimal
from fractions import Fraction

p = lambda *each: print(each)
class Small(int):
    def __rpow__(self, other, *modulus): return ("rpow", other, *modulus)
    def __rdivmod__(self, other): return ("rdivmod", other)

class Own:
    def __rpow__(self, other, *modulus): return "own"
    def __rdivmod__(self, other): return "own"

p(pow(10, Small(3)))
p(pow(10, Small(3), 7))
p(divmod(10, Small(3)))
p(divmod(2.5, Own()))
p(divmod(Fraction(1, 2), Own()))
p(divmod(Decimal(1), Own()))
p(pow(1j, Own()))
""",
        poop="""
p = lambda *each: each.print()
class Small(int):
    def __rpow__(self, other, *modulus): return ("rpow", other, *modulus)
    def __rdivmod__(self, other): return ("rdivmod", other)

class Own:
    def __rpow__(self, other, *modulus): return "own"
    def __rdivmod__(self, other): return "own"

p((10).pow(Small(3)))
p((10).pow(Small(3), 7))
p((10).divmod(Small(3)))
p((2.5).divmod(Own()))
p(Fraction(1, 2).divmod(Own()))
p(Decimal(1).divmod(Own()))
p((1j).pow(Own()))
""",
    ),
    "a date's subclass answers for a timedelta on its left": Pair(
        python="""
from datetime import date, timedelta

p = lambda *each: print(each)
class Day(date):
    def __radd__(self, other): return "a day"
    def __eq__(self, other): return True

step = timedelta(1)
p(step + Day(2020, 1, 2))
p(step == Day(2020, 1, 2))
p(step == timedelta(1))
""",
        poop="""
p = lambda *each: each.print()
class Day(Date):
    def __radd__(self, other): return "a day"
    def __eq__(self, other): return True

step = TimeDelta(1)
p(step + Day(2020, 1, 2))
p(step == Day(2020, 1, 2))
p(step == TimeDelta(1))
""",
    ),
    "a byte string's subclass answers for the other kind on its left": Pair(
        python="""
p = lambda *each: print(each)
class Buffer(bytearray):
    def __radd__(self, other): return "buffer"

class Frame(bytes):
    def __radd__(self, other): return "frame"

p(b"a" + Buffer(b"b"))
p(bytearray(b"a") + Frame(b"b"))
""",
        poop="""
p = lambda *each: each.print()
class Buffer(bytearray):
    def __radd__(self, other): return "buffer"

class Frame(bytes):
    def __radd__(self, other): return "frame"

p(b"a" + Buffer(b"b"))
p(bytearray(b"a") + Frame(b"b"))
""",
    ),
    "a collection's subclass is copied by the constructor it writes": Pair(
        python="""
from collections import *

p = lambda *each: print(each)
class Row(OrderedDict):
    def __init__(self, cells): super().__init__(cells)

class Groups(defaultdict):
    def __init__(self, factory, rows): super().__init__(factory, rows)

class Last(deque):
    def __init__(self, items, maxlen=None): super().__init__(items, 3)

class Words(Counter):
    def __init__(self, text): super().__init__(text)

row = Row({"a": 1})
p(row | {"b": 2})
p({"b": 2} | row)
groups = Groups(int, {"a": 1})
p(groups.copy())
p(groups | {"b": 2})
p({"b": 2} | groups)
last = Last([1, 2, 3, 4])
p(last.copy())
p(last + last)
p(last * 2)
p(Words("aab").copy())
""",
        poop="""
p = lambda *each: each.print()
class Row(OrderedDict):
    def __init__(self, cells): super().__init__(cells)

class Groups(defaultdict):
    def __init__(self, factory, rows): super().__init__(factory, rows)

class Last(deque):
    def __init__(self, items, maxlen=None): super().__init__(items, 3)

class Words(Counter):
    def __init__(self, text): super().__init__(text)

row = Row({"a": 1})
p(row | {"b": 2})
p({"b": 2} | row)
groups = Groups(int, {"a": 1})
p(groups.copy())
p(groups | {"b": 2})
p({"b": 2} | groups)
last = Last([1, 2, 3, 4])
p(last.copy())
p(last + last)
p(last * 2)
p(Words("aab").copy())
""",
    ),
    "a program's own update is sent neither by the constructor nor by |=": Pair(
        python="""
from collections import *

p = lambda *each: print(each)
class Log(OrderedDict):
    def update(self, *rows, **cells): p('updated')

class Tally(defaultdict):
    def update(self, *rows, **cells): p('updated')

class Plain(dict):
    def update(self, *rows, **cells): p('updated')

p(Log({"a": 1}, b=2))
p(Tally(int, {"a": 1}))
log = Log(a=1)
log |= {"b": 2}
p(log)
plain = Plain()
plain |= {"b": 2}
p(len(plain))
""",
        poop="""
p = lambda *each: each.print()
class Log(OrderedDict):
    def update(self, *rows, **cells): p('updated')

class Tally(defaultdict):
    def update(self, *rows, **cells): p('updated')

class Plain(dict):
    def update(self, *rows, **cells): p('updated')

p(Log({"a": 1}, b=2))
p(Tally(int, {"a": 1}))
log = Log(a=1)
log |= {"b": 2}
p(log)
plain = Plain()
plain |= {"b": 2}
p(plain.len())
""",
    ),
    "a mapping's subclass is read and compared by what it writes": Pair(
        python="""
from collections import *

p = lambda *each: print(each)
class Shout(OrderedDict):
    def __getitem__(self, key): return super().__getitem__(key) * 2

class Named(ChainMap):
    def items(self): return [("a", 0)]

class Any(ChainMap):
    def __eq__(self, other): return True

class Free(dict):
    def __eq__(self, other): return True

shout = Shout(a=1)
p(shout)
p(dict(shout))
p({"z": 0} | shout)
named = Named({"a": 1})
p(dict(named))
p(named == Named({"a": 2}))
p({"q": 1} == Any())
p({"q": 1} != Any())
p(Counter("a") == Free())
""",
        poop="""
p = lambda *each: each.print()
class Shout(OrderedDict):
    def __getitem__(self, key): return super().at(key) * 2

class Named(ChainMap):
    def items(self): return [("a", 0)]

class Any(ChainMap):
    def __eq__(self, other): return True

class Free(dict):
    def __eq__(self, other): return True

shout = Shout(a=1)
p(shout)
p(dict(shout))
p({"z": 0} | shout)
named = Named({"a": 1})
p(dict(named))
p(named == Named({"a": 2}))
p({"q": 1} == Any())
p({"q": 1} != Any())
p(Counter("a") == Free())
""",
    ),
    "a mapping proxy prints as the mapping, and its repr names it": Pair(
        python="""
p = lambda *each: print(each)
view = {"x": "y"}.keys().mapping
p(str(view))
p(repr(view))
p([view])
p(f"{view} {view!r}")
p(view)
""",
        poop="""
p = lambda *each: each.print()
view = {"x": "y"}.keys().mapping
p(str(view))
p(view.repr())
p([view])
p(f"{view} {view!r}")
p(view)
""",
    ),
    "a template names a subclass, and refuses an enum's member it does not use": Pair(
        python="""
from enum import Enum
from fractions import Fraction

p = lambda *each: print(each)
class Ratio(Fraction): pass
class Bag(bytearray): pass

p(f"{Ratio(1, 2)!r} {Ratio(1, 2)}")
p("%r" % Ratio(1, 2))
p("{!r}".format(Ratio(1, 2)))
p(f"{Bag(b'a')!r} {Bag(b'a')}")
class Color(Enum):
    RED = "r"
    BLUE = 1

p("%s" % Color.RED)
for unused in (Color.RED, Color.BLUE):
    try: p("x" % unused)
    except TypeError: p("refused")
""",
        poop="""
p = lambda *each: each.print()
class Ratio(Fraction): pass
class Bag(bytearray): pass

p(f"{Ratio(1, 2)!r} {Ratio(1, 2)}")
p("%r" % Ratio(1, 2))
p("{!r}".format(Ratio(1, 2)))
p(f"{Bag(b'a')!r} {Bag(b'a')}")
class Color(Enum):
    RED = "r"
    BLUE = 1

p("%s" % Color.RED)
[Color.RED, Color.BLUE].do(
    lambda unused: Try(lambda: p("x" % unused))
    .except_(TypeError, lambda e: p("refused"))
    .run()
)
""",
    ),
    "a partial of a partial is one over the innermost block": Pair(
        python="""
from functools import partial

p = lambda *each: print(each)
first = partial(lambda *a, **k: (a, k), 1, x=1)
second = partial(first, 2, y=2)
p(second(3))
p(second.args)
p(second.keywords)
p(second.func is first.func)
""",
        poop="""
p = lambda *each: each.print()
first = Functools.partial(lambda *a, **k: (a, k), 1, x=1)
second = Functools.partial(first, 2, y=2)
p(second(3))
p(second.args)
p(second.keywords)
p(second.func == first.func)
""",
    ),
    "delitem lets a key a counter lacks be": Pair(
        python="""
import operator
from collections import Counter

p = lambda *each: print(each)
counts = Counter("ab")
operator.delitem(counts, "z")
operator.delitem(counts, "a")
p(counts)
""",
        poop="""
p = lambda *each: each.print()
counts = Counter("ab")
Operator.delitem(counts, "z")
Operator.delitem(counts, "a")
p(counts)
""",
    ),
    "a tuple's sorted walks what its own iter answers": Pair(
        python="""
p = lambda *each: print(each)
class Pair(tuple):
    def __iter__(self): return iter([3, 1])

p(tuple(sorted(Pair([9]))))
""",
        poop="""
p = lambda *each: each.print()
class Pair(tuple):
    def __iter__(self): return [3, 1].iter()

p(Pair([9]).sorted())
""",
    ),
    "a caught error answers what its class defines": Pair(
        python="""
p = lambda *each: print(each)
class Reply(Exception):
    kind_of = "http"

    def __init__(self, status):
        super().__init__(f"HTTP {status}")
        self.status = status

    @property
    def family(self): return self.status // 100

    @classmethod
    def label(cls): return "label"

    def retryable(self, extra=0): return (self.status + extra) >= 500

class Gone(Reply):
    def retryable(self, extra=0): return (super().retryable(extra), self.kind_of)

try: raise Reply(503)
except Reply as e: p(e.retryable(), e.retryable(extra=1), e.family, e.kind_of, e.label())
try: raise Gone(410)
except Reply as e: p(e.retryable(), e.family, hasattr(e, "family"), getattr(e, "kind_of"), hasattr(e, "zz"))
""",
        poop="""
p = lambda *each: each.print()
class Reply(Exception):
    kind_of = "http"

    def __init__(self, status):
        super().__init__(f"HTTP {status}")
        self.status = status

    @property
    def family(self): return self.status // 100

    @classmethod
    def label(cls): return "label"

    def retryable(self, extra=0): return (self.status + extra) >= 500

class Gone(Reply):
    def retryable(self, extra=0): return (super().retryable(extra), self.kind_of)

Try(lambda: Reply(503).raise_()).except_(Reply, lambda e: p(e.retryable(), e.retryable(extra=1), e.family, e.kind_of, e.label())).run()
Try(lambda: Gone(410).raise_()).except_(Reply, lambda e: p(e.retryable(), e.family, e.has_attr("family"), e.get_attr("kind_of"), e.has_attr("zz"))).run()
""",
    ),
    "a caught error keeps what a handler stores on it": Pair(
        python="""
p = lambda *each: print(each)
class Low(Exception):
    @property
    def level(self): return self._level

    @level.setter
    def level(self, value): self._level = value * 2

def outer():
    try: raise Low("x")
    except Low as e:
        e.where = "outer"
        e.where += "!"
        e.level = 4
        setattr(e, "code", 7)
        e.args = (5,)
        raise
try: outer()
except Low as e:
    p(e.where, e.level, e.code, e.args)
    del e.where
    delattr(e, "code")
    p(hasattr(e, "where"), hasattr(e, "code"))
try: "\\xe9".encode("ascii")
except UnicodeError as e:
    e.seen = 1
    p(e.seen, e.start)
""",
        poop="""
p = lambda *each: each.print()
class Low(Exception):
    @property
    def level(self): return self._level

    @level.setter
    def level(self, value): self._level = value * 2

class Handler:
    def store(self, e):
        e.where = "outer"
        e.where += "!"
        e.level = 4
        e.set_attr("code", 7)
        e.args = (5,)
        e.raise_()

    def read(self, e):
        p(e.where, e.level, e.code, e.args)
        del e.where
        e.del_attr("code")
        p(e.has_attr("where"), e.has_attr("code"))

    def native(self, e):
        e.set_attr("seen", 1)
        p(e.seen, e.start)
h = Handler()
Try(lambda: Try(lambda: Low("x").raise_()).except_(Low, h.store).run()).except_(Low, h.read).run()
Try(lambda: "\\xe9".encode("ascii")).except_(UnicodeError, h.native).run()
""",
    ),
    "a caught error is the exception that was raised": Pair(
        python="""
p = lambda *each: print(each)
class Same(Exception):
    def __eq__(self, other): return type(other) is Same and self.args == other.args
    def __hash__(self): return 1

err = ValueError("a")
try: raise err
except ValueError as e:
    p(e == err, err == e, e is err, err is e, e is not err, err is not e, e != err, e == ValueError("a"))
    p([e].count(err), [err].index(e), {err: 1}.get(e), hash(e) == hash(err), len({e, err}))
try: raise Same(1)
except Same as e: p(e == Same(1), Same(1) == e, e != Same(1), e == Same(2), e is Same(1), [Same(1)].count(e))
try: raise KeyError("k") from err
except KeyError as e: p(e.__cause__ is err, e.__cause__ == err)
""",
        poop="""
p = lambda *each: each.print()
class Same(Exception):
    def __eq__(self, other): return other.is_instance(Same).and_(lambda: self.args == other.args)
    def __hash__(self): return 1
err = ValueError("a")
class Handler:
    def same(self, e):
        p(e == err, err == e, e.is_identical(err), err.is_identical(e), e.not_identical(err), err.not_identical(e), e != err, e == ValueError("a"))
        p([e].count(err), [err].index(e), {err: 1}.get(e), e.hash() == err.hash(), {e, err}.len())
Try(lambda: err.raise_()).except_(ValueError, Handler().same).run()
Try(lambda: Same(1).raise_()).except_(Same, lambda e: p(e == Same(1), Same(1) == e, e != Same(1), e == Same(2), e.is_identical(Same(1)), [Same(1)].count(e))).run()
Try(lambda: KeyError("k").raise_from(err)).except_(KeyError, lambda e: p(e.cause().is_identical(err), e.cause() == err)).run()
""",
    ),
    "a caught error answers the slots its class writes": Pair(
        python="""
p = lambda *each: print(each)
class Errors(Exception):
    def __init__(self, found):
        super().__init__("found")
        self.found = found
    def __iter__(self): return iter(self.found)
    def __len__(self): return len(self.found)
    def __bool__(self): return False
    def __call__(self, x): return ("called", x)
    def __add__(self, other): return ("add", other)
    def __radd__(self, other): return ("radd", other)
    def __lt__(self, other): return self.args < other.args
    def __repr__(self): return "Errors!"
    def __format__(self, spec): return "as " + spec

try: raise Errors([1, 2])
except Errors as e:
    p(list(e), len(e), bool(e), e(9), e + 1, 1 + e, e < e, sorted([e, e])[0] is e, repr(e), f"{e:x}")
""",
        poop="""
p = lambda *each: each.print()
class Errors(Exception):
    def __init__(self, found):
        super().__init__("found")
        self.found = found
    def __iter__(self): return self.found.iter()
    def __len__(self): return self.found.len()
    def __bool__(self): return False
    def __call__(self, x): return ("called", x)
    def __add__(self, other): return ("add", other)
    def __radd__(self, other): return ("radd", other)
    def __lt__(self, other): return self.args < other.args
    def __repr__(self): return "Errors!"
    def __format__(self, spec): return "as " + spec

Try(lambda: Errors([1, 2]).raise_()).except_(Errors, lambda e: p(list(e), e.len(), bool(e), e(9), e + 1, 1 + e, e < e, [e, e].sorted().at(0).is_identical(e), e.repr(), f"{e:x}")).run()
""",
    ),
    "a caught error is copied, thrown and dispatched on as its exception": Pair(
        python="""
import copy, dataclasses, functools
from dataclasses import dataclass, field

p = lambda *each: print(each)
@dataclass
class Bad(ValueError):
    code: int
    more: list = field(default_factory=list)
kind = functools.singledispatch(lambda x: "any")
kind.register(ValueError, lambda x: "value")
kind.register(Bad, lambda x: "bad")
class Reader:
    @functools.singledispatchmethod
    def read(self, x, *rest): return ("any", rest)
    @read.register(Bad)
    def bad(self, x, *rest): return ("bad", x.code, rest)
def gen(): yield 1
def handle(e):
    p(kind(e), Reader().read(e, 1), dataclasses.is_dataclass(e))
    again, deep = copy.copy(e), None
    p(again is e, type(again) is type(e), again.args)
    g = gen()
    next(g)
    try: g.throw(e)
    except ValueError as thrown: p(thrown is e)
for each in (Bad(3), ValueError("v")):
    try: raise each
    except ValueError as e: handle(e)
try: raise Bad(4)
except Bad as e:
    deep = copy.deepcopy(e)
    p(dataclasses.asdict(e), dataclasses.astuple(e), [f.name for f in dataclasses.fields(e)], dataclasses.replace(e, code=5).code, e == Bad(4), deep.more is e.more, deep.code)
""",
        poop="""
p = lambda *each: each.print()
@dataclass
class Bad(ValueError):
    code: int
    more: list = field(default_factory=list)
kind = Functools.singledispatch(lambda x: "any")
kind.register(ValueError, lambda x: "value")
kind.register(Bad, lambda x: "bad")
class Reader:
    @Functools.singledispatchmethod
    def read(self, x, *rest): return ("any", rest)
    @read.register(Bad)
    def bad(self, x, *rest): return ("bad", x.code, rest)
gen = lambda: (yield 1)
class Handler:
    def handle(self, e):
        p(kind(e), Reader().read(e, 1), Dataclasses.is_dataclass(e))
        again = Copy.copy(e)
        p(again.is_identical(e), again.class_().is_identical(e.class_()), again.args)
        g = gen()
        g.next()
        Try(lambda: g.throw(e)).except_(ValueError, lambda thrown: p(thrown.is_identical(e))).run()
    def fields(self, e):
        deep = Copy.deepcopy(e)
        p(Dataclasses.asdict(e), Dataclasses.astuple(e), list(Dataclasses.fields(e).map(lambda f: f.name)), Dataclasses.replace(e, code=5).code, e == Bad(4), deep.more.is_identical(e.more), deep.code)
h = Handler()
(Bad(3), ValueError("v")).do(lambda each: Try(lambda: each.raise_()).except_(ValueError, h.handle).run())
Try(lambda: Bad(4).raise_()).except_(Bad, h.fields).run()
""",
    ),
    "a caught error is thrown at an async generator, and answers any name its class does": Pair(
        python="""
import asyncio
p = lambda *each: print(each)
class Any(Exception):
    def __getattr__(self, name): return "any " + name
async def ticks(): yield 1
async def main():
    try: raise Any(1)
    except Any as e: held = e
    p(held.zip)
    t = ticks()
    await anext(t)
    try: await t.athrow(held)
    except Any as e: p(e is held)
asyncio.run(main())
""",
        poop="""
p = lambda *each: each.print()
class Any(Exception):
    def does_not_understand(self, name): return "any " + name
class Clock:
    async def ticks(self): yield 1
    async def main(self):
        held = Try(lambda: Any(1).raise_()).except_(Any, lambda e: e).run()
        p(held.zip)
        t = self.ticks()
        t.anext().await_()
        Try(lambda: t.athrow(held)).except_(Any, lambda e: p(e.is_identical(held))).await_()
Async.run(Clock().main())
""",
    ),
    "a program's iterator answers its own messages": Pair(
        python="""
p = lambda *each: print(each)
class Count:
    step = 1
    def __init__(self): self.seen = 0
    def __iter__(self): return self
    def __next__(self):
        self.seen += self.step
        return self.seen
    def reset(self): self.seen = 0
    @property
    def twice(self): return self.seen * 2

it = iter(Count())
next(it)
next(it)
p(it.seen, it.twice, it.step)
it.reset()
p(next(it), hasattr(it, "twice"), hasattr(it, "zz"))
""",
        poop="""
p = lambda *each: each.print()
class Count:
    step = 1
    def __init__(self): self.seen = 0
    def __iter__(self): return self
    def __next__(self):
        self.seen += self.step
        return self.seen
    def reset(self): self.seen = 0
    @property
    def twice(self): return self.seen * 2

it = Count().iter()
it.next()
it.next()
p(it.seen, it.twice, it.step)
it.reset()
p(it.next(), it.has_attr("twice"), it.has_attr("zz"))
""",
    ),
    "a partial in a class body is a method": Pair(
        python="""
import functools
p = lambda *each: print(each)
class Tax:
    rate = 3
    owed = functools.partial(lambda base, self, x: (base, self.rate * x), 10)
t = Tax()
p(t.owed(4))
t.free = functools.partial(lambda a, b: (a, b), 1)
p(t.free(2), Tax.owed(t, 5), Tax.owed.args)
""",
        poop="""
p = lambda *each: each.print()
class Tax:
    rate = 3
    owed = Functools.partial(lambda base, self, x: (base, self.rate * x), 10)
t = Tax()
p(t.owed(4))
t.free = Functools.partial(lambda a, b: (a, b), 1)
p(t.free(2), Tax.owed(t, 5), Tax.owed.args)
""",
    ),
    "a matcher's b2j finds an element that is no text": Pair(
        python="""
import difflib
p = lambda *each: print(each)
s = difflib.SequenceMatcher(None, [1, (2,), "c"], [1, "c", (2,), 1])
p(s.b2j, s.b2j[(2,)], s.b2j[1], "c" in s.b2j, s.b2j.get(9), s.b2j is s.b2j)
p(difflib.SequenceMatcher(None, "ab", "ba").b2j["a"])
""",
        poop="""
p = lambda *each: each.print()
s = Difflib.SequenceMatcher(None, [1, (2,), "c"], [1, "c", (2,), 1])
p(s.b2j, s.b2j.at((2,)), s.b2j.at(1), s.b2j.includes("c"), s.b2j.get(9), s.b2j.is_identical(s.b2j))
p(Difflib.SequenceMatcher(None, "ab", "ba").b2j.at("a"))
""",
    ),
    "a sorter is true while it is active": Pair(
        python="""
import graphlib
p = lambda *each: print(each)
t = graphlib.TopologicalSorter({"a": ["b"]})
try: bool(t)
except ValueError: p("not prepared")
t.prepare()
p(bool(t))
t.done(*t.get_ready())
t.done(*t.get_ready())
p(bool(t))
""",
        poop="""
p = lambda *each: each.print()
t = Graphlib.TopologicalSorter({"a": ["b"]})
Try(lambda: bool(t)).except_(ValueError, lambda e: p("not prepared")).run()
t.prepare()
p(bool(t))
t.done(*t.get_ready())
t.done(*t.get_ready())
p(bool(t))
""",
    ),
    "a row that is no collection is a csv Error": Pair(
        python="""
import csv, io
p = lambda *each: print(each)
try: csv.writer(io.StringIO()).writerow(5)
except csv.Error: p("Error")
""",
        poop="""
p = lambda *each: each.print()
Try(lambda: Csv.writer(Io.StringIO()).writerow(5)).except_(Csv.Error, lambda e: p("Error")).run()
""",
    ),
    "a class attribute called name leaves the text of its objects alone": Pair(
        python="""
p = lambda *each: print(each)
class Dog:
    name = "Rex"

class Odd:
    class_name = 5

class Sick(Exception):
    name = "flu"

p(str(Dog()).split(".")[1].split(" ")[0], Dog().name, Dog.name)
p(str(Odd()).split(".")[1].split(" ")[0], Odd().class_name)
try: raise Sick("cough")
except Sick as e: p(f"{type(e).__name__}: {e}", e.name)
""",
        poop="""
p = lambda *each: each.print()
class Dog:
    name = "Rex"

class Odd:
    class_name = 5

class Sick(Exception):
    name = "flu"

p(str(Dog()).strip("<>"), Dog().name, Dog.name)
p(str(Odd()).strip("<>"), Odd().class_name)
Try(lambda: Sick("cough").raise_()).except_(Sick, lambda e: p(str(e), e.name)).run()
""",
    ),
    "a class answers its own classmethod under any name": Pair(
        python="""
p = lambda *each: print(each)
class Shape:
    @classmethod
    def name(cls): return "shape"

    @classmethod
    def dir(cls, times): return "=" * times

    @staticmethod
    def hash(text): return text + "#"

    @staticmethod
    def format(a, b): return (a, b)

class Round(Shape):
    @classmethod
    def dir(cls, times): return super().dir(times) + "o"

p(Shape.name(), Shape.dir(3), Shape.hash("x"), Shape.format(1, b=2), Shape().dir(1))
p(Round.name(), Round.dir(2), Round().hash("y"))
""",
        poop="""
p = lambda *each: each.print()
class Shape:
    @classmethod
    def name(cls): return "shape"

    @classmethod
    def dir(cls, times): return "=" * times

    @staticmethod
    def hash(text): return text + "#"

    @staticmethod
    def format(a, b): return (a, b)

class Round(Shape):
    @classmethod
    def dir(cls, times): return super().dir(times) + "o"

p(Shape.name(), Shape.dir(3), Shape.hash("x"), Shape.format(1, b=2), Shape().dir(1))
p(Round.name(), Round.dir(2), Round().hash("y"))
""",
    ),
    "a deque repeated or joined does not send copy": Pair(
        python="""
from collections import deque
p = lambda *each: print(each)
class Tray(deque):
    def copy(self): return "copied"

t = Tray([1, 2])
p(t * 2, t + t, list(reversed(t)), t.copy())
""",
        poop="""
p = lambda *each: each.print()
class Tray(deque):
    def copy(self): return "copied"

t = Tray([1, 2])
p(t * 2, t + t, list(t.reversed()), t.copy())
""",
    ),
    "a set filled from another reads its elements": Pair(
        python="""
p = lambda *each: print(each)
class Tag(set):
    def __iter__(self): return iter([9])

t = Tag([1, 2])
into = {5}
into.update(t)
p(set(t), frozenset(t), list(t), {1}.union(t), {1, 9}.intersection(t), into)
""",
        poop="""
p = lambda *each: each.print()
class Tag(set):
    def __iter__(self): return [9].iter()

t = Tag([1, 2])
into = {5}
into.update(t)
p(set(t), frozenset(t), list(t), {1}.union(t), {1, 9}.intersection(t), into)
""",
    ),
    "the real part of a number is plain": Pair(
        python="""
from fractions import Fraction
p = lambda *each: print(each)
class Load(float):
    def conjugate(self): return "own"

class Half(Fraction):
    pass

p(Load(2.5).real, Load(2.5).conjugate())

p(type(Half(1, 2).real).__name__, type(Half(1, 2).conjugate()).__name__, Half(1, 2).real)
""",
        poop="""
p = lambda *each: each.print()
class Load(float):
    def conjugate(self): return "own"

class Half(Fraction):
    pass

p(Load(2.5).real, Load(2.5).conjugate())

p(Half(1, 2).real.class_name(), Half(1, 2).conjugate().class_name(), Half(1, 2).real)
""",
    ),
    "a program's network answers its mask": Pair(
        python="""
import ipaddress as I
p = lambda *each: print(each)
class N(I.IPv4Network): pass
class M(I.IPv6Network): pass
class F(I.IPv4Interface): pass
class G(I.IPv6Interface): pass
n=N("10.0.0.0/30"); p(n.netmask,n.hostmask,n.network_address,n.broadcast_address,n.prefixlen,n[1],n.with_netmask,n)
m=M("2001:db8::/126"); p(m.netmask,m.hostmask,m.network_address,m[2])
f=F("10.0.0.1/24"); p(f.netmask,f.hostmask,f.network,f.ip,f.with_netmask,f+1)
g=G("::1%z/64"); p(g.netmask,g.hostmask,g.network,g.ip,g.scope_id)
""",
        poop="""
p = lambda *each: each.print()
class N(Ipaddress.IPv4Network): pass
class M(Ipaddress.IPv6Network): pass
class F(Ipaddress.IPv4Interface): pass
class G(Ipaddress.IPv6Interface): pass
n=N("10.0.0.0/30")
p(n.netmask,n.hostmask,n.network_address,n.broadcast_address,n.prefixlen,n.at(1),n.with_netmask,n)
m=M("2001:db8::/126")
p(m.netmask,m.hostmask,m.network_address,m.at(2))
f=F("10.0.0.1/24")
p(f.netmask,f.hostmask,f.network,f.ip,f.with_netmask,f+1)
g=G("::1%z/64")
p(g.netmask,g.hostmask,g.network,g.ip,g.scope_id)
""",
    ),
    "a counter asks a program's get for each count": Pair(
        python="""
from collections import Counter
p = lambda *each: print(each)
class C(Counter):
    def get(self,k,d=None): return 10
class L(Counter):
    def get(self,k,d=None): p("get",k); return super().get(k,d)
c=C("aab"); p(sorted(c.items())); c.update("z"); c.update({"q":2}); c.subtract("a"); c.update(w=3); p(sorted(c.items()))
l=L("ab"); l.update("a"); p(sorted(l.items())); p((l+l)["a"],l==l); l=L({"a":1}); l.update({"a":2}); p(l["a"])
""",
        poop="""
p = lambda *each: each.print()
class C(Counter):
    def get(self,k,d=None): return 10
class L(Counter):
    def get(self,k,d=None):
        p("get",k)
        return super().get(k,d)
c=C("aab")
p(c.items().sorted())
c.update("z")
c.update({"q":2})
c.subtract("a")
c.update(w=3)
p(c.items().sorted())
l=L("ab")
l.update("a")
p(l.items().sorted())
p((l+l).at("a"),l==l)
l=L({"a":1})
l.update({"a":2})
p(l.at("a"))
""",
    ),
    "text is encoded and lines are walked past an override": Pair(
        python="""
import json, io
p = lambda *each: print(each)
class J(json.JSONEncoder):
    def iterencode(self,o,_one_shot=False): return ["<",*super().iterencode(o),">"]
p(J().encode("a"),J().encode([1]))
class B(io.BytesIO):
    def readline(self,*a): return b"mine"
p(list(B(b"a\\nb")),B(b"a\\nb").readlines(),B(b"a").readline())
""",
        poop="""
p = lambda *each: each.print()
class J(Json.JSONEncoder):
    def iterencode(self,o,_one_shot=False): return ["<",*super().iterencode(o),">"]
p(J().encode("a"),J().encode([1]))
class B(Io.BytesIO):
    def readline(self,*a): return b"mine"
p(list(B(b"a\\nb")),B(b"a\\nb").readlines(),B(b"a").readline())
""",
    ),
    "a library object of a program's class is named after it": Pair(
        python="""
import argparse, csv, io, json, socket, textwrap, zipfile
from xml.etree import ElementTree
p = lambda *each: print(each)
class Job(textwrap.TextWrapper): pass
class Rows(csv.DictWriter): pass
class Tool(argparse.ArgumentParser): pass
class Shape(json.JSONEncoder): pass
class Sock(socket.socket): pass
class Tree(ElementTree.ElementTree): pass
class Pack(zipfile.ZipFile): pass

s = Sock()
for made, name in [(Job(), "Job"), (Rows(io.StringIO(), ["a"]), "Rows"), (Tool(prog="x"), "Tool"), (Shape(), "Shape"), (s, "Sock"), (Tree(), "Tree"), (Pack(io.BytesIO(), "w"), "Pack")]:
    p(name in repr(made), "poop" in repr(made))
s.close()
""",
        poop="""
p = lambda *each: each.print()
class Job(Textwrap.TextWrapper): pass
class Rows(Csv.DictWriter): pass
class Tool(Argparse.ArgumentParser): pass
class Shape(Json.JSONEncoder): pass
class Sock(Socket.socket): pass
class Tree(ElementTree.ElementTree): pass
class Pack(Zipfile.ZipFile): pass

s = Sock()
[(Job(), "Job"), (Rows(Io.StringIO(), ["a"]), "Rows"), (Tool(prog="x"), "Tool"), (Shape(), "Shape"), (s, "Sock"), (Tree(), "Tree"), (Pack(Io.BytesIO(), "w"), "Pack")].do(lambda each: p(each.at(0).repr().includes(each.at(1)), each.at(0).repr().includes("poop")))
s.close()
""",
    ),
    "an email message prints its headers as text": Pair(
        python="""
import email.message
from email.message import EmailMessage
p = lambda *each: print(each)
m = EmailMessage()
m["Subject"] = "Ol\\xe1"
m["To"] = "Jos\\xe9 <j@x.org>"
m.set_content("hi")
p(str(m), f"{m}" == str(m))
p(m.as_string())
old = email.message_from_string("A: b\\n\\nc")
p(str(old))
""",
        poop="""
p = lambda *each: each.print()
m = Email.message.EmailMessage()
m.at_put("Subject", "Ol\\xe1")
m.at_put("To", "Jos\\xe9 <j@x.org>")
m.set_content("hi")
p(str(m), f"{m}" == str(m))
p(m.as_string())
old = Email.message_from_string("A: b\\n\\nc")
p(str(old))
""",
    ),
    "a csv reader handed no text raises Csv.Error": Pair(
        python="""
import csv
p = lambda *each: print(each)
for lines in ([1], b"ab", [b"a"]):
    for read in (csv.reader, csv.DictReader):
        try: list(read(lines))
        except csv.Error as e: p(type(e).__name__)
""",
        poop="""
p = lambda *each: each.print()
[[1], b"ab", [b"a"]].do(lambda lines: [Csv.reader, Csv.DictReader].do(lambda read: Try(lambda: list(read(lines))).except_(Csv.Error, lambda e: p(e.class_name())).run()))
""",
    ),
    "an empty mailbox is false": Pair(
        python="""
import mailbox, os, tempfile
p = lambda *each: print(each)
with tempfile.TemporaryDirectory() as d:
    for kind in (mailbox.mbox, mailbox.MH, mailbox.Maildir):
        box = kind(os.path.join(d, kind.__name__))
        p(bool(box), len(box))
        box.add("A: 1\\n\\nb")
        p(bool(box), len(box))
""",
        poop="""
p = lambda *each: each.print()
class Check:
    def box(self, d, kind):
        box = kind(Os.path.join(d, kind.name()))
        p(bool(box), box.len())
        box.add("A: 1\\n\\nb")
        p(bool(box), box.len())

    def all(self, d): [Mailbox.mbox, Mailbox.MH, Mailbox.Maildir].do(lambda kind: self.box(d, kind))

With(lambda: Tempfile.TemporaryDirectory()).do(Check().all)
""",
    ),
    "an xml-rpc binary prints its bytes as text": Pair(
        python="""
import xmlrpc.client
p = lambda *each: print(each)
b = xmlrpc.client.Binary(b"caf\\xe9")
d = xmlrpc.client.DateTime("20200101T00:00:00")
p(str(b), f"{b}", str(d), "<DateTime '20200101T00:00:00'" in repr(d))
""",
        poop="""
p = lambda *each: each.print()
b = Xmlrpc.client.Binary(b"caf\\xe9")
d = Xmlrpc.client.DateTime("20200101T00:00:00")
p(str(b), f"{b}", str(d), d.repr().includes("<DateTime '20200101T00:00:00'"))
""",
    ),
    "an archive whose body fails is left without its end, and a closed one is not entered": Pair(
        python="""
import os, tarfile, tempfile
p = lambda *each: print(each)
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "a.tar")
    try:
        with tarfile.open(path, "w") as tar: raise ValueError("x")
    except ValueError as e: p(type(e).__name__, os.path.getsize(path))
    with tarfile.open(path, "w") as tar: pass
    p(os.path.getsize(path) > 0)
    try:
        with tar: p("entered")
    except OSError as e: p(type(e).__name__)
""",
        poop="""
p = lambda *each: each.print()
class Check:
    def all(self, d):
        path = Os.path.join(d, "a.tar")
        Try(lambda: With(lambda: Tarfile.open(path, "w")).do(lambda tar: ValueError.raise_("x"))).except_(ValueError, lambda e: p(e.class_name(), Os.path.getsize(path))).run()
        tar = Tarfile.open(path, "w")
        With(lambda: tar).do(lambda _: None)
        p(Os.path.getsize(path) > 0)
        Try(lambda: With(lambda: tar).do(lambda _: p("entered"))).except_(OSError, lambda e: p(e.class_name())).run()

With(lambda: Tempfile.TemporaryDirectory()).do(Check().all)
""",
    ),
    "a named temporary file kept on close is deleted at the end of its With": Pair(
        python="""
import os, tempfile
p = lambda *each: print(each)
with tempfile.NamedTemporaryFile(delete_on_close=False) as f:
    name = f.name
    f.close()
    p(os.path.exists(name))
p(os.path.exists(name))
""",
        poop="""
p = lambda *each: each.print()
class Check:
    def body(self, f):
        self.name_ = f.name
        f.close()
        p(Os.path.exists(self.name_))

check = Check()
With(lambda: Tempfile.NamedTemporaryFile(delete_on_close=False)).do(check.body)
p(Os.path.exists(check.name_))
""",
    ),
    "a toml parse_float answers neither a dict nor a list": Pair(
        python="""
import tomllib
p = lambda *each: print(each)
for answer in ({}, []):
    try: p(tomllib.loads("a = 1.5", parse_float=lambda text: answer))
    except ValueError as e: p(type(e).__name__, e.args)
""",
        poop="""
p = lambda *each: each.print()
[{}, []].do(lambda answer: Try(lambda: p(Tomllib.loads("a = 1.5", parse_float=lambda text: answer))).except_(ValueError, lambda e: p(e.class_name(), e.args)).run())
""",
    ),
    "text no encoding carries is a UnicodeEncodeError in sqlite and in a property list": Pair(
        python="""
import plistlib, sqlite3
p = lambda *each: print(each)
text = "a\\ud8ff"
c = sqlite3.connect(":memory:")
for run in (lambda: c.execute("select ?", (text,)), lambda: c.execute(text), lambda: plistlib.dumps(text), lambda: plistlib.loads(text)):
    try: run()
    except ValueError as e: p(type(e).__name__)
""",
        poop="""
p = lambda *each: each.print()
text = "a\\ud8ff"
c = Sqlite3.connect(":memory:")
[lambda: c.execute("select ?", (text,)), lambda: c.execute(text), lambda: Plistlib.dumps(text), lambda: Plistlib.loads(text)].do(lambda run: Try(run).except_(ValueError, lambda e: p(e.class_name())).run())
""",
    ),
    "a cookie compares with a dict, and takes pairs": Pair(
        python="""
import http.cookies
p = lambda *each: print(each)
m = http.cookies.SimpleCookie("a=1")["a"]
p(m == dict(m), dict(m) == m, m != dict(m), m == {}, m == 1)
m.update([("path", "/x")])
p(m.OutputString())
jar = http.cookies.SimpleCookie()
jar.update([("b", 2)])
p(jar["b"])
""",
        poop="""
p = lambda *each: each.print()
m = Http.cookies.SimpleCookie("a=1").at("a")
p(m == dict(m), dict(m) == m, m != dict(m), m == {}, m == 1)
m.update([("path", "/x")])
p(m.OutputString())
jar = Http.cookies.SimpleCookie()
jar.update([("b", 2)])
p(jar.at("b"))
""",
    ),
    "a configuration compares with a dict of its sections": Pair(
        python="""
import configparser
p = lambda *each: print(each)
c = configparser.ConfigParser()
c.read_string("[a]\\nx = 1\\n")
p(c == {"DEFAULT": c["DEFAULT"], "a": c["a"]}, {"DEFAULT": {}, "a": c["a"]} == c, c == {"a": c["a"]})
""",
        poop="""
p = lambda *each: each.print()
c = Configparser.ConfigParser()
c.read_string("[a]\\nx = 1\\n")
p(c == {"DEFAULT": c.at("DEFAULT"), "a": c.at("a")}, {"DEFAULT": {}, "a": c.at("a")} == c, c == {"a": c.at("a")})
""",
    ),
    "an executor hands a block any argument name": Pair(
        python="""
from concurrent.futures import ThreadPoolExecutor
p = lambda *each: print(each)
with ThreadPoolExecutor(1) as pool:
    p(pool.submit(lambda *a, **k: (a, sorted(k)), 1, self=2, fn=3).result())
""",
        poop="""
p = lambda *each: each.print()
With(lambda: Concurrent.futures.ThreadPoolExecutor(1)).do(lambda pool: p(pool.submit(lambda *a, **k: (a, k.sorted()), 1, self=2, fn=3).result()))
""",
    ),
    "a mailbox updates every message it has, whatever key it lacks": Pair(
        python="""
import mailbox, os, tempfile
p = lambda *each: print(each)
with tempfile.TemporaryDirectory() as d:
    box = mailbox.mbox(os.path.join(d, "m"))
    key = box.add("A: 1\\n\\nold\\n")
    try: box.update([(99, "A: 2\\n\\nx\\n"), (key, "A: 1\\n\\nnew\\n")])
    except KeyError as e: p(e.args)
    p(box.get_string(key), len(box))
""",
        poop="""
p = lambda *each: each.print()
class Check:
    def all(self, d):
        box = Mailbox.mbox(Os.path.join(d, "m"))
        key = box.add("A: 1\\n\\nold\\n")
        Try(lambda: box.update([(99, "A: 2\\n\\nx\\n"), (key, "A: 1\\n\\nnew\\n")])).except_(KeyError, lambda e: p(e.args)).run()
        p(box.get_string(key), box.len())

With(lambda: Tempfile.TemporaryDirectory()).do(Check().all)
""",
    ),
    "an argument no keyword could spell is shown in a dict": Pair(
        python="""
import argparse
p = lambda *each: print(each)
parser = argparse.ArgumentParser()
parser.add_argument("in-file")
parser.add_argument("--size", type=int)
args = parser.parse_args(["a.txt", "--size", "3"])
p(args, repr(args), argparse.Namespace())
""",
        poop="""
p = lambda *each: each.print()
parser = Argparse.ArgumentParser()
parser.add_argument("in-file")
parser.add_argument("--size", type=int)
args = parser.parse_args(["a.txt", "--size", "3"])
p(args, args.repr(), Argparse.Namespace())
""",
    ),
    "a socket subclass has its own arguments, and sendto takes flags": Pair(
        python="""
import os, socket, tempfile
p = lambda *each: print(each)
class Tagged(socket.socket):
    def __init__(self, tag):
        super().__init__(socket.AF_INET, socket.SOCK_DGRAM)
        self.tag = tag
a = Tagged("t"); b = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
b.bind(("127.0.0.1", 0)); b.settimeout(5)
p(a.tag, a.sendto(b"hi", 0, b.getsockname()), b.recv(10))
a.close(); b.close()
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "s").encode()
    c = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM); c.bind(path); c.settimeout(5)
    e = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    p(e.sendto(b"yo", path), c.recv(10))
    c.close(); e.close()
""",
        poop="""
p = lambda *each: each.print()
class Tagged(Socket.socket):
    def __init__(self, tag):
        super().__init__(Socket.AF_INET, Socket.SOCK_DGRAM)
        self.tag = tag
a = Tagged("t"); b = Socket.socket(Socket.AF_INET, Socket.SOCK_DGRAM)
b.bind(("127.0.0.1", 0)); b.settimeout(5)
p(a.tag, a.sendto(b"hi", 0, b.getsockname()), b.recv(10))
a.close(); b.close()
class Check:
    def all(self, d):
        path = Os.path.join(d, "s").encode()
        c = Socket.socket(Socket.AF_UNIX, Socket.SOCK_DGRAM); c.bind(path); c.settimeout(5)
        e = Socket.socket(Socket.AF_UNIX, Socket.SOCK_DGRAM)
        p(e.sendto(b"yo", path), c.recv(10))
        c.close(); e.close()

With(lambda: Tempfile.TemporaryDirectory()).do(Check().all)
""",
    ),
    "an executor and a future subclass have their own arguments": Pair(
        python="""
from concurrent import futures
p = lambda *each: print(each)
class Named(futures.ThreadPoolExecutor):
    def __init__(self, tag, *, n):
        self.tag = tag
        super().__init__(max_workers=n)
class Kept(futures.Future):
    def __init__(self, x):
        super().__init__()
        self.x = x
with Named("a", n=2) as e: p(e.tag, e.submit(lambda: 5).result())
f = Kept(3); f.set_result(4); p(f.x, f.result())
""",
        poop="""
p = lambda *each: each.print()
class Named(Concurrent.futures.ThreadPoolExecutor):
    def __init__(self, tag, *, n):
        self.tag = tag
        super().__init__(max_workers=n)
class Kept(Concurrent.futures.Future):
    def __init__(self, x):
        super().__init__()
        self.x = x
With(lambda: Named("a", n=2)).do(lambda e: p(e.tag, e.submit(lambda: 5).result()))
f = Kept(3); f.set_result(4); p(f.x, f.result())
""",
    ),
    "a pickler and an unpickler subclass have their own arguments": Pair(
        python="""
import io, pickle
p = lambda *each: print(each)
class Out(pickle.Pickler):
    def __init__(self, tag, file):
        super().__init__(file, 2)
        self.tag = tag
class In(pickle.Unpickler):
    def __init__(self, tag, file):
        super().__init__(file)
        self.tag = tag
f = io.BytesIO(); o = Out("o", f); o.dump([1, "a"]); f.seek(0)
i = In("i", f); p(o.tag, i.tag, i.load())
""",
        poop="""
p = lambda *each: each.print()
class Out(Pickle.Pickler):
    def __init__(self, tag, file):
        super().__init__(file, 2)
        self.tag = tag
class In(Pickle.Unpickler):
    def __init__(self, tag, file):
        super().__init__(file)
        self.tag = tag
f = Io.BytesIO(); o = Out("o", f); o.dump([1, "a"]); f.seek(0)
i = In("i", f); p(o.tag, i.tag, i.load())
""",
    ),
    "select, poll and epoll watch an object with a fileno": Pair(
        python="""
import os, select
p = lambda *each: print(each)
class Watched:
    def __init__(self, n): self.n = n
    def fileno(self): return self.n
r, w = os.pipe(); one = Watched(w)
p([each is one for each in select.select([Watched(r)], [one], [], 0)[1]])
poll = select.poll(); poll.register(one); p(len(poll.poll(0))); poll.unregister(one); p(poll.poll(0))
epoll = select.epoll(); epoll.register(one, select.EPOLLOUT); p(len(epoll.poll(0)))
epoll.modify(one, 0); p(len(epoll.poll(0))); epoll.unregister(one); epoll.close()
""",
        poop="""
p = lambda *each: each.print()
class Watched:
    def __init__(self, n): self.n = n
    def fileno(self): return self.n
r, w = Os.pipe(); one = Watched(w)
p(list(Select.select([Watched(r)], [one], [], 0).at(1).map(lambda each: each.is_identical(one))))
poll = Select.poll(); poll.register(one); p(poll.poll(0).len()); poll.unregister(one); p(poll.poll(0))
epoll = Select.epoll(); epoll.register(one, Select.EPOLLOUT); p(epoll.poll(0).len())
epoll.modify(one, 0); p(epoll.poll(0).len()); epoll.unregister(one); epoll.close()
""",
    ),
    "a file answers its descriptor, and what takes one takes it": Pair(
        python="""
import io, mmap, os
p = lambda *each: print(each)
def t(f):
    try: p(f())
    except Exception as e: p(type(e).__name__, getattr(e, "errno", None))
os.makedirs("top/sub"); f = open("top/a.txt", "w+b"); f.write(b"hello"); f.flush()
p(f.fileno() == f.fileno(), os.fstat(f.fileno()).st_size, os.path.getsize(f.fileno()), os.path.exists(f.fileno()), os.path.isfile(f.fileno()), os.path.isdir(f.fileno()))
g = open("top/a.txt"); p(os.path.sameopenfile(f.fileno(), g.fileno()), os.path.samestat(os.stat("top"), os.fstat(f.fileno())), os.path.samefile("top/a.txt", g.fileno()))
m = mmap.mmap(f.fileno(), 0); m[0] = 72; m.close(); p(g.read()); g.close(); t(g.fileno); t(io.StringIO().fileno); t(io.BytesIO().fileno); t(lambda: mmap.mmap(999, 4)); t(lambda: mmap.mmap(-2, 4)); t(lambda: os.path.exists(999)); t(lambda: os.path.getsize(999))
""",
        poop="""
p = lambda *each: each.print()
t = lambda f: Try(lambda: p(f())).except_(Exception, lambda e: p(e.kind().name(), e.get_attr("errno", None))).run()
Os.makedirs("top/sub"); f = Path("top/a.txt").open("w+b"); f.write(b"hello"); f.flush()
p(f.fileno() == f.fileno(), Os.fstat(f.fileno()).st_size, Os.path.getsize(f.fileno()), Os.path.exists(f.fileno()), Os.path.isfile(f.fileno()), Os.path.isdir(f.fileno()))
g = Path("top/a.txt").open(); p(Os.path.sameopenfile(f.fileno(), g.fileno()), Os.path.samestat(Os.stat("top"), Os.fstat(f.fileno())), Os.path.samefile("top/a.txt", g.fileno()))
m = Mmap.mmap(f.fileno(), 0); m.at_put(0, 72); m.close(); p(g.read()); g.close(); t(g.fileno); t(Io.StringIO().fileno); t(Io.BytesIO().fileno); t(lambda: Mmap.mmap(999, 4)); t(lambda: Mmap.mmap(-2, 4)); t(lambda: Os.path.exists(999)); t(lambda: Os.path.getsize(999))
""",
    ),
    "a directory's descriptor is where a relative path starts": Pair(
        python="""
import glob, os, shutil
p = lambda *each: print(each)
def t(f):
    try: p(f())
    except Exception as e: p(type(e).__name__, getattr(e, "errno", None))
os.makedirs("top/sub"); open("top/a.txt", "w").close(); top = os.open("top", os.O_RDONLY)
p(sorted(glob.glob("*", dir_fd=top)), list(glob.iglob("*.txt", dir_fd=top)), glob.glob("*", dir_fd=999), sorted(os.listdir(top)))
os.mkdir("made", dir_fd=top); os.rename("made", "moved", src_dir_fd=top, dst_dir_fd=top); p(sorted(os.listdir("top")))
fd = os.open("n.txt", os.O_CREAT | os.O_WRONLY, dir_fd=top); os.close(fd); os.remove("n.txt", dir_fd=top); shutil.chown("a.txt", os.getuid(), dir_fd=top); shutil.rmtree("moved", dir_fd=top); p(sorted(os.listdir("top")))
t(lambda: shutil.rmtree("nope", dir_fd=999)); t(lambda: os.mkdir("x", dir_fd=999))
""",
        poop="""
p = lambda *each: each.print()
t = lambda f: Try(lambda: p(f())).except_(Exception, lambda e: p(e.kind().name(), e.get_attr("errno", None))).run()
Os.makedirs("top/sub"); Path("top/a.txt").touch(); top = Os.open("top", Os.O_RDONLY)
p(Glob.glob("*", dir_fd=top).sorted(), list(Glob.iglob("*.txt", dir_fd=top)), Glob.glob("*", dir_fd=999), Os.listdir(top).sorted())
Os.mkdir("made", dir_fd=top); Os.rename("made", "moved", src_dir_fd=top, dst_dir_fd=top); p(Os.listdir("top").sorted())
fd = Os.open("n.txt", Os.O_CREAT | Os.O_WRONLY, dir_fd=top); Os.close(fd); Os.remove("n.txt", dir_fd=top); Shutil.chown("a.txt", Os.getuid(), dir_fd=top); Shutil.rmtree("moved", dir_fd=top); p(Os.listdir("top").sorted())
t(lambda: Shutil.rmtree("nope", dir_fd=999)); t(lambda: Os.mkdir("x", dir_fd=999))
""",
    ),
    "a signal is written to a descriptor, and sent through one": Pair(
        python="""
import os, signal
p = lambda *each: print(each)
def t(f):
    try: p(f())
    except Exception as e: p(type(e).__name__, getattr(e, "errno", None))
r, w = os.pipe(); t(lambda: signal.set_wakeup_fd(w)); os.set_blocking(w, False); p(signal.set_wakeup_fd(w))
signal.signal(signal.SIGUSR1, lambda s, f: p("got", s)); me = os.pidfd_open(os.getpid()); p(signal.pidfd_send_signal(me, signal.SIGUSR1)); p(list(os.read(r, 9)) == [signal.SIGUSR1])
p(signal.set_wakeup_fd(-1, warn_on_full_buffer=False) == w); t(lambda: signal.set_wakeup_fd(999)); t(lambda: signal.pidfd_send_signal(me, 0, None, 1 << 30))
""",
        poop="""
p = lambda *each: each.print()
t = lambda f: Try(lambda: p(f())).except_(Exception, lambda e: p(e.kind().name(), e.get_attr("errno", None))).run()
r, w = Os.pipe(); t(lambda: Signal.set_wakeup_fd(w)); Os.set_blocking(w, False); p(Signal.set_wakeup_fd(w))
Signal.signal(Signal.SIGUSR1, lambda s, f: p("got", s)); me = Os.pidfd_open(Os.getpid()); p(Signal.pidfd_send_signal(me, Signal.SIGUSR1)); p(list(Os.read(r, 9)) == [Signal.SIGUSR1])
p(Signal.set_wakeup_fd(-1, warn_on_full_buffer=False) == w); t(lambda: Signal.set_wakeup_fd(999)); t(lambda: Signal.pidfd_send_signal(me, 0, None, 1 << 30))
""",
    ),
    "a pipe and a process answer their descriptors": Pair(
        python="""
import multiprocessing, select
p = lambda *each: print(each)
def t(f):
    try: p(f())
    except Exception as e: p(type(e).__name__, getattr(e, "errno", None))
a, b = multiprocessing.Pipe(); buf = bytearray(8); b.send_bytes(b"abc"); p(a.recv_bytes_into(buf, 2), buf)
b.send_bytes(b"abcdefghi")
try: a.recv_bytes_into(buf)
except multiprocessing.BufferTooShort as e: p(e.args[0])
t(lambda: a.recv_bytes_into(buf, -1)); t(lambda: a.recv_bytes_into(buf, 9)); p(select.select([a], [], [], 0)[0] == []); b.send("x"); p(select.select([a], [], [], 0)[0] == [a]); a.close(); t(a.fileno)
q = multiprocessing.get_context("fork").Process(target=lambda: None); t(lambda: q.sentinel); q.start(); p(select.select([q.sentinel], [], [], 9)[0] == [q.sentinel]); q.join(); q.close(); t(lambda: q.sentinel)
""",
        poop="""
p = lambda *each: each.print()
t = lambda f: Try(lambda: p(f())).except_(Exception, lambda e: p(e.kind().name(), e.get_attr("errno", None))).run()
a, b = Multiprocessing.Pipe(); buf = bytearray(8); b.send_bytes(b"abc"); p(a.recv_bytes_into(buf, 2), buf)
b.send_bytes(b"abcdefghi")
Try(lambda: a.recv_bytes_into(buf)).except_(Multiprocessing.BufferTooShort, lambda e: p(e.args.at(0))).run()
t(lambda: a.recv_bytes_into(buf, -1)); t(lambda: a.recv_bytes_into(buf, 9)); p(Select.select([a], [], [], 0).at(0) == []); b.send("x"); p(Select.select([a], [], [], 0).at(0) == [a]); a.close(); t(a.fileno)
q = Multiprocessing.get_context("fork").Process(target=lambda: None); t(lambda: q.sentinel); q.start(); p(Select.select([q.sentinel], [], [], 9).at(0) == [q.sentinel]); q.join(); q.close(); t(lambda: q.sentinel)
""",
    ),
    "a socket is a program's output, and a response has a descriptor": Pair(
        python="""
import os, pathlib, socket, subprocess, urllib.request
p = lambda *each: print(each)
pathlib.Path("top").mkdir(); pathlib.Path("top/a.txt").write_text("hello")
c, d = socket.socketpair(); subprocess.run(["echo", "hi"], stdout=c); p(d.recv(9))
u = urllib.request.urlopen(pathlib.Path("top/a.txt").resolve().as_uri()); p(os.fstat(u.fileno()).st_size)
""",
        poop="""
p = lambda *each: each.print()
Path("top").mkdir(); Path("top/a.txt").write_text("hello")
c, d = Socket.socketpair(); Subprocess.run(["echo", "hi"], stdout=c); p(d.recv(9))
u = Urllib.request.urlopen(Path("top/a.txt").resolve().as_uri()); p(Os.fstat(u.fileno()).st_size)
""",
    ),
    "a file answers the file under it, and what it read ahead": Pair(
        python="""
import pathlib
p = lambda *each: print(each)
def t(f):
    try: p(f())
    except Exception as e: p(type(e).__name__, str(e) if not isinstance(e, AttributeError) else "")
path = pathlib.Path("a.txt"); path.write_bytes(b"one\\r\\ntwo\\nthree")
f = path.open(encoding="utf-8", errors="replace"); p(f.errors, f.newlines, f.line_buffering, f.write_through)
p(f.buffer is f.buffer, f.buffer.peek(3)[:3], f.buffer.read1(4)); t(lambda: f.raw); t(lambda: f.peek(1)); t(lambda: f.read1(1))
f.read(); p(f.newlines); b = f.detach(); p(b.read(), b.tell()); t(f.read); t(f.detach); t(lambda: f.closed); t(lambda: f.encoding); t(lambda: f.name); t(lambda: f.buffer); t(lambda: f.errors); t(f.close); t(f.flush)
b.seek(0); r = b.raw; buf = bytearray(3); p(b.readinto1(buf), buf, r is b.raw, r.closefd); t(lambda: r.peek(1)); r.seek(0); p(r.readall()); r2 = b.detach(); p(r2 is r, r2.closed); t(b.read); t(lambda: b.closed); t(b.detach); r.seek(1); p(r.read(2)); r.close(); t(r.readall); t(lambda: r.detach())
""",
        poop="""
p = lambda *each: each.print()
t = lambda f: Try(lambda: p(f())).except_(Exception, lambda e: p(e.kind().name(), e.is_instance(AttributeError).if_true_if_false(lambda: "", lambda: e.message()))).run()
path = Path("a.txt"); path.write_bytes(b"one\\r\\ntwo\\nthree")
f = path.open(encoding="utf-8", errors="replace"); p(f.errors, f.newlines, f.line_buffering, f.write_through)
p(f.buffer.is_identical(f.buffer), f.buffer.peek(3).slice(0, 3), f.buffer.read1(4)); t(lambda: f.raw); t(lambda: f.peek(1)); t(lambda: f.read1(1))
f.read(); p(f.newlines); b = f.detach(); p(b.read(), b.tell()); t(f.read); t(f.detach); t(lambda: f.closed); t(lambda: f.encoding); t(lambda: f.name); t(lambda: f.buffer); t(lambda: f.errors); t(f.close); t(f.flush)
b.seek(0); r = b.raw; buf = bytearray(3); p(b.readinto1(buf), buf, r.is_identical(b.raw), r.closefd); t(lambda: r.peek(1)); r.seek(0); p(r.readall()); r2 = b.detach(); p(r2.is_identical(r), r2.closed); t(b.read); t(lambda: b.closed); t(b.detach); r.seek(1); p(r.read(2)); r.close(); t(r.readall); t(lambda: r.detach())
""",
    ),
    "a file of text is configured again": Pair(
        python="""
import pathlib
p = lambda *each: print(each)
def t(f):
    try: p(f())
    except Exception as e: p(type(e).__name__, str(e) if not isinstance(e, AttributeError) else "")
path = pathlib.Path("a.txt"); path.write_bytes(b"one\\r\\ntwo\\nthree")
g = path.open(); p(g.reconfigure(encoding="latin-1", errors="ignore", newline="", line_buffering=True, write_through=True)); p(g.encoding, g.errors, g.line_buffering, g.write_through, repr(g.read())); t(lambda: g.reconfigure(encoding="utf-8")); g.close()
g = path.open(newline=""); g.reconfigure(newline=None); p(repr(g.read()), g.newlines); g.close(); t(lambda: g.reconfigure(errors="x"))
w = path.open("wb"); t(lambda: w.peek(1)); t(lambda: w.errors); t(lambda: w.newlines); t(lambda: w.line_buffering); t(lambda: w.buffer); w.raw.write(b"q"); w.write(b"z"); w.close(); p(path.read_bytes())
""",
        poop="""
p = lambda *each: each.print()
t = lambda f: Try(lambda: p(f())).except_(Exception, lambda e: p(e.kind().name(), e.is_instance(AttributeError).if_true_if_false(lambda: "", lambda: e.message()))).run()
path = Path("a.txt"); path.write_bytes(b"one\\r\\ntwo\\nthree")
g = path.open(); p(g.reconfigure(encoding="latin-1", errors="ignore", newline="", line_buffering=True, write_through=True)); p(g.encoding, g.errors, g.line_buffering, g.write_through, g.read().repr()); t(lambda: g.reconfigure(encoding="utf-8")); g.close()
g = path.open(newline=""); g.reconfigure(newline=None); p(g.read().repr(), g.newlines); g.close(); t(lambda: g.reconfigure(errors="x"))
w = path.open("wb"); t(lambda: w.peek(1)); t(lambda: w.errors); t(lambda: w.newlines); t(lambda: w.line_buffering); t(lambda: w.buffer); w.raw.write(b"q"); w.write(b"z"); w.close(); p(path.read_bytes())
""",
    ),
    "a stream in memory is under a file of text": Pair(
        python="""
import io
p = lambda *each: print(each)
def t(f):
    try: p(f())
    except Exception as e: p(type(e).__name__, str(e) if not isinstance(e, AttributeError) else "")
m = io.BytesIO(b"ab\\ncd"); x = io.TextIOWrapper(m, encoding="ascii"); p(x.buffer is m, x.read(), x.detach() is m, m.getvalue()); t(m.detach); t(io.StringIO().detach); t(lambda: io.StringIO().errors); t(lambda: io.StringIO().buffer); t(lambda: m.peek(1)); t(lambda: m.raw); t(lambda: io.StringIO().write_through); t(lambda: io.StringIO().reconfigure())
class Mine(io.BytesIO): pass
n = Mine(b"k"); x = io.TextIOWrapper(n); p(x.buffer is n); x.detach()
""",
        poop="""
p = lambda *each: each.print()
t = lambda f: Try(lambda: p(f())).except_(Exception, lambda e: p(e.kind().name(), e.is_instance(AttributeError).if_true_if_false(lambda: "", lambda: e.message()))).run()
m = Io.BytesIO(b"ab\\ncd"); x = Io.TextIOWrapper(m, encoding="ascii"); p(x.buffer.is_identical(m), x.read(), x.detach().is_identical(m), m.getvalue()); t(m.detach); t(Io.StringIO().detach); t(lambda: Io.StringIO().errors); t(lambda: Io.StringIO().buffer); t(lambda: m.peek(1)); t(lambda: m.raw); t(lambda: Io.StringIO().write_through); t(lambda: Io.StringIO().reconfigure())
class Mine(Io.BytesIO): pass
n = Mine(b"k"); x = Io.TextIOWrapper(n); p(x.buffer.is_identical(n)); x.detach()
""",
    ),
    "a file of gzip's and of tempfile's answers as Python's": Pair(
        python="""
import gzip, tempfile
p = lambda *each: print(each)
def t(f):
    try: p(f())
    except Exception as e: p(type(e).__name__, str(e) if not isinstance(e, AttributeError) else "")
z = gzip.open("a.gz", "wt"); z.write("hey"); z.close(); z = gzip.open("a.gz"); p(z.peek(2)[:2], z.read1(1), z.read()); t(lambda: z.raw); t(z.detach); z.close(); z = gzip.open("a.gz", "rt"); p(z.buffer.read()); z.close()
h = tempfile.NamedTemporaryFile("w+"); h.write("t"); h.flush(); p(h.buffer.tell(), h.errors); h.close(); h = tempfile.SpooledTemporaryFile(); h.write(b"abc"); h.seek(0); p(h.read1(2)); t(lambda: h.peek(1)); h.close(); h = tempfile.SpooledTemporaryFile(mode="w+"); p(h.errors, h.newlines); t(lambda: h.buffer); h.close()
""",
        poop="""
p = lambda *each: each.print()
t = lambda f: Try(lambda: p(f())).except_(Exception, lambda e: p(e.kind().name(), e.is_instance(AttributeError).if_true_if_false(lambda: "", lambda: e.message()))).run()
z = Gzip.open("a.gz", "wt"); z.write("hey"); z.close(); z = Gzip.open("a.gz"); p(z.peek(2).slice(0, 2), z.read1(1), z.read()); t(lambda: z.raw); t(z.detach); z.close(); z = Gzip.open("a.gz", "rt"); p(z.buffer.read()); z.close()
h = Tempfile.NamedTemporaryFile("w+"); h.write("t"); h.flush(); p(h.buffer.tell(), h.errors); h.close(); h = Tempfile.SpooledTemporaryFile(); h.write(b"abc"); h.seek(0); p(h.read1(2)); t(lambda: h.peek(1)); h.close(); h = Tempfile.SpooledTemporaryFile(mode="w+"); p(h.errors, h.newlines); t(lambda: h.buffer); h.close()
""",
    ),
    "standard output is written as bytes and configured again": Pair(
        python="""
import sys, io, contextlib
p = lambda *each: print(each)
sys.stdout.reconfigure(errors="backslashreplace", line_buffering=True); p(sys.stdout.errors, sys.stdout.line_buffering)
p(sys.stdout.buffer is sys.stdout.buffer)
with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO())) as out: sys.stdout.buffer.write(b"raw")
p(out.buffer.getvalue())
""",
        poop="""
p = lambda *each: each.print()
Sys.stdout.reconfigure(errors="backslashreplace", line_buffering=True); p(Sys.stdout.errors, Sys.stdout.line_buffering)
p(Sys.stdout.buffer.is_identical(Sys.stdout.buffer))
out = Io.TextIOWrapper(Io.BytesIO())
With(lambda: Contextlib.redirect_stdout(out)).do(lambda _: Sys.stdout.buffer.write(b"raw"))
p(out.buffer.getvalue())
""",
    ),
    "an enum is checked by unique and by verify": Pair(
        python="""
import enum
from enum import *
p = lambda *each: print(each)
def t(f):
    try: p(f())
    except Exception as e: p(type(e).__name__, "" if isinstance(e, AttributeError) else str(e))
v = lambda check, kind, names: t(lambda: verify(check)(kind("V", names)).__name__)
t(lambda: unique(Enum("V", {"A": 1, "B": 1, "C": 2, "D": 1}))); t(lambda: unique(Flag("V", "A B")).__name__)
v(UNIQUE, Enum, {"A": 1, "B": 1}); v(UNIQUE, IntEnum, {"A": 1, "B": 2})
v(CONTINUOUS, Enum, {"A": 1, "B": 4}); v(CONTINUOUS, IntEnum, {"A": 1, "B": 3}); v(CONTINUOUS, Enum, {"A": 2, "B": 1}); v(CONTINUOUS, Enum, {"A": 7})
v(CONTINUOUS, Enum, {"A": "a", "B": "c"}); v(CONTINUOUS, Enum, {"A": 1.5, "B": 4.0})
v(CONTINUOUS, Flag, {"A": 1, "B": 8}); v(CONTINUOUS, IntFlag, {"A": 1, "B": 2})
v(NAMED_FLAGS, Flag, {"A": 1, "B": 2, "C": 15}); v(NAMED_FLAGS, IntFlag, {"A": 1, "C": 7, "D": 9}); v(NAMED_FLAGS, Flag, {"A": 1, "B": 2, "C": 3})
v("other", Enum, {"A": 1, "B": 1})
t(lambda: unique(5)); t(lambda: verify(UNIQUE)(5));
@verify(UNIQUE, CONTINUOUS)
@unique
class Ok(IntEnum):
    A = auto()
    B = auto()
p(Ok.B + 1, str(UNIQUE), UNIQUE.name, EnumCheck("one name per value") is UNIQUE, len(EnumCheck), verify(UNIQUE, CONTINUOUS).checks[1] is CONTINUOUS)
""",
        poop="""
p = lambda *each: each.print()
t = lambda f: Try(lambda: p(f())).except_(Exception, lambda e: p(e.kind().name(), e.is_instance(AttributeError).if_true_if_false(lambda: "", lambda: e.message()))).run()
v = lambda check, kind, names: t(lambda: Enum.verify(check)(kind("V", names)).name())
t(lambda: Enum.unique(Enum("V", {"A": 1, "B": 1, "C": 2, "D": 1}))); t(lambda: Enum.unique(Flag("V", "A B")).name())
v(Enum.UNIQUE, Enum, {"A": 1, "B": 1}); v(Enum.UNIQUE, IntEnum, {"A": 1, "B": 2})
v(Enum.CONTINUOUS, Enum, {"A": 1, "B": 4}); v(Enum.CONTINUOUS, IntEnum, {"A": 1, "B": 3}); v(Enum.CONTINUOUS, Enum, {"A": 2, "B": 1}); v(Enum.CONTINUOUS, Enum, {"A": 7})
v(Enum.CONTINUOUS, Enum, {"A": "a", "B": "c"}); v(Enum.CONTINUOUS, Enum, {"A": 1.5, "B": 4.0})
v(Enum.CONTINUOUS, Flag, {"A": 1, "B": 8}); v(Enum.CONTINUOUS, IntFlag, {"A": 1, "B": 2})
v(Enum.NAMED_FLAGS, Flag, {"A": 1, "B": 2, "C": 15}); v(Enum.NAMED_FLAGS, IntFlag, {"A": 1, "C": 7, "D": 9}); v(Enum.NAMED_FLAGS, Flag, {"A": 1, "B": 2, "C": 3})
v("other", Enum, {"A": 1, "B": 1})
t(lambda: Enum.unique(5)); t(lambda: Enum.verify(Enum.UNIQUE)(5))
@Enum.verify(Enum.UNIQUE, Enum.CONTINUOUS)
@Enum.unique
class Ok(IntEnum):
    A = auto()
    B = auto()
p(Ok.B + 1, str(Enum.UNIQUE), Enum.UNIQUE.name, Enum.EnumCheck("one name per value").is_identical(Enum.UNIQUE), Enum.EnumCheck.len(), Enum.verify(Enum.UNIQUE, Enum.CONTINUOUS).checks.at(1).is_identical(Enum.CONTINUOUS))
""",
    ),
    "a class body says what is a member of an enum": Pair(
        python="""
from enum import *
p = lambda *each: print(each)
class C(Enum):
    X = 1
    Z = member((auto(), "z"))
    LIMIT = nonmember(0.5)
    PAIR = nonmember((1, 2))
    M = member((3, "a"))
    double = member(lambda x: x * 2)
    @member
    def go(x): return x + 7
    @member
    @staticmethod
    def st(x): return x - 1
    @member
    def walk():
        yield 1
        yield 2
    @member
    class In:
        q = 3
    @nonmember
    class Out:
        q = 4
    @nonmember
    def plain(self): return self.name + "!"
p([m.name for m in C], C.Z.value, C.LIMIT, C.X.LIMIT, C.PAIR, C.M.value)
p(C.double.value(4), C.go.value(1), C.st.value(1), list(C.walk.value()), C.In.value.q, C.Out.q, C.X.plain(), C.M.plain())
class F(Flag):
    R = member(1)
    W = auto()
    N = nonmember(9)
    Z = member(auto())
p([m.name for m in F], F.N, F.Z.value, str(F.R | F.W))
class S(str, Enum):
    A = member("a")
    B = nonmember("b")
p(S.A + "x", S.B, len(S), member(5).value, nonmember(6).value)
class Base(Enum):
    k = nonmember(3)
class Sub(Base):
    q = 1
p(Base.k, Sub.k, Sub.q.k, len(Sub))
class Role(Enum):
    member = "m"
    unique = "u"
p(str(Role.member), Role.unique.value, str(Role.member.unique), str(Role("m")), hasattr(C, "unique"), hasattr(Flag, "verify"))
""",
        poop="""
p = lambda *each: each.print()
class C(Enum):
    X = 1
    Z = Enum.member((auto(), "z"))
    LIMIT = Enum.nonmember(0.5)
    PAIR = Enum.nonmember((1, 2))
    M = Enum.member((3, "a"))
    double = Enum.member(lambda x: x * 2)
    @Enum.member
    def go(x): return x + 7
    @Enum.member
    @staticmethod
    def st(x): return x - 1
    @Enum.member
    def walk():
        yield 1
        yield 2
    @Enum.member
    class In:
        q = 3
    @Enum.nonmember
    class Out:
        q = 4
    @Enum.nonmember
    def plain(self): return self.name + "!"
p(list(C.map(lambda m: m.name)), C.Z.value, C.LIMIT, C.X.LIMIT, C.PAIR, C.M.value)
p(C.double.value(4), C.go.value(1), C.st.value(1), list(C.walk.value()), C.In.value.q, C.Out.q, C.X.plain(), C.M.plain())
class F(Flag):
    R = Enum.member(1)
    W = auto()
    N = Enum.nonmember(9)
    Z = Enum.member(auto())
p(list(F.map(lambda m: m.name)), F.N, F.Z.value, str(F.R | F.W))
class S(str, Enum):
    A = Enum.member("a")
    B = Enum.nonmember("b")
p(S.A + "x", S.B, S.len(), Enum.member(5).value, Enum.nonmember(6).value)
class Base(Enum):
    k = Enum.nonmember(3)
class Sub(Base):
    q = 1
p(Base.k, Sub.k, Sub.q.k, Sub.len())
class Role(Enum):
    member = "m"
    unique = "u"
p(str(Role.member), Role.unique.value, str(Role.member.unique), str(Role("m")), C.has_attr("unique"), Flag.has_attr("verify"))
""",
    ),
    "a flag keeps, ejects or drops the bits no member names": Pair(
        python="""
from enum import *
p = lambda *each: print(each)
def t(f):
    try: p(f())
    except Exception as e: p(type(e).__name__, str(e))
s = lambda v: (type(v).__name__, str(v))
C = Flag("C", "A B", boundary=CONFORM); E = Flag("E", "A B", boundary=EJECT); K = Flag("K", "A B", boundary=KEEP); S = Flag("S", "A B", boundary=STRICT); D = Flag("D", "A B")
t(lambda: s(C(9))); t(lambda: s(C(8))); t(lambda: s(E(9))); t(lambda: s(E(1) | E(2))); t(lambda: E(9) + 1); t(lambda: s(K(9))); t(lambda: K(9).value); t(lambda: s(S(9))); t(lambda: s(D(9))); t(lambda: s(C(-1))); t(lambda: s(E(-1))); t(lambda: s(K(-9)))
I = IntFlag("I", "A B", boundary=CONFORM); J = IntFlag("J", "A B", boundary=EJECT); L = IntFlag("L", "A B", boundary=STRICT); M = IntFlag("M", "A B")
t(lambda: s(I.A | 8)); t(lambda: s(J.A | 8)); t(lambda: J.A | 2 | 4); t(lambda: s(L.A | 8)); t(lambda: s(M.A | 8)); t(lambda: s(I(9) & 3))
class Conforming(Flag("Base", [], boundary=CONFORM)):
    A = 1
    B = 2
t(lambda: s(Conforming(9))); t(lambda: s(Enum("P", "A B", boundary=KEEP).B)); t(lambda: s(Flag("Q", "A B", boundary=None)(3)))
t(lambda: show_flag_values(13)); t(lambda: show_flag_values(K(9))); t(lambda: show_flag_values(M.B)); t(lambda: show_flag_values(0)); t(lambda: show_flag_values(-3)); t(lambda: show_flag_values(True))
p(str(EJECT), EJECT.name, len(FlagBoundary), FlagBoundary("keep") is KEEP)
""",
        poop="""
p = lambda *each: each.print()
t = lambda f: Try(lambda: p(f())).except_(Exception, lambda e: p(e.kind().name(), e.message())).run()
s = lambda v: (v.class_name(), str(v))
C = Flag("C", "A B", boundary=Enum.CONFORM); E = Flag("E", "A B", boundary=Enum.EJECT); K = Flag("K", "A B", boundary=Enum.KEEP); S = Flag("S", "A B", boundary=Enum.STRICT); D = Flag("D", "A B")
t(lambda: s(C(9))); t(lambda: s(C(8))); t(lambda: s(E(9))); t(lambda: s(E(1) | E(2))); t(lambda: E(9) + 1); t(lambda: s(K(9))); t(lambda: K(9).value); t(lambda: s(S(9))); t(lambda: s(D(9))); t(lambda: s(C(-1))); t(lambda: s(E(-1))); t(lambda: s(K(-9)))
I = IntFlag("I", "A B", boundary=Enum.CONFORM); J = IntFlag("J", "A B", boundary=Enum.EJECT); L = IntFlag("L", "A B", boundary=Enum.STRICT); M = IntFlag("M", "A B")
t(lambda: s(I.A | 8)); t(lambda: s(J.A | 8)); t(lambda: J.A | 2 | 4); t(lambda: s(L.A | 8)); t(lambda: s(M.A | 8)); t(lambda: s(I(9) & 3))
class Conforming(Flag("Base", [], boundary=Enum.CONFORM)):
    A = 1
    B = 2
t(lambda: s(Conforming(9))); t(lambda: s(Enum("P", "A B", boundary=Enum.KEEP).B)); t(lambda: s(Flag("Q", "A B", boundary=None)(3)))
t(lambda: Enum.show_flag_values(13)); t(lambda: Enum.show_flag_values(K(9))); t(lambda: Enum.show_flag_values(M.B)); t(lambda: Enum.show_flag_values(0)); t(lambda: Enum.show_flag_values(-3)); t(lambda: Enum.show_flag_values(True))
p(str(Enum.EJECT), Enum.EJECT.name, Enum.FlagBoundary.len(), Enum.FlagBoundary("keep").is_identical(Enum.KEEP))
""",
    ),
    "a hook of the program is told of a SystemExit in a thread": Pair(
        python="""
import sys, threading
p = lambda *each: print(each)
threading.excepthook = lambda args: p(args.exc_type.__name__, args.exc_value.code, args.thread.name)
t = threading.Thread(target=lambda: sys.exit(3), name="q"); t.start(); t.join()
""",
        poop="""
p = lambda *each: each.print()
Threading.excepthook = lambda args: p(args.exc_type.name(), args.exc_value.code, args.thread.name)
t = Threading.Thread(target=lambda: Sys.exit(3), name="q"); t.start(); t.join()
""",
    ),
    "what XML-RPC marshals, and what its values equal": Pair(
        python="""
import datetime, time, xmlrpc.client
p = lambda *each: print(each)
class Point:
    def __init__(self): self.x = 1; self.y = "b"
class Many(list): pass
loop = [1]; loop.append(loop); knot = {}; knot["a"] = knot
p(xmlrpc.client.dumps((Point(),)))
for each in loop, knot, Many([1]):
    try: xmlrpc.client.dumps((each,))
    except TypeError as e: p(type(e).__name__)
D = xmlrpc.client.DateTime; B = xmlrpc.client.Binary
p(D((2020, 1, 2, 3, 4, 5, 0, 0, 0)).value, D(time.gmtime(0)).value)
p("a" == D("a"), datetime.datetime(2020, 1, 2) == D("20200102T00:00:00"))
p(B(b"a") == b"a", b"a" == B(b"a"), B(b"a") == b"b", B(None).data)
""",
        poop="""
p = lambda *each: each.print()
class Point:
    def __init__(self): self.x = 1; self.y = "b"
class Many(list): pass
loop = [1]; loop.append(loop); knot = {}; knot.at_put("a", knot)
p(Xmlrpc.client.dumps((Point(),)))
(loop, knot, Many([1])).do(
    lambda each: Try(lambda: Xmlrpc.client.dumps((each,))).except_(TypeError, lambda e: p(e.class_name())).run()
)
D = Xmlrpc.client.DateTime; B = Xmlrpc.client.Binary
p(D((2020, 1, 2, 3, 4, 5, 0, 0, 0)).value, D(Time.gmtime(0)).value)
p("a" == D("a"), DateTime(2020, 1, 2) == D("20200102T00:00:00"))
p(B(b"a") == b"a", b"a" == B(b"a"), B(b"a") == b"b", B(None).data)
""",
    ),
    "an XML-RPC server reads the hooks and the docstrings of an instance": Pair(
        python="""
import threading, xmlrpc.client, xmlrpc.server
p = lambda *each: print(each)
class Bank:
    def pay(self, n):
        "pays"
        return n
    def broken(self): return self.nope
class All:
    def _dispatch(self, method, params): return [method, list(params)]
class Told:
    def _listMethods(self): return ["zz"]
    def _methodHelp(self, method): return "help " + method
def ask(instance, *calls):
    s = xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0), logRequests=False)
    s.register_introspection_functions(); s.register_instance(instance)
    c = xmlrpc.client.ServerProxy("http://127.0.0.1:" + str(s.server_address[1]))
    for call in calls:
        t = threading.Thread(target=s.handle_request); t.start()
        try: p(call(c))
        except xmlrpc.client.Fault as e: p(e.faultCode, "AttributeError" in e.faultString or e.faultString)
        c("close")(); t.join()
    s.server_close()
ask(Bank(), lambda c: c.system.methodHelp("pay"), lambda c: c.broken(), lambda c: c.a.b())
ask(All(), lambda c: c.any(1), lambda c: c.a.b(2))
ask(Told(), lambda c: "zz" in c.system.listMethods(), lambda c: c.system.methodHelp("zz"))
""",
        poop="""
p = lambda *each: each.print()
class Bank:
    def pay(self, n):
        "pays"
        return n
    def broken(self): return self.nope
class All:
    def _dispatch(self, method, params): return [method, list(params)]
class Told:
    def _listMethods(self): return ["zz"]
    def _methodHelp(self, method): return "help " + method
class Client:
    def ask(self, instance, *calls):
        s = Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 0), logRequests=False)
        s.register_introspection_functions(); s.register_instance(instance)
        url = "http://127.0.0.1:" + str(s.server_address.at(1))
        calls.do(lambda call: self.one(s, url, call))
        s.server_close()
    def one(self, s, url, call):
        t = Threading.Thread(target=s.handle_request); t.start()
        With(lambda: Xmlrpc.client.ServerProxy(url)).do(
            lambda c: Try(lambda: p(call(c))).except_(
                Xmlrpc.client.Fault,
                lambda e: p(e.faultCode, e.faultString.includes("AttributeError").or_(lambda: e.faultString)),
            ).run()
        )
        t.join()
ask = Client().ask
ask(Bank(), lambda c: c.system.methodHelp("pay"), lambda c: c.broken(), lambda c: c.a.b())
ask(All(), lambda c: c.any(1), lambda c: c.a.b(2))
ask(Told(), lambda c: c.system.listMethods().includes("zz"), lambda c: c.system.methodHelp("zz"))
""",
    ),
    "two methods are equal when their receiver is the same object": Pair(
        python="""
p = lambda *each: print(each)
class Money:
    def __init__(self, v): self.v = v
    def __eq__(self, other): return self.v == other.v
    def __hash__(self): return 1
    def go(self): return self.v
a = Money(1); b = Money(1); x = [1]; y = [1]
p(a.go == b.go, a.go == a.go, len({a.go, b.go}), [a.go].count(b.go))
p(x.append == y.append, x.append == x.append, len({x.append, x.append, y.append}))
""",
        poop="""
p = lambda *each: each.print()
class Money:
    def __init__(self, v): self.v = v
    def __eq__(self, other): return self.v == other.v
    def __hash__(self): return 1
    def go(self): return self.v
a = Money(1); b = Money(1); x = [1]; y = [1]
p(a.go == b.go, a.go == a.go, {a.go, b.go}.len(), [a.go].count(b.go))
p(x.append == y.append, x.append == x.append, {x.append, x.append, y.append}.len())
""",
    ),
    "a cached method answers its cache when read off an object": Pair(
        python="""
import functools
p = lambda *each: print(each)
class Shop:
    @functools.lru_cache(maxsize=None)
    def price(self, x): return x
    @functools.singledispatchmethod
    def kind(self, x): return "other"
    twin = functools.partial(lambda self, a: a)
a = Shop(); b = Shop()
p(a.price(1), a.price(1), a.price.cache_info(), a.price.cache_parameters())
p(a.price.cache_clear(), b.price.cache_info())
p(a.price == a.price, a.price == b.price, len({a.price, a.price}))
a.kind.register(str, lambda self, x: "str"); p(a.kind("a"), b.kind(1))
""",
        poop="""
p = lambda *each: each.print()
class Shop:
    @Functools.lru_cache(maxsize=None)
    def price(self, x): return x
    @Functools.singledispatchmethod
    def kind(self, x): return "other"
    twin = Functools.partial(lambda self, a: a)
a = Shop(); b = Shop()
p(a.price(1), a.price(1), a.price.cache_info(), a.price.cache_parameters())
p(a.price.cache_clear(), b.price.cache_info())
p(a.price == a.price, a.price == b.price, {a.price, a.price}.len())
a.kind.register(str, lambda self, x: "str"); p(a.kind("a"), b.kind(1))
""",
    ),
    "a program is spawned with the whole environment, and pathconf takes a name": Pair(
        python="""
import os
p = lambda *each: print(each)
os.environ["R9"] = "7"
r, w = os.pipe()
pid = os.posix_spawn("/bin/sh", ["sh", "-c", "exit $R9"], os.environ)
p(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]))
p(os.pathconf(path="/", name="PC_NAME_MAX") > 0)
""",
        poop="""
p = lambda *each: each.print()
Os.environ.at_put("R9", "7")
r, w = Os.pipe()
pid = Os.posix_spawn("/bin/sh", ["sh", "-c", "exit $R9"], Os.environ)
p(Os.waitstatus_to_exitcode(Os.waitpid(pid, 0).at(1)))
p(Os.pathconf(path="/", name="PC_NAME_MAX") > 0)
""",
    ),
    "a sqlite connection starts with an empty isolation level": Pair(
        python="""
import sqlite3
p = lambda *each: print(each)
p([sqlite3.connect(":memory:").isolation_level])
""",
        poop="""
p = lambda *each: each.print()
p([Sqlite3.connect(":memory:").isolation_level])
""",
    ),
    "arguments go by the names Python gives them": Pair(
        python="""
import asyncio, collections, configparser, gettext, io, pathlib, unittest
import xml.etree.ElementTree as ET
p = lambda *each: print(each)
p(int.from_bytes(bytes=b"\\x01\\x02", byteorder="big"))
p(gettext.ngettext(msgid1="a", msgid2="b", n=2), gettext.npgettext("c", msgid1="a", msgid2="b", n=1))
p(gettext.dngettext("d", msgid1="a", msgid2="b", n=2), gettext.dnpgettext("d", "c", msgid1="a", msgid2="b", n=1))
none = gettext.NullTranslations()
p(none.ngettext(msgid1="a", msgid2="b", n=1), none.npgettext("c", msgid1="a", msgid2="b", n=2))
c = configparser.ConfigParser(); c.read_string("[a]\\nb = 1\\n")
f = io.StringIO(); c.write(fp=f); p(f.getvalue())
x = [1]
class Same(unittest.TestCase):
    def test_it(self): self.assertIs(expr1=x, expr2=x); self.assertIsNot(expr1=x, expr2=[1])
Same("test_it").test_it()
p(collections.OrderedDict.fromkeys(iterable="ab", value=1), pathlib.Path("a/b.py").match(path_pattern="*.py"))
class Go:
    async def go(self): return 3
p(asyncio.run(main=Go().go()))
b = io.BytesIO(); ET.ElementTree(ET.Element("a")).write(file_or_filename=b); p(b.getvalue())
""",
        poop="""
p = lambda *each: each.print()
p(int.from_bytes(bytes=b"\\x01\\x02", byteorder="big"))
p(Gettext.ngettext(msgid1="a", msgid2="b", n=2), Gettext.npgettext("c", msgid1="a", msgid2="b", n=1))
p(Gettext.dngettext("d", msgid1="a", msgid2="b", n=2), Gettext.dnpgettext("d", "c", msgid1="a", msgid2="b", n=1))
none = Gettext.NullTranslations()
p(none.ngettext(msgid1="a", msgid2="b", n=1), none.npgettext("c", msgid1="a", msgid2="b", n=2))
c = Configparser.ConfigParser(); c.read_string("[a]\\nb = 1\\n")
f = Io.StringIO(); c.write(fp=f); p(f.getvalue())
x = [1]
class Same(Unittest.TestCase):
    def test_it(self): self.assertIs(expr1=x, expr2=x); self.assertIsNot(expr1=x, expr2=[1])
Same("test_it").test_it()
p(OrderedDict.fromkeys(iterable="ab", value=1), Path("a/b.py").match(path_pattern="*.py"))
class Go:
    async def go(self): return 3
p(Async.run(main=Go().go()))
b = Io.BytesIO(); ElementTree.ElementTree(ElementTree.Element("a")).write(file_or_filename=b); p(b.getvalue())
""",
    ),
    "a program's own object is a file to write to": Pair(
        python="""
import argparse, array, base64, bz2, cmd, configparser, contextlib, gzip, io, logging, pickle, plistlib, quopri, shutil, sys, tarfile
import xml.etree.ElementTree as ET
p = lambda *each: print(each)
class Out:
    def __init__(self): self.x = []
    def write(self, s): self.x.append(s); return len(s)
    def flush(self): self.x.append("F")
def data(o): return b"".join(each for each in o.x if each != "F")
o = Out(); print("hi", file=o, flush=True); p(o.x)
o = Out()
with contextlib.redirect_stdout(o): print("yo")
p(o.x)
o = Out(); kept = sys.stdout; sys.stdout = o; print("in"); sys.stdout = kept; p(o.x)
o = Out(); logging.StreamHandler(o).emit(logging.makeLogRecord({"msg": "a"})); p(o.x)
o = Out(); pickle.dump([1], o, 2); p(data(o))
o = Out(); f = gzip.open(o, "wb"); f.write(b"abc"); f.close(); p(gzip.decompress(data(o)))
o = Out(); f = bz2.open(o, "w"); f.write(b"abc"); f.close(); p(bz2.decompress(data(o)))
o = Out(); tarfile.open(fileobj=o, mode="w|").close(); p(len(data(o)))
o = Out(); plistlib.dump({"a": 1}, o); p(plistlib.loads(data(o)))
o = Out(); ET.ElementTree(ET.Element("a")).write(o); p(data(o))
o = Out(); ET.canonicalize("<a/>", out=o); p(o.x)
o = Out(); argparse.ArgumentParser(prog="q").print_usage(o); p(o.x)
o = Out(); array.array("b", [1, 2]).tofile(o); p(o.x)
o = Out(); shutil.copyfileobj(io.BytesIO(b"abc"), o); p(o.x)
o = Out(); quopri.encode(io.BytesIO(b"a=b"), o, False); p(data(o))
o = Out(); base64.encode(io.BytesIO(b"abc"), o); p(o.x)
class Shell(cmd.Cmd):
    use_rawinput = False
    def do_x(self, a): self.stdout.write("[" + a + "]"); return True
o = Out(); s = Shell(stdin=io.StringIO("x 1\\n"), stdout=o); s.cmdloop(); p(o.x, s.stdout == o)
c = configparser.ConfigParser(); c.read_dict({"a": {"b": "1"}}); o = Out(); c.write(o); p(o.x)
""",
        poop="""
p = lambda *each: each.print()
class Out:
    def __init__(self): self.x = []
    def write(self, s): self.x.append(s); return s.len()
    def flush(self): self.x.append("F")
data = lambda o: b"".join(o.x.filter(lambda each: each != "F"))
o = Out(); "hi".print(file=o, flush=True); p(o.x)
o = Out(); With(lambda: Contextlib.redirect_stdout(o)).do(lambda _: "yo".print()); p(o.x)
o = Out(); kept = Sys.stdout; Sys.stdout = o; "in".print(); Sys.stdout = kept; p(o.x)
o = Out(); Logging.StreamHandler(o).emit(Logging.makeLogRecord({"msg": "a"})); p(o.x)
o = Out(); Pickle.dump([1], o, 2); p(data(o))
o = Out(); f = Gzip.open(o, "wb"); f.write(b"abc"); f.close(); p(Gzip.decompress(data(o)))
o = Out(); f = Bz2.open(o, "w"); f.write(b"abc"); f.close(); p(Bz2.decompress(data(o)))
o = Out(); Tarfile.open(fileobj=o, mode="w|").close(); p(data(o).len())
o = Out(); Plistlib.dump({"a": 1}, o); p(Plistlib.loads(data(o)))
o = Out(); ElementTree.ElementTree(ElementTree.Element("a")).write(o); p(data(o))
o = Out(); ElementTree.canonicalize("<a/>", out=o); p(o.x)
o = Out(); Argparse.ArgumentParser(prog="q").print_usage(o); p(o.x)
o = Out(); Array("b", [1, 2]).tofile(o); p(o.x)
o = Out(); Shutil.copyfileobj(Io.BytesIO(b"abc"), o); p(o.x)
o = Out(); Quopri.encode(Io.BytesIO(b"a=b"), o, False); p(data(o))
o = Out(); Base64.encode(Io.BytesIO(b"abc"), o); p(o.x)
class Shell(Cmd.Cmd):
    use_rawinput = False
    def do_x(self, a): self.stdout.write("[" + a + "]"); return True
o = Out(); s = Shell(stdin=Io.StringIO("x 1\\n"), stdout=o); s.cmdloop(); p(o.x, s.stdout == o)
c = Configparser.ConfigParser(); c.read_dict({"a": {"b": "1"}}); o = Out(); c.write(o); p(o.x)
""",
    ),
    "a program's own object is a file to read from": Pair(
        python="""
import array, email, gzip, hashlib, io, lzma, os, pickle, plistlib, subprocess, tarfile, tomllib, zipfile
import xml.etree.ElementTree as ET
p = lambda *each: print(each)
class In:
    def __init__(self, b): self.b = io.BytesIO(b)
    def read(self, n=-1): return self.b.read(n)
    def readline(self, n=-1): return self.b.readline(n)
class Sought(In):
    def seek(self, to, whence=0): return self.b.seek(to, whence)
    def tell(self): return self.b.tell()
class Lines(In):
    def __init__(self, s): self.b = io.StringIO(s)
class Full(Sought):
    closed = False
    def readable(self): return True
    def writable(self): return False
    def seekable(self): return True
    def readinto(self, buffer): return self.b.readinto(buffer)
    def flush(self): return None
    def close(self): return None
class Handle:
    def __init__(self, fd): self.fd = fd
    def fileno(self): return self.fd
p(pickle.load(In(pickle.dumps([1, 2]))), tomllib.load(In(b"a = 1")))
p(gzip.open(In(gzip.compress(b"abc"))).read(), lzma.open(In(lzma.compress(b"abc"))).read())
p(plistlib.load(Sought(plistlib.dumps({"a": 1}))), zipfile.is_zipfile(Sought(b"ab")))
p(ET.parse(In(b"<a/>")).getroot().tag, email.message_from_file(Lines("A: b\\n\\nc")).get("A"))
p(io.TextIOWrapper(Full(b"a\\r\\nb")).read(), hashlib.file_digest(Full(b"a"), "md5").hexdigest())
a = array.array("b"); a.fromfile(In(b"ab"), 2); p(a)
o = io.BytesIO(); f = tarfile.open(fileobj=o, mode="w"); i = tarfile.TarInfo("a"); i.size = 3
f.addfile(i, In(b"abc")); f.close(); p(tarfile.open(fileobj=Sought(o.getvalue())).extractfile("a").read())
r, w = os.pipe(); subprocess.run(["echo", "hi"], stdout=Handle(w)); p(os.read(r, 9))
for each in lambda: tomllib.load(Lines("a = 1")), lambda: pickle.dump(1, In(b"")):
    try: each()
    except (TypeError, AttributeError) as e: p(isinstance(e, TypeError))
""",
        poop="""
p = lambda *each: each.print()
class In:
    def __init__(self, b): self.b = Io.BytesIO(b)
    def read(self, n=-1): return self.b.read(n)
    def readline(self, n=-1): return self.b.readline(n)
class Sought(In):
    def seek(self, to, whence=0): return self.b.seek(to, whence)
    def tell(self): return self.b.tell()
class Lines(In):
    def __init__(self, s): self.b = Io.StringIO(s)
class Full(Sought):
    closed = False
    def readable(self): return True
    def writable(self): return False
    def seekable(self): return True
    def readinto(self, buffer): return self.b.readinto(buffer)
    def flush(self): return None
    def close(self): return None
class Handle:
    def __init__(self, fd): self.fd = fd
    def fileno(self): return self.fd
p(Pickle.load(In(Pickle.dumps([1, 2]))), Tomllib.load(In(b"a = 1")))
p(Gzip.open(In(Gzip.compress(b"abc"))).read(), Lzma.open(In(Lzma.compress(b"abc"))).read())
p(Plistlib.load(Sought(Plistlib.dumps({"a": 1}))), Zipfile.is_zipfile(Sought(b"ab")))
p(ElementTree.parse(In(b"<a/>")).getroot().tag, Email.message_from_file(Lines("A: b\\n\\nc")).get("A"))
p(Io.TextIOWrapper(Full(b"a\\r\\nb")).read(), Hashlib.file_digest(Full(b"a"), "md5").hexdigest())
a = Array("b"); a.fromfile(In(b"ab"), 2); p(a)
o = Io.BytesIO(); f = Tarfile.open(fileobj=o, mode="w"); i = Tarfile.TarInfo("a"); i.size = 3
f.addfile(i, In(b"abc")); f.close(); p(Tarfile.open(fileobj=Sought(o.getvalue())).extractfile("a").read())
r, w = Os.pipe(); Subprocess.run(["echo", "hi"], stdout=Handle(w)); p(Os.read(r, 9))
(lambda: Tomllib.load(Lines("a = 1")), lambda: Pickle.dump(1, In(b""))).do(
    lambda each: Try(each).except_((TypeError, AttributeError), lambda e: p(e.is_instance(TypeError))).run()
)
""",
    ),
    "a logging filter is any object that answers filter": Pair(
        python="""
import logging
p = lambda *each: print(each)
class Quiet:
    def filter(self, record): return record.getMessage() != "no"
class Shown(logging.Handler):
    def emit(self, record): p(record.getMessage())
q = Quiet(); log = logging.Logger("x"); log.addHandler(Shown()); log.addFilter(q)
log.error("no"); log.error("yes"); p(log.filters == [q]); log.removeFilter(q); log.error("no")
""",
        poop="""
p = lambda *each: each.print()
class Quiet:
    def filter(self, record): return record.getMessage() != "no"
class Shown(Logging.Handler):
    def emit(self, record): p(record.getMessage())
q = Quiet(); log = Logging.Logger("x"); log.addHandler(Shown()); log.addFilter(q)
log.error("no"); log.error("yes"); p(log.filters == [q]); log.removeFilter(q); log.error("no")
""",
    ),
    "arguments are set on an object of the program": Pair(
        python="""
import argparse
p = lambda *each: print(each)
class Held:
    def __init__(self): self.pre = 1
class Seen(argparse.Action):
    def __call__(self, parser, namespace, values, option=None): p(namespace == h); namespace.q = values
h = Held(); a = argparse.ArgumentParser(prog="x")
a.add_argument("--name", default="d"); a.add_argument("--pre", default="z")
a.add_argument("--l", action="append"); a.add_argument("--a", action=Seen)
go = a.add_subparsers(dest="cmd").add_parser("go"); go.add_argument("--w", type=int, default=2)
p(a.parse_args(["--l", "1", "--l", "2", "--a", "v", "go", "--w", "5"], h) == h)
p(h.name, h.pre, h.l, h.q, h.cmd, h.w)
k = Held(); p(a.parse_known_args(["--zz"], namespace=k)[1], k.name)
""",
        poop="""
p = lambda *each: each.print()
class Held:
    def __init__(self): self.pre = 1
class Seen(Argparse.Action):
    def __call__(self, parser, namespace, values, option=None): p(namespace == h); namespace.q = values
h = Held(); a = Argparse.ArgumentParser(prog="x")
a.add_argument("--name", default="d"); a.add_argument("--pre", default="z")
a.add_argument("--l", action="append"); a.add_argument("--a", action=Seen)
go = a.add_subparsers(dest="cmd").add_parser("go"); go.add_argument("--w", type=int, default=2)
p(a.parse_args(["--l", "1", "--l", "2", "--a", "v", "go", "--w", "5"], h) == h)
p(h.name, h.pre, h.l, h.q, h.cmd, h.w)
k = Held(); p(a.parse_known_args(["--zz"], namespace=k).at(1), k.name)
""",
    ),
    "Pprint lays out a deque, a chain, a dataclass and a view": Pair(
        python="""
import pprint
from collections import ChainMap, OrderedDict, deque
from dataclasses import dataclass
p = lambda *each: print(each)
long = ["a" * 20] * 3
@dataclass
class Box:
    a: list
    b: int = 2
@dataclass(frozen=True, slots=True)
class Shut:
    a: list
@dataclass
class Own:
    a: list
    def __repr__(self): return "own"
class Row(deque): pass
loop = deque([1]); loop.append(loop)
chain = ChainMap({"b": long}, {"a": 1})
for each in deque(long, maxlen=9), Row(long), chain, Box(long), [Shut(long)], Own(long), loop, {'b': 2, 'a': 1}.keys(), {'b': 2, 'a': 1}.values(), {'b': long, 'a': 1}.items(), {}.keys(), chain.keys(), OrderedDict(b=1, a=2).keys(), Box(Box(long)):
    p(pprint.pformat(each, width=40)); p(pprint.pformat(each, width=30, sort_dicts=False, depth=1))
    p(pprint.isrecursive(each))
s = Box([]); s.a.append(s); p(pprint.isrecursive(s))
""",
        poop="""
p = lambda *each: each.print()
long = ["a" * 20] * 3
@dataclass
class Box:
    a: list
    b: int = 2
@dataclass(frozen=True, slots=True)
class Shut:
    a: list
@dataclass
class Own:
    a: list
    def __repr__(self): return "own"
class Row(deque): pass
loop = deque([1]); loop.append(loop)
chain = ChainMap({"b": long}, {"a": 1})
(deque(long, maxlen=9), Row(long), chain, Box(long), [Shut(long)], Own(long), loop, {'b': 2, 'a': 1}.keys(), {'b': 2, 'a': 1}.values(), {'b': long, 'a': 1}.items(), {}.keys(), chain.keys(), OrderedDict(b=1, a=2).keys(), Box(Box(long))).do(lambda each: (
    p(Pprint.pformat(each, width=40)), p(Pprint.pformat(each, width=30, sort_dicts=False, depth=1)),
    p(Pprint.isrecursive(each))
))
s = Box([]); s.a.append(s); p(Pprint.isrecursive(s))
""",
    ),
    "the views of an OrderedDict and of a ChainMap have names of their own": Pair(
        python="""
from collections import ChainMap, OrderedDict
p = lambda *each: print(each)
x = OrderedDict(a=1, b=2); y = ChainMap({"b": 1}, {"a": 2})
p(x.keys(), x.values(), x.items()); p(y.keys(), y.values(), y.items())
""",
        poop="""
p = lambda *each: each.print()
x = OrderedDict(a=1, b=2); y = ChainMap({"b": 1}, {"a": 2})
p(x.keys(), x.values(), x.items()); p(y.keys(), y.values(), y.items())
""",
    ),
    "a ChainMap reads and writes any mapping": Pair(
        python="""
import configparser, os, re
from collections import ChainMap
p = lambda *each: print(each)
class Env:
    def __init__(self, x): self.x = x
    def keys(self): return self.x.keys()
    def __getitem__(self, k): return self.x[k]
    def __contains__(self, k): return k in self.x
    def __iter__(self): return iter(self.x)
    def __len__(self): return len(self.x)
os.environ["R11"] = "env"
c = ChainMap({"colour": "red"}, os.environ, {"R11": "x", "q": 1})
p(c["R11"], c["colour"], c["q"], c.get("R11"), "R11" in c, c.maps[1] == os.environ)
w = ChainMap(os.environ, {"q": 1}); w["R12"] = "a"; w.update({"R13": "b"}); p(os.environ["R12"], w.pop("R12"), "R12" in os.environ)
w |= {"R14": "c"}; p(os.environ["R14"], os.environ["R13"])
k = configparser.ConfigParser(); k.read_dict({"a": {"b": "1"}}); p(ChainMap(k["a"], {"b": 2, "z": 3})["b"], ChainMap(k["a"], {"z": 3})["z"])
m = re.compile("(?P<a>.)").groupindex; c = ChainMap(m, {"b": 2}); p(dict(c), len(c), list(c))
e = Env({"a": 1}); c = ChainMap({"z": 0}, e); p(dict(c), c["a"], "a" in c, "y" in c, c.maps[1] == e, dict(c.new_child(e)), dict(c.parents))
try: ChainMap(e)["a"] = 2
except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
class Env:
    def __init__(self, x): self.x = x
    def keys(self): return self.x.keys()
    def __getitem__(self, k): return self.x.at(k)
    def __contains__(self, k): return self.x.includes(k)
    def __iter__(self): return self.x.iter()
    def __len__(self): return self.x.len()
Os.environ.at_put("R11", "env")
c = ChainMap({"colour": "red"}, Os.environ, {"R11": "x", "q": 1})
p(c.at("R11"), c.at("colour"), c.at("q"), c.get("R11"), c.includes("R11"), c.maps.at(1) == Os.environ)
w = ChainMap(Os.environ, {"q": 1}); w.at_put("R12", "a"); w.update({"R13": "b"}); p(Os.environ.at("R12"), w.pop("R12"), Os.environ.includes("R12"))
w |= {"R14": "c"}; p(Os.environ.at("R14"), Os.environ.at("R13"))
k = Configparser.ConfigParser(); k.read_dict({"a": {"b": "1"}}); p(ChainMap(k.at("a"), {"b": 2, "z": 3}).at("b"), ChainMap(k.at("a"), {"z": 3}).at("z"))
m = Re.compile("(?P<a>.)").groupindex; c = ChainMap(m, {"b": 2}); p(dict(c), c.len(), list(c))
e = Env({"a": 1}); c = ChainMap({"z": 0}, e); p(dict(c), c.at("a"), c.includes("a"), c.includes("y"), c.maps.at(1) == e, dict(c.new_child(e)), dict(c.parents))
Try(lambda: ChainMap(e).at_put("a", 2)).except_(TypeError, lambda _: p("no")).run()
""",
    ),
    "zip and Heapq.merge take a number for a flag": Pair(
        python="""
import heapq
p = lambda *each: print(each)
p(list(zip([1, 2], [3, 4], strict=1)), list(zip([1, 2], [3], strict=0)))
try: list(zip([1, 2], [3], strict=1))
except ValueError: p("uneven")
p(list(heapq.merge([3, 1], [2], reverse=1)), list(heapq.merge([1, 3], [2], reverse=0)))
""",
        poop="""
p = lambda *each: each.print()
p(list(zip([1, 2], [3, 4], strict=1)), list(zip([1, 2], [3], strict=0)))
Try(lambda: list(zip([1, 2], [3], strict=1))).except_(ValueError, lambda _: p("uneven")).run()
p(list(Heapq.merge([3, 1], [2], reverse=1)), list(Heapq.merge([1, 3], [2], reverse=0)))
""",
    ),
    "shuffle orders any sequence that can change": Pair(
        python="""
import array, random
from collections import deque
p = lambda *each: print(each)
class Own:
    def __init__(self, x): self.x = x
    def __getitem__(self, i): return self.x[i]
    def __setitem__(self, i, v): self.x[i] = v
    def __len__(self): return len(self.x)
d = deque([1, 2, 3, 4, 5]); random.Random(5).shuffle(d); p(d)
a = array.array("i", [1, 2, 3, 4, 5]); random.Random(5).shuffle(a); p(a)
o = Own([1, 2, 3, 4, 5]); random.Random(5).shuffle(o); p(o.x)
""",
        poop="""
p = lambda *each: each.print()
class Own:
    def __init__(self, x): self.x = x
    def __getitem__(self, i): return self.x.at(i)
    def __setitem__(self, i, v): self.x.at_put(i, v)
    def __len__(self): return self.x.len()
d = deque([1, 2, 3, 4, 5]); Random.Random(5).shuffle(d); p(d)
a = Array("i", [1, 2, 3, 4, 5]); Random.Random(5).shuffle(a); p(a)
o = Own([1, 2, 3, 4, 5]); Random.Random(5).shuffle(o); p(o.x)
""",
    ),
    "the choices of an argument are any container": Pair(
        python="""
import argparse
from collections import deque
p = lambda *each: print(each)
class Pair(tuple): pass
class Whole(int): pass
class Even:
    def __contains__(self, n): return n % 2 == 0
    def __iter__(self): return iter([0, 2])
for each in deque([2, 4]), Pair((2, 4)), Even(), (Whole(2), 4), [2, Whole(4)], {2: 1, 4: 1}.keys():
    a = argparse.ArgumentParser(prog="q", exit_on_error=False); a.add_argument("n", type=int, choices=each)
    p(a.parse_args(["4"]).n)
    try: a.parse_args(["5"])
    except argparse.ArgumentError: p("no")
""",
        poop="""
p = lambda *each: each.print()
class Pair(tuple): pass
class Whole(int): pass
class Even:
    def __contains__(self, n): return n % 2 == 0
    def __iter__(self): return [0, 2].iter()
class Asked:
    def one(self, each):
        a = Argparse.ArgumentParser(prog="q", exit_on_error=False); a.add_argument("n", type=int, choices=each)
        p(a.parse_args(["4"]).n)
        Try(lambda: a.parse_args(["5"])).except_(Argparse.ArgumentError, lambda e: p("no")).run()
(deque([2, 4]), Pair((2, 4)), Even(), (Whole(2), 4), [2, Whole(4)], {2: 1, 4: 1}.keys()).do(Asked().one)
""",
    ),
    "any buffer is data where Python asks for bytes": Pair(
        python="""
import array, ssl, subprocess, urllib.request, uuid
p = lambda *each: print(each)
for each in bytearray(b"ab"), memoryview(b"ab"), array.array("B", b"ab"):
    p(subprocess.run(["cat"], input=each, stdout=subprocess.PIPE).stdout)
    p(ssl.DER_cert_to_PEM_cert(each), uuid.uuid5(uuid.NAMESPACE_DNS, bytes(each)))
    p(bytes(urllib.request.Request("http://a/b", each).data))
""",
        poop="""
p = lambda *each: each.print()
(bytearray(b"ab"), memoryview(b"ab"), Array("B", b"ab")).do(lambda each: (
    p(Subprocess.run(["cat"], input=each, stdout=Subprocess.PIPE).stdout),
    p(Ssl.DER_cert_to_PEM_cert(each), Uuid.uuid5(Uuid.NAMESPACE_DNS, bytes(each))),
    p(bytes(Urllib.request.Request("http://a/b", each).data))
))
""",
    ),
    "a library takes any mapping and any collection": Pair(
        python="""
import csv, io, json, logging, re, urllib.parse, urllib.robotparser, uuid
import xml.etree.ElementTree as ET
from collections import deque
from enum import Enum
p = lambda *each: print(each)
class Mp:
    def __init__(self, x): self.x = x
    def keys(self): return self.x.keys()
    def __getitem__(self, k): return self.x[k]
    def get(self, k, d=None): return self.x.get(k, d)
    def __len__(self): return len(self.x)
    def items(self): return self.x.items()
class Names(tuple): pass
f = re.compile("(?P<a>.)(?P<b>.)").groupindex
p(urllib.parse.urlencode(f), urllib.parse.urlencode(Mp({"a": 1})), urllib.parse.urlencode(deque([("a", 1), ("b", 2)])))
o = io.StringIO(); w = csv.DictWriter(o, fieldnames=Names(("a", "b"))); w.writeheader(); w.writerow(f); w.writerow({"a": 3, "b": 4}); p(o.getvalue())
p(logging.makeLogRecord(f).a, logging.makeLogRecord({"msg": "%s %s", "args": Names((1, 2))}).getMessage())
p([each.value for each in Enum("E", f)], json.dumps([1, {"a": 2}], separators=["|", "="]))
p(ET.tostring(ET.Element("a", frozendict(b="c"))))
for each in deque(["b"]), iter(["b"]), {"b": 1}.keys(), ("b",): p(ET.canonicalize("<a b='1' c='2'/>", exclude_attrs=each))
p(uuid.UUID(fields=[1, 2, 3, 4, 5, 6]), uuid.UUID(fields=deque([1, 2, 3, 4, 5, 6])))
r = urllib.robotparser.RobotFileParser(); r.parse(iter(["User-agent: *", "Disallow: /x"])); p(r.can_fetch("b", "/x"), r.can_fetch("b", "/y"))
""",
        poop="""
p = lambda *each: each.print()
class Mp:
    def __init__(self, x): self.x = x
    def keys(self): return self.x.keys()
    def __getitem__(self, k): return self.x.at(k)
    def get(self, k, d=None): return self.x.get(k, d)
    def __len__(self): return self.x.len()
    def items(self): return self.x.items()
class Names(tuple): pass
f = Re.compile("(?P<a>.)(?P<b>.)").groupindex
p(Urllib.parse.urlencode(f), Urllib.parse.urlencode(Mp({"a": 1})), Urllib.parse.urlencode(deque([("a", 1), ("b", 2)])))
o = Io.StringIO(); w = Csv.DictWriter(o, fieldnames=Names(("a", "b"))); w.writeheader(); w.writerow(f); w.writerow({"a": 3, "b": 4}); p(o.getvalue())
p(Logging.makeLogRecord(f).a, Logging.makeLogRecord({"msg": "%s %s", "args": Names((1, 2))}).getMessage())
p(list(Enum("E", f).map(lambda each: each.value)), Json.dumps([1, {"a": 2}], separators=["|", "="]))
p(ElementTree.tostring(ElementTree.Element("a", frozendict(b="c"))))
(deque(["b"]), ["b"].iter(), {"b": 1}.keys(), ("b",)).do(lambda each: p(ElementTree.canonicalize("<a b='1' c='2'/>", exclude_attrs=each)))
p(Uuid.UUID(fields=[1, 2, 3, 4, 5, 6]), Uuid.UUID(fields=deque([1, 2, 3, 4, 5, 6])))
r = Urllib.robotparser.RobotFileParser(); r.parse(["User-agent: *", "Disallow: /x"].iter()); p(r.can_fetch("b", "/x"), r.can_fetch("b", "/y"))
""",
    ),
    "a file is named by a bytes as by a str": Pair(
        python="""
import bz2, configparser, filecmp, fnmatch, gzip, lzma, netrc, os, pathlib, shelve, shutil, tarfile, tempfile, wave, zipfile
p = lambda *each: print(each)
d = tempfile.mkdtemp(); b = os.fsencode(d); plain = b + b"/n"; pathlib.Path(d, "n").write_bytes(b"[a]\\nb = 1\\n")
z = zipfile.ZipFile(d + "/a.zip", "w"); z.write(plain, "m"); z.close(); p(z.namelist(), zipfile.is_zipfile(b + b"/a.zip"), zipfile.is_zipfile(plain), zipfile.ZipInfo.from_file(plain, "arc").filename)
t = tarfile.open(b + b"/a.tar", "w"); t.add(plain, "m"); t.close(); p(tarfile.open(b + b"/a.tar").getnames(), tarfile.is_tarfile(b + b"/a.tar"), tarfile.is_tarfile(plain))
for m in gzip, bz2, lzma:
    f = m.open(b + b"/c", "wb"); f.write(b"abc"); f.close(); p(m.open(b + b"/c").read())
p(filecmp.cmp(plain, plain), filecmp.cmp(plain, d + "/a.tar"))
pathlib.Path(d, "netrc").write_text("machine h login l password w"); p(netrc.netrc(b + b"/netrc").hosts)
c = configparser.ConfigParser(); p(len(c.read(plain)), c["a"]["b"])
s = shelve.open(b + b"/s"); s["a"] = 1; s.close(); s = shelve.open(b + b"/s"); p(s["a"]); s.close()
w = wave.open(b + b"/w.wav", "wb"); w.setparams((1, 2, 8000, 0, "NONE", "not compressed")); w.writeframes(b"abcd"); w.close(); p(wave.open(b + b"/w.wav").getnframes())
p(shutil.which("sh", path=b"/bin"), shutil.which("sh", path=pathlib.Path("/bin")))
p(fnmatch.fnmatch(pathlib.Path("a.py"), "*.py"), fnmatch.filter(["a.py", "b"], pathlib.Path("*.py")))
""",
        poop="""
p = lambda *each: each.print()
d = Tempfile.mkdtemp(); b = Os.fsencode(d); plain = b + b"/n"; Path(d, "n").write_bytes(b"[a]\\nb = 1\\n")
z = Zipfile.ZipFile(d + "/a.zip", "w"); z.write(plain, "m"); z.close(); p(z.namelist(), Zipfile.is_zipfile(b + b"/a.zip"), Zipfile.is_zipfile(plain), Zipfile.ZipInfo.from_file(plain, "arc").filename)
t = Tarfile.open(b + b"/a.tar", "w"); t.add(plain, "m"); t.close(); p(Tarfile.open(b + b"/a.tar").getnames(), Tarfile.is_tarfile(b + b"/a.tar"), Tarfile.is_tarfile(plain))
class Asked:
    def squeezed(self, m):
        f = m.open(b + b"/c", "wb"); f.write(b"abc"); f.close(); p(m.open(b + b"/c").read())
(Gzip, Bz2, Lzma).do(Asked().squeezed)
p(Filecmp.cmp(plain, plain), Filecmp.cmp(plain, d + "/a.tar"))
Path(d, "netrc").write_text("machine h login l password w"); p(Netrc.netrc(b + b"/netrc").hosts)
c = Configparser.ConfigParser(); p(c.read(plain).len(), c.at("a").at("b"))
s = Shelve.open(b + b"/s"); s.at_put("a", 1); s.close(); s = Shelve.open(b + b"/s"); p(s.at("a")); s.close()
w = Wave.open(b + b"/w.wav", "wb"); w.setparams((1, 2, 8000, 0, "NONE", "not compressed")); w.writeframes(b"abcd"); w.close(); p(Wave.open(b + b"/w.wav").getnframes())
p(Shutil.which("sh", path=b"/bin"), Shutil.which("sh", path=Path("/bin")))
p(Fnmatch.fnmatch(Path("a.py"), "*.py"), Fnmatch.filter(["a.py", "b"], Path("*.py")))
""",
    ),
    "a message takes its options by position and a memoryview as content": Pair(
        python="""
import email.message
p = lambda *each: print(each)
m = email.message.Message(); m.add_header("Content-Type", "text/plain")
m.set_param("p", "v w", "Content-Type", True, None, "", False); m.set_param("q", "x", "Content-Type", False); p(m.as_string())
m.set_param("p", "z", "Content-Type", True, "utf-8", "en", True); p(m.get_params())
m.set_type("text/html", "Content-Type", False); m.del_param("q", "content-type", True); p(m.as_string())
m = email.message.EmailMessage(); m.set_content(memoryview(b"hi"), "application", "x", headers=("X: y",)); p(m.as_bytes(), m.get_content())
m.add_attachment(memoryview(b"yo"), maintype="image", subtype="png", filename="f"); p([a.get_content() for a in m.iter_attachments()])
""",
        poop="""
p = lambda *each: each.print()
m = Email.message.Message(); m.add_header("Content-Type", "text/plain")
m.set_param("p", "v w", "Content-Type", True, None, "", False); m.set_param("q", "x", "Content-Type", False); p(m.as_string())
m.set_param("p", "z", "Content-Type", True, "utf-8", "en", True); p(m.get_params())
m.set_type("text/html", "Content-Type", False); m.del_param("q", "content-type", True); p(m.as_string())
m = Email.message.EmailMessage(); m.set_content(memoryview(b"hi"), "application", "x", headers=("X: y",)); p(m.as_bytes(), m.get_content())
m.add_attachment(memoryview(b"yo"), maintype="image", subtype="png", filename="f"); p(list(m.iter_attachments().map(lambda a: a.get_content())))
""",
    ),
    "quantize, decodestring and unquote take what Python's do": Pair(
        python="""
import quopri, urllib.parse
from decimal import Decimal
p = lambda *each: print(each)
p(Decimal("1.25").quantize(exp=Decimal("0.1")), Decimal("1.25").quantize(exp=Decimal("0.1"), rounding="ROUND_UP"))
p(quopri.decodestring("a=20b"), quopri.decodestring("a_b", header=True))
p(urllib.parse.unquote("a%20b", None, None), urllib.parse.unquote_plus("a+b%20", encoding=None, errors=None))
""",
        poop="""
p = lambda *each: each.print()
p(Decimal("1.25").quantize(exp=Decimal("0.1")), Decimal("1.25").quantize(exp=Decimal("0.1"), rounding="ROUND_UP"))
p(Quopri.decodestring("a=20b"), Quopri.decodestring("a_b", header=True))
p(Urllib.parse.unquote("a%20b", None, None), Urllib.parse.unquote_plus("a+b%20", encoding=None, errors=None))
""",
    ),
    "a request's header is an int or a bytes as well": Pair(
        python="""
import os, socket, threading, urllib.request
p = lambda *each: print(each)
r = urllib.request.Request("http://a/b", headers={"X-N": 5, "X-B": b"b"}); r.add_header("X-A", 7); r.add_unredirected_header("X-U", 9)
p(r.headers, r.get_header("X-n"), r.header_items())
s = socket.create_server(("127.0.0.1", 0)); got = []
def serve():
    c = s.accept()[0]; got.append(c.recv(9999)); c.sendall(b"HTTP/1.0 200 OK\\r\\n\\r\\nok"); c.close()
t = threading.Thread(target=serve); t.start()
r = urllib.request.Request("http://127.0.0.1:" + str(s.getsockname()[1]), headers={"X-N": 5, "X-B": b"b"}); r.add_header("X-A", 7)
os.environ["no_proxy"] = "*"; p(urllib.request.urlopen(r).read()); t.join(); s.close()
p(b"x-n: 5" in got[0].lower(), b"x-b: b" in got[0].lower(), b"x-a: 7" in got[0].lower())
""",
        poop="""
p = lambda *each: each.print()
r = Urllib.request.Request("http://a/b", headers={"X-N": 5, "X-B": b"b"}); r.add_header("X-A", 7); r.add_unredirected_header("X-U", 9)
p(r.headers, r.get_header("X-n"), r.header_items())
s = Socket.create_server(("127.0.0.1", 0)); got = []
class Server:
    def serve(self):
        c = s.accept().at(0); got.append(c.recv(9999)); c.sendall(b"HTTP/1.0 200 OK\\r\\n\\r\\nok"); c.close()
t = Threading.Thread(target=Server().serve); t.start()
r = Urllib.request.Request("http://127.0.0.1:" + str(s.getsockname().at(1)), headers={"X-N": 5, "X-B": b"b"}); r.add_header("X-A", 7)
Os.environ.at_put("no_proxy", "*"); p(Urllib.request.urlopen(r).read()); t.join(); s.close()
p(got.at(0).lower().includes(b"x-n: 5"), got.at(0).lower().includes(b"x-b: b"), got.at(0).lower().includes(b"x-a: 7"))
""",
    ),
    "fileinput walks its files, and rewrites them in place": Pair(
        python="""
import fileinput, gzip, pathlib, sys
p = lambda *each: print(each)
pathlib.Path("a").write_text("one\\ntwo\\n"); pathlib.Path("b").write_text("three")
with gzip.open("c.gz", "wt") as f: f.write("x\\ny\\n")
b = pathlib.Path("b")
f = fileinput.input(["a", b]); p(fileinput.filename(), fileinput.lineno())
for line in f: p(line, fileinput.lineno(), fileinput.filelineno(), fileinput.isfirstline(), fileinput.isstdin())
p(fileinput.filename() is b, fileinput.fileno(), f.readline()); fileinput.close()
def told(block, *kinds):
    try: p(block())
    except kinds as e: p(type(e).__name__)
told(fileinput.lineno, RuntimeError)
fileinput.input("a").readline(); told(lambda: fileinput.input("b"), RuntimeError)
fileinput.nextfile(); p(fileinput.filename(), fileinput.lineno()); fileinput.close()
with fileinput.input(["a", "b"], inplace=True, backup=".old") as f:
    for line in f: print(line.upper(), end="!")
p(pathlib.Path("a").read_text(), pathlib.Path("a.old").read_text(), b.read_text())
with fileinput.input(["c.gz", "a"], openhook=fileinput.hook_compressed, encoding="utf-8") as f: p(list(f))
with fileinput.input("c.gz", mode="rb", openhook=fileinput.hook_compressed) as f: p(list(f))
with fileinput.input("a", openhook=fileinput.hook_encoded("utf-8")) as f: p(list(f))
with fileinput.input([b], openhook=lambda name, mode: name.open(mode)) as f: p(list(f))
p(list(fileinput.FileInput([])), list(fileinput.FileInput(iter([]))), list(fileinput.FileInput(["-", "b"])))
told(lambda: next(fileinput.FileInput("no")), OSError); told(lambda: next(fileinput.FileInput([[]])), TypeError)
told(lambda: fileinput.FileInput(mode="w"), ValueError); told(lambda: fileinput.FileInput(openhook=4), ValueError)
told(lambda: fileinput.FileInput("a", True, openhook=print), ValueError)
left = []
class Told(fileinput.FileInput):
    def nextfile(self):
        left.append(self.filename())
        super().nextfile()
f = Told(["a", "b"]); p(list(f), left); f.close(); p(left)
""",
        poop="""
p = lambda *each: each.print()
Path("a").write_text("one\\ntwo\\n"); Path("b").write_text("three")
With(lambda: Gzip.open("c.gz", "wt")).do(lambda f: f.write("x\\ny\\n"))
b = Path("b")
f = Fileinput.input(["a", b]); p(Fileinput.filename(), Fileinput.lineno())
f.do(lambda line: p(line, Fileinput.lineno(), Fileinput.filelineno(), Fileinput.isfirstline(), Fileinput.isstdin()))
p(Fileinput.filename().is_identical(b), Fileinput.fileno(), f.readline()); Fileinput.close()
told = lambda block, kind: Try(lambda: p(block())).except_(kind, lambda e: p(e.class_name())).run()
told(Fileinput.lineno, RuntimeError)
Fileinput.input("a").readline(); told(lambda: Fileinput.input("b"), RuntimeError)
Fileinput.nextfile(); p(Fileinput.filename(), Fileinput.lineno()); Fileinput.close()
With(lambda: Fileinput.input(["a", "b"], inplace=True, backup=".old")).do(
    lambda f: f.do(lambda line: line.upper().print(end="!")))
p(Path("a").read_text(), Path("a.old").read_text(), b.read_text())
With(lambda: Fileinput.input(["c.gz", "a"], openhook=Fileinput.hook_compressed, encoding="utf-8")).do(lambda f: p(list(f)))
With(lambda: Fileinput.input("c.gz", mode="rb", openhook=Fileinput.hook_compressed)).do(lambda f: p(list(f)))
With(lambda: Fileinput.input("a", openhook=Fileinput.hook_encoded("utf-8"))).do(lambda f: p(list(f)))
With(lambda: Fileinput.input([b], openhook=lambda name, mode: name.open(mode))).do(lambda f: p(list(f)))
p(list(Fileinput.FileInput([])), list(Fileinput.FileInput([].iter())), list(Fileinput.FileInput(["-", "b"])))
told(lambda: Fileinput.FileInput("no").next(), OSError); told(lambda: Fileinput.FileInput([[]]).next(), TypeError)
told(lambda: Fileinput.FileInput(mode="w"), ValueError); told(lambda: Fileinput.FileInput(openhook=4), ValueError)
told(lambda: Fileinput.FileInput("a", True, openhook=lambda: 1), ValueError)
left = []
class Told(Fileinput.FileInput):
    def nextfile(self):
        left.append(self.filename())
        super().nextfile()
f = Told(["a", "b"]); p(list(f), left); f.close(); p(left)
""",
        recipe=Recipe(stdin="typed\n"),
    ),
    "a selector answers the objects a program registered": Pair(
        python="""
import selectors, socket
p = lambda *each: print(each)
def told(block, *kinds):
    try: p(block())
    except kinds as e: p(type(e).__name__)
for kind in (selectors.DefaultSelector, selectors.SelectSelector, selectors.PollSelector, selectors.EpollSelector):
    a, b = socket.socketpair(); s = kind()
    key = s.register(a, selectors.EVENT_READ, lambda k: k.fileobj is a)
    p(key.fd == a.fileno(), key.events, key.data(key), key == s.get_key(a), s.select(0))
    b.send(b"x"); [p(k.data(k), mask) for k, mask in s.select(1)]
    m = s.get_map(); p(len(m), a in m, b in m, m.get(b), m[a] == key, m == {a.fileno(): key}, list(m) == [a.fileno()], m is s.get_map())
    told(lambda: m[b], KeyError); told(lambda: s.get_key(b), KeyError); told(lambda: s.unregister(b), KeyError); told(lambda: s.modify(b, 1), KeyError)
    told(lambda: s.register(a, 1), KeyError); told(lambda: s.register(b, 4), ValueError); told(lambda: s.register(b, None), ValueError)
    told(lambda: s.register("b", 1), ValueError); told(lambda: s.register(-1, 1), ValueError); told(lambda: s.register(b, "r"), TypeError)
    p(s.modify(a, 3, "d").data, s.modify(a, 3).data, [mask for _, mask in s.select(-1)])
    a.close(); p(s.unregister(a).fileobj is a, len(m)); s.close(); p(s.get_map()); told(lambda: s.get_key(a), RuntimeError)
class Loud(selectors.SelectSelector):
    def register(self, fileobj, events, data=None):
        p("register", events); return super().register(fileobj, events, data)
    def unregister(self, fileobj):
        p("unregister"); return super().unregister(fileobj)
    def close(self):
        p("close"); super().close()
with Loud() as s: s.register(b, 1); p(s.modify(b, 2, 5).data)
class Mine(selectors.BaseSelector):
    def register(self, fileobj, events, data=None): return (fileobj, events, data)
    def unregister(self, fileobj): p("gone", fileobj)
    def select(self, timeout=None): return []
    def get_map(self): return {1: "k"}
m = Mine(); p(m.modify(1, 2), m.get_key(1), m.close(), m.select()); told(lambda: m.get_key(2), KeyError)
told(selectors.BaseSelector, TypeError)
p(selectors.SelectorKey(1, 2, 3, 4))
""",
        poop="""
p = lambda *each: each.print()
told = lambda block, kind: Try(lambda: p(block())).except_(kind, lambda e: p(e.class_name())).run()
class Trial:
    def run(self, kind):
        a, b = Socket.socketpair(); s = kind()
        key = s.register(a, Selectors.EVENT_READ, lambda k: k.fileobj.is_identical(a))
        p(key.fd == a.fileno(), key.events, key.data(key), key == s.get_key(a), s.select(0))
        b.send(b"x"); s.select(1).do(lambda each: p(each.at(0).data(each.at(0)), each.at(1)))
        m = s.get_map(); p(m.len(), m.includes(a), m.includes(b), m.get(b), m.at(a) == key, m == {a.fileno(): key}, list(m) == [a.fileno()], m.is_identical(s.get_map()))
        told(lambda: m.at(b), KeyError); told(lambda: s.get_key(b), KeyError); told(lambda: s.unregister(b), KeyError); told(lambda: s.modify(b, 1), KeyError)
        told(lambda: s.register(a, 1), KeyError); told(lambda: s.register(b, 4), ValueError); told(lambda: s.register(b, None), ValueError)
        told(lambda: s.register("b", 1), ValueError); told(lambda: s.register(-1, 1), ValueError); told(lambda: s.register(b, "r"), TypeError)
        p(s.modify(a, 3, "d").data, s.modify(a, 3).data, list(s.select(-1).map(lambda each: each.at(1))))
        a.close(); p(s.unregister(a).fileobj.is_identical(a), m.len()); s.close(); p(s.get_map()); told(lambda: s.get_key(a), RuntimeError)
        return b
b = [Selectors.DefaultSelector, Selectors.SelectSelector, Selectors.PollSelector, Selectors.EpollSelector].map(lambda kind: Trial().run(kind)).sorted(key=lambda each: 0).at(-1)
class Loud(Selectors.SelectSelector):
    def register(self, fileobj, events, data=None):
        p("register", events); return super().register(fileobj, events, data)
    def unregister(self, fileobj):
        p("unregister"); return super().unregister(fileobj)
    def close(self):
        p("close"); super().close()
With(lambda: Loud()).do(lambda s: [s.register(b, 1), p(s.modify(b, 2, 5).data)])
class Mine(Selectors.BaseSelector):
    def register(self, fileobj, events, data=None): return (fileobj, events, data)
    def unregister(self, fileobj): p("gone", fileobj)
    def select(self, timeout=None): return []
    def get_map(self): return {1: "k"}
m = Mine(); p(m.modify(1, 2), m.get_key(1), m.close(), m.select()); told(lambda: m.get_key(2), KeyError)
told(Selectors.BaseSelector, TypeError)
p(Selectors.SelectorKey(1, 2, 3, 4))
""",
    ),
    "termios reads and changes a terminal": Pair(
        python="""
import os, termios
p = lambda *each: print(each)
def told(block, *kinds):
    try: p(block())
    except kinds as e: p(type(e).__name__)
m, t = os.openpty(); mode = termios.tcgetattr(t); p(mode, mode == termios.tcgetattr(t))
mode[3] &= ~(termios.ECHO | termios.ICANON); mode[6][termios.VMIN] = 3; mode[6][termios.VTIME] = b"\\x04"
p(termios.tcsetattr(t, termios.TCSAFLUSH, mode), termios.tcgetattr(t))
p(termios.tcsetwinsize(t, [24, 80]), termios.tcgetwinsize(t), termios.tcgetwinsize(m))
p(termios.tcdrain(t), termios.tcflush(t, termios.TCIOFLUSH), termios.tcsendbreak(t, 0), termios.tcflow(t, termios.TCOON))
try: termios.tcgetattr(os.pipe()[0])
except termios.error as e: p(e.args, str(e), isinstance(e, OSError))
told(lambda: termios.tcgetattr(1.5), TypeError); told(lambda: termios.tcgetattr("0"), TypeError); told(lambda: termios.tcgetattr(-1), ValueError)
told(lambda: termios.tcsetattr(t, 0, tuple(mode)), TypeError); told(lambda: termios.tcsetattr(t, 0, [1]), TypeError); told(lambda: termios.tcsetattr(t, 0, mode[:6] + [[1]]), TypeError)
told(lambda: termios.tcsetattr(t, 0, ["x"] + mode[1:]), TypeError); told(lambda: termios.tcsetattr(t, 77, mode), termios.error); told(lambda: termios.tcsetwinsize(t, (1, 2, 3)), TypeError)
p(termios.ECHO, termios.TCSANOW, termios.B9600, termios.NCCS)
""",
        poop="""
p = lambda *each: each.print()
told = lambda block, kind: Try(lambda: p(block())).except_(kind, lambda e: p(e.class_name())).run()
m, t = Os.openpty(); mode = Termios.tcgetattr(t); p(mode, mode == Termios.tcgetattr(t))
mode.at_put(3, mode.at(3) & (Termios.ECHO | Termios.ICANON).bit_invert()); mode.at(6).at_put(Termios.VMIN, 3); mode.at(6).at_put(Termios.VTIME, b"\\x04")
p(Termios.tcsetattr(t, Termios.TCSAFLUSH, mode), Termios.tcgetattr(t))
p(Termios.tcsetwinsize(t, [24, 80]), Termios.tcgetwinsize(t), Termios.tcgetwinsize(m))
p(Termios.tcdrain(t), Termios.tcflush(t, Termios.TCIOFLUSH), Termios.tcsendbreak(t, 0), Termios.tcflow(t, Termios.TCOON))
Try(lambda: Termios.tcgetattr(Os.pipe().at(0))).except_(Termios.error, lambda e: p(e.args, e.message(), e.is_instance(OSError))).run()
told(lambda: Termios.tcgetattr(1.5), TypeError); told(lambda: Termios.tcgetattr("0"), TypeError); told(lambda: Termios.tcgetattr(-1), ValueError)
told(lambda: Termios.tcsetattr(t, 0, tuple(mode)), TypeError); told(lambda: Termios.tcsetattr(t, 0, [1]), TypeError); told(lambda: Termios.tcsetattr(t, 0, mode.slice(0, 6) + [[1]]), TypeError)
told(lambda: Termios.tcsetattr(t, 0, ["x"] + mode.slice(1, 7)), TypeError); told(lambda: Termios.tcsetattr(t, 77, mode), Termios.error); told(lambda: Termios.tcsetwinsize(t, (1, 2, 3)), TypeError)
p(Termios.ECHO, Termios.TCSANOW, Termios.B9600, Termios.NCCS)
""",
    ),
    "tty changes a mode in place and a terminal at once": Pair(
        python="""
import os, termios, tty
p = lambda *each: print(each)
def told(block, *kinds):
    try: p(block())
    except kinds as e: p(type(e).__name__)
m, t = os.openpty(); was = tty.tcgetattr(t)
for make in (tty.cfmakeraw, tty.cfmakecbreak):
    mode = list(was); chars = mode[tty.CC]; p(make(mode), mode, mode[tty.CC] is chars, chars == was[6])
    mode[tty.CC][termios.VTIME] = 5; termios.tcsetattr(t, termios.TCSANOW, mode); p(termios.tcgetattr(t))
p(tty.setraw(t)); p(tty.setcbreak(t, when=termios.TCSANOW)); p(tty.tcgetattr(t))
told(lambda: tty.cfmakeraw(5), TypeError); told(lambda: tty.cfmakeraw((1, 2)), TypeError); told(lambda: tty.cfmakeraw([1]), IndexError)
told(lambda: tty.setraw("x"), TypeError); told(lambda: tty.setraw(t, 99), termios.error); told(lambda: tty.setcbreak(os.pipe()[0]), tty.error)
p(tty.IFLAG, tty.OFLAG, tty.CFLAG, tty.LFLAG, tty.ISPEED, tty.OSPEED, tty.CC, tty.ECHO, tty.error is termios.error)
""",
        poop="""
p = lambda *each: each.print()
told = lambda block, kind: Try(lambda: p(block())).except_(kind, lambda e: p(e.class_name())).run()
m, t = Os.openpty(); was = Tty.tcgetattr(t)
class Trial:
    def run(self, make):
        mode = list(was); chars = mode.at(Tty.CC); p(make(mode), mode, mode.at(Tty.CC).is_identical(chars), chars == was.at(6))
        mode.at(Tty.CC).at_put(Termios.VTIME, 5); Termios.tcsetattr(t, Termios.TCSANOW, mode); p(Termios.tcgetattr(t))
[Tty.cfmakeraw, Tty.cfmakecbreak].do(Trial().run)
p(Tty.setraw(t)); p(Tty.setcbreak(t, when=Termios.TCSANOW)); p(Tty.tcgetattr(t))
told(lambda: Tty.cfmakeraw(5), TypeError); told(lambda: Tty.cfmakeraw((1, 2)), TypeError); told(lambda: Tty.cfmakeraw([1]), IndexError)
told(lambda: Tty.setraw("x"), TypeError); told(lambda: Tty.setraw(t, 99), Termios.error); told(lambda: Tty.setcbreak(Os.pipe().at(0)), Tty.error)
p(Tty.IFLAG, Tty.OFLAG, Tty.CFLAG, Tty.LFLAG, Tty.ISPEED, Tty.OSPEED, Tty.CC, Tty.ECHO, Tty.error.is_identical(Termios.error))
""",
    ),
    "an XMLPullParser is fed a document in parts": Pair(
        python="""
import xml.etree.ElementTree as ET
p = lambda *each: print(each)
def told(block, *kinds):
    try: p(block())
    except kinds as e: p(type(e).__name__, str(e))
def kind(block, *kinds):
    try: p(block())
    except kinds as e: p(type(e).__name__)
x = ET.XMLPullParser(["start", "end"])
for part in ("<a k='1'><b>on", b"e</b", "", "><c/>"):
    p(x.feed(part)); [p(event, each.tag, each.text) for event, each in x.read_events()]
p(x.flush(), x.feed("</a>"), [event for event, each in x.read_events()], x.close(), list(x.read_events()))
told(lambda: x.feed("<a/>"), ValueError); told(x.flush, ValueError); kind(x.close, AttributeError)
x = ET.XMLPullParser(("start-ns", "end-ns", "comment", "pi", "end")); x.feed('<a xmlns:x="u"><!--c--><?t d?></a>')
for event, each in x.read_events(): p(event, each if event.endswith("ns") else each.text)
x = ET.XMLPullParser(); p(x.feed("<a><b></a>")); told(lambda: list(x.read_events()), ET.ParseError); p(list(x.read_events())); told(x.close, ET.ParseError)
told(lambda: ET.XMLPullParser(["no"]), ValueError); kind(lambda: ET.XMLPullParser(5), TypeError); kind(lambda: x.feed(5), TypeError)
class Counted(ET.XMLPullParser):
    def feed(self, data): p(len(data)); super().feed(data)
x = Counted(events=("end",)); x.feed(bytearray(b"<a/>")); i = x.read_events(); p(next(i)[1].tag, list(i), type(i).__name__)
""",
        poop="""
p = lambda *each: each.print()
told = lambda block, kind: Try(lambda: p(block())).except_(kind, lambda e: p(e.class_name(), e.message())).run()
kind = lambda block, kind: Try(lambda: p(block())).except_(kind, lambda e: p(e.class_name())).run()
x = ElementTree.XMLPullParser(["start", "end"])
("<a k='1'><b>on", b"e</b", "", "><c/>").do(lambda part: [p(x.feed(part)), x.read_events().do(lambda event, each: p(event, each.tag, each.text))])
p(x.flush(), x.feed("</a>"), list(x.read_events().map(lambda event, each: event)), x.close(), list(x.read_events()))
told(lambda: x.feed("<a/>"), ValueError); told(x.flush, ValueError); kind(x.close, AttributeError)
x = ElementTree.XMLPullParser(("start-ns", "end-ns", "comment", "pi", "end")); x.feed('<a xmlns:x="u"><!--c--><?t d?></a>')
x.read_events().do(lambda event, each: p(event, event.endswith("ns").if_true_if_false(lambda: each, lambda: each.text)))
x = ElementTree.XMLPullParser(); p(x.feed("<a><b></a>")); told(lambda: list(x.read_events()), ElementTree.ParseError); p(list(x.read_events())); told(x.close, ElementTree.ParseError)
told(lambda: ElementTree.XMLPullParser(["no"]), ValueError); kind(lambda: ElementTree.XMLPullParser(5), TypeError); kind(lambda: x.feed(5), TypeError)
class Counted(ElementTree.XMLPullParser):
    def feed(self, data): p(data.len()); super().feed(data)
x = Counted(events=("end",)); x.feed(bytearray(b"<a/>")); i = x.read_events(); p(i.next().at(1).tag, list(i), i.class_name())
""",
    ),
    "a SimpleNamespace holds what it is given": Pair(
        python="""
import copy, json, pickle, pprint
from types import SimpleNamespace
p = lambda *each: print(each)
def told(block, *kinds):
    try: p(block())
    except kinds as e: p(type(e).__name__)
n = SimpleNamespace(a=1, name="x", format=3, self=4, print=5); p(n, n.name, n.format, n.self)
n.a += 1; n.b = [1]; del n.format; p(n, n == SimpleNamespace(b=[1], a=2, print=5, self=4, name="x"), n != SimpleNamespace(), n == 5)
p(SimpleNamespace([("a", 1)], b=2), SimpleNamespace({"a b": 1, "": 2}, c=3), SimpleNamespace({}), SimpleNamespace({"a": 1}, a=2), SimpleNamespace(**{"a": None}))
told(lambda: n.zz, AttributeError); told(lambda: hash(n), TypeError); told(lambda: n < n, TypeError); told(lambda: delattr(n, "q"), AttributeError)
told(lambda: SimpleNamespace({1: 2}), TypeError); told(lambda: SimpleNamespace(5), TypeError); told(lambda: SimpleNamespace(1, 2), TypeError); told(lambda: SimpleNamespace(None), TypeError); told(lambda: SimpleNamespace([1]), TypeError); told(lambda: SimpleNamespace([(1, 2, 3)]), ValueError)
n.me = n; p(n, [n])
class S(SimpleNamespace):
    z = 1
    def hi(self): return self.a
class W(SimpleNamespace):
    def __init__(self, x): self.x = x
s = S(a=3); p(s, s.hi(), s.z, s == SimpleNamespace(a=3), W(3)); s.me = s; p(s, copy.deepcopy(s))
p(copy.replace(SimpleNamespace(a=1), b=2, a=5), copy.replace(S(a=1), a=2)); told(lambda: copy.replace(W(1), x=2), TypeError)
k = SimpleNamespace(a=[1], b=SimpleNamespace(c=2)); c = copy.copy(k); d = copy.deepcopy(k); k.a.append(2); k.z = 1; p(c, d)
pprint.pprint(SimpleNamespace(aaaa="x" * 40, bbbb="y" * 40, c=[1, 2], d=S(a="z" * 80, b=1))); pprint.pprint(n, width=20)
p(json.loads('{"a": {"b": [1, {"c": null}]}}', object_hook=SimpleNamespace)); told(lambda: json.dumps(k), TypeError)
q = pickle.loads(pickle.dumps([k, k])); p(q, q[0] == k, q[0] is q[1], pickle.loads(pickle.dumps(S(a=1))), pickle.loads(pickle.dumps(n)))
""",
        poop="""
p = lambda *each: each.print()
told = lambda block, kind: Try(lambda: p(block())).except_(kind, lambda e: p(e.class_name())).run()
n = SimpleNamespace(a=1, name="x", format=3, self=4, print=5); p(n, n.name, n.format, n.self)
n.a += 1; n.b = [1]; del n.format; p(n, n == SimpleNamespace(b=[1], a=2, print=5, self=4, name="x"), n != SimpleNamespace(), n == 5)
p(SimpleNamespace([("a", 1)], b=2), SimpleNamespace({"a b": 1, "": 2}, c=3), SimpleNamespace({}), SimpleNamespace({"a": 1}, a=2), SimpleNamespace(**{"a": None}))
told(lambda: n.zz, AttributeError); told(lambda: n.hash(), TypeError); told(lambda: n < n, TypeError); told(lambda: n.del_attr("q"), AttributeError)
told(lambda: SimpleNamespace({1: 2}), TypeError); told(lambda: SimpleNamespace(5), TypeError); told(lambda: SimpleNamespace(1, 2), TypeError); told(lambda: SimpleNamespace(None), TypeError); told(lambda: SimpleNamespace([1]), TypeError); told(lambda: SimpleNamespace([(1, 2, 3)]), ValueError)
n.me = n; p(n, [n])
class S(SimpleNamespace):
    z = 1
    def hi(self): return self.a
class W(SimpleNamespace):
    def __init__(self, x): self.x = x
s = S(a=3); p(s, s.hi(), s.z, s == SimpleNamespace(a=3), W(3)); s.me = s; p(s, Copy.deepcopy(s))
p(Copy.replace(SimpleNamespace(a=1), b=2, a=5), Copy.replace(S(a=1), a=2)); told(lambda: Copy.replace(W(1), x=2), TypeError)
k = SimpleNamespace(a=[1], b=SimpleNamespace(c=2)); c = Copy.copy(k); d = Copy.deepcopy(k); k.a.append(2); k.z = 1; p(c, d)
Pprint.pprint(SimpleNamespace(aaaa="x" * 40, bbbb="y" * 40, c=[1, 2], d=S(a="z" * 80, b=1))); Pprint.pprint(n, width=20)
p(Json.loads('{"a": {"b": [1, {"c": null}]}}', object_hook=SimpleNamespace)); told(lambda: Json.dumps(k), TypeError)
q = Pickle.loads(Pickle.dumps([k, k])); p(q, q.at(0) == k, q.at(0).is_identical(q.at(1)), Pickle.loads(Pickle.dumps(S(a=1))), Pickle.loads(Pickle.dumps(n)))
""",
    ),
    "pwd and grp answer the system's accounts": Pair(
        python="""
import grp, pwd
p = lambda *each: print(each)
def told(block, *kinds):
    try: p(block())
    except kinds as e: p(type(e).__name__)
root = pwd.getpwnam("root"); p(root, root.pw_dir, root[2], root == pwd.getpwuid(0), len(pwd.getpwall()))
told(lambda: pwd.getpwnam("no such"), KeyError); told(lambda: pwd.getpwuid(-7), KeyError); told(lambda: pwd.getpwuid(1.5), TypeError)
told(lambda: pwd.getpwnam(b"root"), TypeError); told(lambda: pwd.getpwnam("a\\0"), ValueError)
staff = grp.getgrgid(id=0); p(staff, staff == grp.getgrnam(name=staff.gr_name), len(grp.getgrall()))
staff.gr_mem.append("ana"); p(staff.gr_mem, staff, staff[3] is staff.gr_mem)
told(lambda: grp.getgrnam("no such"), KeyError); told(lambda: grp.getgrgid("0"), TypeError)
p(pwd.struct_passwd("abcdefg"), grp.struct_group(["g", "x", 1, ["a"]])); told(lambda: grp.struct_group([1]), TypeError)
""",
        poop="""
p = lambda *each: each.print()
told = lambda block, kind: Try(lambda: p(block())).except_(kind, lambda e: p(e.class_name())).run()
root = Pwd.getpwnam("root"); p(root, root.pw_dir, root.at(2), root == Pwd.getpwuid(0), Pwd.getpwall().len())
told(lambda: Pwd.getpwnam("no such"), KeyError); told(lambda: Pwd.getpwuid(-7), KeyError); told(lambda: Pwd.getpwuid(1.5), TypeError)
told(lambda: Pwd.getpwnam(b"root"), TypeError); told(lambda: Pwd.getpwnam("a\\0"), ValueError)
staff = Grp.getgrgid(id=0); p(staff, staff == Grp.getgrnam(name=staff.gr_name), Grp.getgrall().len())
staff.gr_mem.append("ana"); p(staff.gr_mem, staff, staff.at(3).is_identical(staff.gr_mem))
told(lambda: Grp.getgrnam("no such"), KeyError); told(lambda: Grp.getgrgid("0"), TypeError)
p(Pwd.struct_passwd("abcdefg"), Grp.struct_group(["g", "x", 1, ["a"]])); told(lambda: Grp.struct_group([1]), TypeError)
""",
    ),
    "the environment merges with a dict": Pair(
        python="""
import os
p = lambda *each: print(each)
for k in list(os.environ): del os.environ[k]
os.environ["A"] = "1"
p(os.environ | {"B": "2"}, {"A": "0", "B": "2"} | os.environ, type(os.environ | {}) is dict)
os.environ |= {"C": "3"}; os.environ |= [("D", "4")]; p(sorted(os.environ.items()), os.environb[b"C"])
p(os.environb | {b"z": b"y"})
for bad in lambda: os.environ | 5, lambda: [1] | os.environ:
    try: bad()
    except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
Os.environ.keys().do(lambda k: Os.environ.pop(k))
Os.environ.at_put("A", "1")
p(Os.environ | {"B": "2"}, {"A": "0", "B": "2"} | Os.environ, (Os.environ | {}).class_() == dict)
Os.environ |= {"C": "3"}; Os.environ |= [("D", "4")]; p(Os.environ.items().sorted(), Os.environb.at(b"C"))
p(Os.environb | {b"z": b"y"})
(lambda: Os.environ | 5, lambda: [1] | Os.environ).do(lambda bad: Try(bad).except_(TypeError, lambda e: p("no")).run())
""",
    ),
    "Copy.replace changes a field of a struct sequence": Pair(
        python="""
import copy, grp, os, pwd, sys, time
p = lambda *each: print(each)
m = copy.replace(time.gmtime(0), tm_year=2000); p(m.tm_year, m[0], m.tm_zone, len(m), m == time.gmtime(0))
s = copy.replace(os.terminal_size((80, 24)), columns=100); p(s.columns, s.lines, s[0])
p(copy.replace(os.uname(), sysname="X").sysname, copy.replace(sys.version_info, minor=99)[:2])
u = copy.replace(pwd.getpwuid(0), pw_name="me"); p(u.pw_name, u[0], u.pw_uid)
p(copy.replace(grp.getgrgid(0), gr_mem=["a"]).gr_mem)
for bad in lambda: copy.replace(time.gmtime(0), zz=1), lambda: copy.replace(os.stat("/"), st_size=1):
    try: bad()
    except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
m = Copy.replace(Time.gmtime(0), tm_year=2000); p(m.tm_year, m.at(0), m.tm_zone, m.len(), m == Time.gmtime(0))
s = Copy.replace(Os.terminal_size((80, 24)), columns=100); p(s.columns, s.lines, s.at(0))
p(Copy.replace(Os.uname(), sysname="X").sysname, Copy.replace(Sys.version_info, minor=99).slice(None, 2))
u = Copy.replace(Pwd.getpwuid(0), pw_name="me"); p(u.pw_name, u.at(0), u.pw_uid)
p(Copy.replace(Grp.getgrgid(0), gr_mem=["a"]).gr_mem)
(lambda: Copy.replace(Time.gmtime(0), zz=1), lambda: Copy.replace(Os.stat("/"), st_size=1)).do(lambda bad: Try(bad).except_(TypeError, lambda e: p("no")).run())
""",
    ),
    "a ParsingError takes more lines": Pair(
        python="""
import configparser
p = lambda *each: print(each)
e = configparser.ParsingError("s"); e.append(1, "one"); e.append(12, "two"); p(str(e), e.errors, e.source)
f = configparser.ParsingError("t"); f.append(3, "three"); p(e.combine([f]) is e, str(e), len(e.errors))
""",
        poop="""
p = lambda *each: each.print()
e = Configparser.ParsingError("s"); e.append(1, "one"); e.append(12, "two"); p(str(e), e.errors, e.source)
f = Configparser.ParsingError("t"); f.append(3, "three"); p(e.combine([f]).is_identical(e), str(e), e.errors.len())
""",
    ),
    "a defaultdict is given another factory": Pair(
        python="""
from collections import defaultdict
p = lambda *each: print(each)
d = defaultdict(list); d["a"]; d.default_factory = int; p(d["b"], d.default_factory is int, d)
d.default_factory = None; p(d.default_factory)
try: d["c"]
except KeyError: p("no", d)
""",
        poop="""
p = lambda *each: each.print()
d = defaultdict(list); d.at("a"); d.default_factory = int; p(d.at("b"), d.default_factory == int, d)
d.default_factory = None; p(d.default_factory)
Try(lambda: d.at("c")).except_(KeyError, lambda e: p("no", d)).run()
""",
    ),
    "an enum checks the order it is given": Pair(
        python="""
from enum import Enum
p = lambda *each: print(each)
class Color(Enum):
    _order_ = "red, green blue"
    red = 1
    green = 2
    blue = 3
class Shade(Enum):
    _order_ = ["dark", "light"]
    dark = 1
    light = 2
p(len(Color), Color.red.value, len(Shade))
def wrong():
    class Bad(Enum):
        _order_ = "b a"
        a = 1
        b = 2
try: wrong()
except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
class Color(Enum):
    _order_ = "red, green blue"
    red = 1
    green = 2
    blue = 3
class Shade(Enum):
    _order_ = ["dark", "light"]
    dark = 1
    light = 2
p(Color.len(), Color.red.value, Shade.len())
class Maker:
    def wrong(self):
        class Bad(Enum):
            _order_ = "b a"
            a = 1
            b = 2
Try(lambda: Maker().wrong()).except_(TypeError, lambda e: p("no")).run()
""",
    ),
    "an enum's member is named name or value": Pair(
        python="""
from enum import Enum, Flag, IntEnum
p = lambda *each: print(each)
class Field(Enum):
    name = "n"
    value = "v"
    size = "s"
p(Field.name == Field("n"), Field.value == Field("v"), Field.name == Field.value)
p(Field.name.name, Field.name.value, Field.value.name, Field.value.value, Field.size.name, Field.size.value)
p([each.name for each in Field])
class Bit(IntEnum):
    real = 1
    bit_length = 2
p(Bit.real == 1, Bit.bit_length == 2, Bit.bit_length.value, Bit.bit_length.name, Bit.real.real)
class Both(Flag):
    name = 1
    b = 2
p((Both.name | Both.b).value, Both.name.name)
""",
        poop="""
p = lambda *each: each.print()
class Field(Enum):
    name = "n"
    value = "v"
    size = "s"
p(Field.name == Field("n"), Field.value == Field("v"), Field.name == Field.value)
p(Field.name.name, Field.name.value, Field.value.name, Field.value.value, Field.size.name, Field.size.value)
p(list(Field.map(lambda each: each.name)))
class Bit(IntEnum):
    real = 1
    bit_length = 2
p(Bit.real == 1, Bit.bit_length == 2, Bit.bit_length.value, Bit.bit_length.name, Bit.real.real)
class Both(Flag):
    name = 1
    b = 2
p((Both.name | Both.b).value, Both.name.name)
""",
    ),
    "a singledispatchmethod is written over a classmethod": Pair(
        python="""
import functools
p = lambda *each: print(each)
class Reader:
    @functools.singledispatchmethod
    @classmethod
    def of(cls, x): return cls.__name__, x
    @of.register
    @classmethod
    def _(cls, x: int): return cls.__name__, "int", x
    @of.register(str)
    @classmethod
    def _(cls, x): return cls.__name__, "str", x
    @functools.singledispatchmethod
    @staticmethod
    def neg(x): return "any", x
    @neg.register
    @staticmethod
    def _(x: int): return -x
class Sub(Reader): pass
p(Reader.of(1.5), Reader.of(1), Reader.of("a"), Sub.of(1), Reader().of("a"), Reader.neg(1), Reader().neg("a"))
""",
        poop="""
p = lambda *each: each.print()
class Reader:
    @Functools.singledispatchmethod
    @classmethod
    def of(cls, x): return cls.name(), x
    @of.register
    @classmethod
    def _(cls, x: int): return cls.name(), "int", x
    @of.register(str)
    @classmethod
    def _(cls, x): return cls.name(), "str", x
    @Functools.singledispatchmethod
    @staticmethod
    def neg(x): return "any", x
    @neg.register
    @staticmethod
    def _(x: int): return x.negated()
class Sub(Reader): pass
p(Reader.of(1.5), Reader.of(1), Reader.of("a"), Sub.of(1), Reader().of("a"), Reader.neg(1), Reader().neg("a"))
""",
    ),
    "what Python refers to weakly is referred to weakly": Pair(
        python="""
import argparse, array, calendar, concurrent.futures, configparser, contextlib, contextvars, functools, graphlib, hashlib, io, ipaddress, itertools, json, mmap, plistlib, queue, random, re, sched, socket, sqlite3, string, struct, subprocess, tempfile, threading, time, uuid, weakref, zoneinfo
from collections import ChainMap, Counter, OrderedDict, defaultdict, deque
from datetime import date
from decimal import Decimal
from fractions import Fraction
p = lambda *each: print(each)
some = (
    {1},
    frozenset({1}),
    deque([1]),
    array.array('i', [1]),
    functools.partial(p, 1),
    io.BytesIO(b'a'),
    io.StringIO('a'),
    memoryview(b'ab'),
    (lambda: 1),
    OrderedDict(),
    Counter(),
    ChainMap(),
    ipaddress.ip_address('1.1.1.1'),
    ipaddress.ip_network('::/64'),
    uuid.uuid4(),
    random.Random(1),
    threading.Lock(),
    threading.Thread(),
    threading.Event(),
    queue.Queue(),
    queue.SimpleQueue(),
    argparse.ArgumentParser(),
    argparse.Namespace(),
    configparser.ConfigParser(),
    string.Template('a'),
    struct.Struct('i'),
    sched.scheduler(),
    json.JSONDecoder(),
    socket.socket(),
    graphlib.TopologicalSorter(),
    contextvars.copy_context(),
    sqlite3.connect(':memory:').cursor(),
    concurrent.futures.Future(),
    mmap.mmap(-1, 10),
    calendar.Calendar(),
    functools.lru_cache(lambda: 1),
    contextlib.nullcontext(),
    plistlib.UID(1),
    tempfile.TemporaryFile(),
    zoneinfo.ZoneInfo('UTC'),
    subprocess.run(['true']),
    itertools.tee([1])[0],
)
p([weakref.ref(each)() is each for each in some])
def refused(each):
    try: weakref.ref(each)
    except TypeError: return True
p([refused(each) for each in (
    1,
    'a',
    1.5,
    None,
    [1],
    {1: 2},
    (1,),
    b'a',
    bytearray(b'a'),
    defaultdict(list),
    Decimal(1),
    Fraction(1, 2),
    range(3),
    iter([1]),
    re.match('a', 'a'),
    time.gmtime(0),
    date(2020, 1, 1),
    hashlib.md5(),
)])
s = {1}; r = weakref.ref(s); d = weakref.WeakValueDictionary(a=s); p(r() == {1}, len(d)); del s; p(r(), len(d))
t = threading.Thread(); seen = weakref.WeakSet([t]); p(t in seen)
""",
        poop="""
p = lambda *each: each.print()
some = (
    {1},
    frozenset({1}),
    deque([1]),
    Array('i', [1]),
    Functools.partial(p, 1),
    Io.BytesIO(b'a'),
    Io.StringIO('a'),
    memoryview(b'ab'),
    (lambda: 1),
    OrderedDict(),
    Counter(),
    ChainMap(),
    Ipaddress.ip_address('1.1.1.1'),
    Ipaddress.ip_network('::/64'),
    Uuid.uuid4(),
    Random.Random(1),
    Threading.Lock(),
    Threading.Thread(),
    Threading.Event(),
    Queue.Queue(),
    Queue.SimpleQueue(),
    Argparse.ArgumentParser(),
    Argparse.Namespace(),
    Configparser.ConfigParser(),
    String.Template('a'),
    Struct('i'),
    Sched.scheduler(),
    Json.JSONDecoder(),
    Socket.socket(),
    Graphlib.TopologicalSorter(),
    Contextvars.copy_context(),
    Sqlite3.connect(':memory:').cursor(),
    Concurrent.futures.Future(),
    Mmap.mmap(-1, 10),
    Calendar.Calendar(),
    Functools.lru_cache(lambda: 1),
    Contextlib.nullcontext(),
    Plistlib.UID(1),
    Tempfile.TemporaryFile(),
    ZoneInfo('UTC'),
    Subprocess.run(['true']),
    Itertools.tee([1]).at(0),
)
p(list(some.map(lambda each: Weakref.ref(each)().is_identical(each))))
p(list((
    1,
    'a',
    1.5,
    None,
    [1],
    {1: 2},
    (1,),
    b'a',
    bytearray(b'a'),
    defaultdict(list),
    Decimal(1),
    Fraction(1, 2),
    range(3),
    [1].iter(),
    Re.match('a', 'a'),
    Time.gmtime(0),
    Date(2020, 1, 1),
    Hashlib.md5(),
).map(
    lambda each: Try(lambda: Weakref.ref(each).is_none()).except_(TypeError, lambda e: True).run()
)))
s = {1}; r = Weakref.ref(s); d = Weakref.WeakValueDictionary(a=s); p(r() == {1}, d.len()); del s; p(r(), d.len())
t = Threading.Thread(); seen = Weakref.WeakSet([t]); p(seen.includes(t))
""",
    ),
    "a protocol's methods are asked of a class": Pair(
        python="""
import abc, typing
p = lambda *each: print(each)
@typing.runtime_checkable
class Runs(typing.Protocol):
    def run(self): ...
@typing.runtime_checkable
class Named(typing.Protocol):
    label: str
    def run(self): ...
class Dog:
    def run(self): return 1
class Cat: pass
class Tagged(Dog):
    label = "x"
p(issubclass(Dog, Runs), issubclass(Cat, Runs), isinstance(Dog(), Runs), isinstance(Cat(), Runs), issubclass(int, Runs))
p(isinstance(Dog(), Named), isinstance(Tagged(), Named))
try: issubclass(Dog, Named)
except TypeError as e: p(str(e))
class Shape(typing.Protocol):
    @abc.abstractmethod
    def area(self): ...
class Blob(Shape): pass
class Square(Shape):
    def area(self): return 4
for each in Shape, Blob, Square:
    try: p(each().area())
    except TypeError: p("abstract")
""",
        poop="""
p = lambda *each: each.print()
@Typing.runtime_checkable
class Runs(Typing.Protocol):
    def run(self): ...
@Typing.runtime_checkable
class Named(Typing.Protocol):
    label: str
    def run(self): ...
class Dog:
    def run(self): return 1
class Cat: pass
class Tagged(Dog):
    label = "x"
p(Dog.is_subclass(Runs), Cat.is_subclass(Runs), Dog().is_instance(Runs), Cat().is_instance(Runs), int.is_subclass(Runs))
p(Dog().is_instance(Named), Tagged().is_instance(Named))
Try(lambda: Dog.is_subclass(Named)).except_(TypeError, lambda e: p(e.message())).run()
class Shape(Typing.Protocol):
    @Abc.abstractmethod
    def area(self): ...
class Blob(Shape): pass
class Square(Shape):
    def area(self): return 4
(Shape, Blob, Square).do(lambda each: Try(lambda: p(each().area())).except_(TypeError, lambda e: p("abstract")).run())
""",
    ),
    "a number and a named tuple have a value whatever the program's __init__ does": Pair(
        python="""
from collections import namedtuple
from decimal import Decimal, InvalidOperation
from fractions import Fraction
p = lambda *each: print(each)
class Price(Decimal):
    def __init__(self, amount): self.seen = amount
class Half(Fraction):
    def __init__(self, a, b): self.seen = a
class Point(namedtuple("Point", "x y", defaults=[5])):
    def __init__(self, x, y=5): self.total = x + y
q = Price("1.5"); p(q + 1, q.seen); h = Half(1, 2); p(h + 1, h.seen)
a = Point(1, 2); p(a, a.total, a.x); b = Point(x=1); p(b, b.total)
try: Price("zz")
except InvalidOperation: p("no")
""",
        poop="""
p = lambda *each: each.print()
class Price(Decimal):
    def __init__(self, amount): self.seen = amount
class Half(Fraction):
    def __init__(self, a, b): self.seen = a
class Point(namedtuple("Point", "x y", defaults=[5])):
    def __init__(self, x, y=5): self.total = x + y
q = Price("1.5"); p(q + 1, q.seen); h = Half(1, 2); p(h + 1, h.seen)
a = Point(1, 2); p(a, a.total, a.x); b = Point(x=1); p(b, b.total)
Try(lambda: Price("zz")).except_(Decimal.InvalidOperation, lambda e: p("no")).run()
""",
    ),
    "a Decimal is built from a list, and an Overflow is caught as Rounded": Pair(
        python="""
import decimal
p = lambda *each: print(each)
p(decimal.Decimal([0, [1, 2], -1]), decimal.Decimal((1, [3], 2)))
for kind in decimal.Rounded, decimal.Inexact, ArithmeticError:
    try: decimal.Decimal(10) ** 10 ** 9 * decimal.Decimal(10) ** 10 ** 9
    except kind as e: p(type(e).__name__)
for b in decimal.Inexact, decimal.Rounded, decimal.Subnormal: p(issubclass(decimal.Overflow, b), issubclass(decimal.Underflow, b))
""",
        poop="""
p = lambda *each: each.print()
p(Decimal([0, [1, 2], -1]), Decimal((1, [3], 2)))
(Decimal.Rounded, Decimal.Inexact, ArithmeticError).do(
    lambda kind: Try(lambda: Decimal(10) ** 10 ** 9 * Decimal(10) ** 10 ** 9).except_(kind, lambda e: p(e.kind().name())).run()
)
(Decimal.Inexact, Decimal.Rounded, Decimal.Subnormal).do(lambda b: p(Decimal.Overflow.is_subclass(b), Decimal.Underflow.is_subclass(b)))
""",
    ),
    "an exception's own fields are assigned": Pair(
        python="""
p = lambda *each: print(each)
u = UnicodeEncodeError("ascii", "abcd", 0, 1, "x"); u.end = 3; u.reason = "y"; p(u.end, str(u))
u = UnicodeDecodeError("ascii", b"abcd", 0, 1, "x"); u.start = 1; u.end = 2; u.encoding = "z"; p(str(u))
s = SystemExit(1); s.code = 5; p(s.code)
""",
        poop="""
p = lambda *each: each.print()
u = UnicodeEncodeError("ascii", "abcd", 0, 1, "x"); u.end = 3; u.reason = "y"; p(u.end, str(u))
u = UnicodeDecodeError("ascii", b"abcd", 0, 1, "x"); u.start = 1; u.end = 2; u.encoding = "z"; p(str(u))
s = SystemExit(1); s.code = 5; p(s.code)
""",
    ),
    "Operator.concat joins a deque and a program's own sequence": Pair(
        python="""
import array, operator
from collections import deque
p = lambda *each: print(each)
class Row:
    def __init__(self, xs): self.xs = xs
    def __getitem__(self, i): return self.xs[i]
    def __add__(self, other): return Row(self.xs + other.xs)
p(operator.concat(deque([1]), deque([2])), operator.concat(array.array("i", [1]), array.array("i", [2])))
p(operator.concat(Row([1]), Row([2])).xs)
d = deque([1]); p(operator.iconcat(d, [2]) is d, d)
for bad in lambda: operator.concat(1, 2), lambda: operator.concat({1}, {2}):
    try: bad()
    except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
class Row:
    def __init__(self, xs): self.xs = xs
    def __getitem__(self, i): return self.xs.at(i)
    def __add__(self, other): return Row(self.xs + other.xs)
p(Operator.concat(deque([1]), deque([2])), Operator.concat(Array("i", [1]), Array("i", [2])))
p(Operator.concat(Row([1]), Row([2])).xs)
d = deque([1]); p(Operator.iconcat(d, [2]).is_identical(d), d)
(lambda: Operator.concat(1, 2), lambda: Operator.concat({1}, {2})).do(lambda bad: Try(bad).except_(TypeError, lambda e: p("no")).run())
""",
    ),
    "pow takes its exponent and its modulus by name": Pair(
        python="""
p = lambda *each: print(each)
p(pow(3, 4, mod=5), pow(3, exp=4, mod=5), pow(True, 2, mod=5), pow(2.0, exp=2))
from decimal import Decimal
from fractions import Fraction
p(pow(Decimal(3), 4, mod=5), pow(Fraction(1, 2), 2, None), pow(1j, 2, None))
""",
        poop="""
p = lambda *each: each.print()
p((3).pow(4, mod=5), (3).pow(exp=4, mod=5), True.pow(2, mod=5), (2.0).pow(exp=2))
p(Decimal(3).pow(4, mod=5), Fraction(1, 2).pow(2, None), (1j).pow(2, None))
""",
    ),
    "a program's own int Flag combines with a member and an int": Pair(
        python="""
p = lambda *each: print(each)
from enum import Flag
class F(int, Flag):
    A = 1
    B = 2
    C = 4
p(str(F.A | F.B), str(~F.A), str(F.A | 2), str(2 | F.A), str(F.A & 1), str(F.A ^ 3))
p(F.A + 2, str(F(3)), [str(m) for m in F(3)], F.A in F(3), F(3) + 1)
try: F.A | 16
except ValueError: p("no")
""",
        poop="""
p = lambda *each: each.print()
class F(int, Flag):
    A = 1
    B = 2
    C = 4
p(str(F.A | F.B), str(F.A.bit_invert()), str(F.A | 2), str(2 | F.A), str(F.A & 1), str(F.A ^ 3))
p(F.A + 2, str(F(3)), list(F(3).list().map(lambda m: str(m))), F(3).includes(F.A), F(3) + 1)
Try(lambda: F.A | 16).except_(ValueError, lambda e: p("no")).run()
""",
    ),
    "an enum extends a program's own int or str": Pair(
        python="""
p = lambda *each: print(each)
from enum import Enum, Flag
class Level(int):
    def twice(self): return self * 2
class X(Level, Enum):
    a = 1
    b = 5
p(str(X.a), X.b.twice(), str(X(5)), X.b + 1, type(X.a.value).__name__)
class Name(str): pass
class Y(Name, Enum):
    a = "q"
p(str(Y.a), Y.a.upper(), str(Y("q")))
class Z(Level, Flag):
    a = 1
    b = 2
p(str(Z.a | Z.b))
X = Enum("X", "a b", type=int)
p(X.a + 1, str(X.a), str(X(2)))
p(Enum("Y", {"a": "q"}, type=str).a.upper(), Enum("Z", "a b", type=Level).b.twice())
""",
        poop="""
p = lambda *each: each.print()
class Level(int):
    def twice(self): return self * 2
class X(Level, Enum):
    a = 1
    b = 5
p(str(X.a), X.b.twice(), str(X(5)), X.b + 1, X.a.value.class_name())
class Name(str): pass
class Y(Name, Enum):
    a = "q"
p(str(Y.a), Y.a.upper(), str(Y("q")))
class Z(Level, Flag):
    a = 1
    b = 2
p(str(Z.a | Z.b))
X = Enum("X", "a b", type=int)
p(X.a + 1, str(X.a), str(X(2)))
p(Enum("Y", {"a": "q"}, type=str).a.upper(), Enum("Z", "a b", type=Level).b.twice())
""",
    ),
    "an enum leaves out a list of names and a StrEnum refuses a number": Pair(
        python="""
p = lambda *each: print(each)
from enum import Enum, StrEnum
class X(Enum):
    _ignore_ = ["x", "y"]
    x = 3
    y = 4
    RED = 1
p(list(X.__members__))
class S(StrEnum):
    A = b"x", "utf-8"
p(str(S.A))
def number():
    class T(StrEnum):
        A = 1
try: number()
except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
class X(Enum):
    _ignore_ = ["x", "y"]
    x = 3
    y = 4
    RED = 1
p(X.members())
class S(StrEnum):
    A = b"x", "utf-8"
p(str(S.A))
class N(Object):
    def number(self):
        class T(StrEnum):
            A = 1
Try(lambda: N().number()).except_(TypeError, lambda e: p("no")).run()
""",
    ),
    "a stream redirected to None drops what is printed": Pair(
        python="""
from contextlib import redirect_stderr, redirect_stdout
with redirect_stdout(None) as t: print("dropped")
print(t)
with redirect_stderr(None) as t: pass
print(t)
""",
        poop="""
With(lambda: Contextlib.redirect_stdout(None)).do(lambda t: "dropped".print())
With(lambda: Contextlib.redirect_stdout(None)).do(lambda t: t).print()
With(lambda: Contextlib.redirect_stderr(None)).do(lambda t: t).print()
""",
    ),
    "a Fraction is built from an object with as_integer_ratio": Pair(
        python="""
p = lambda *each: print(each)
from fractions import Fraction
class R:
    def as_integer_ratio(self): return (14, 6)
p(Fraction(R()), Fraction.from_number(R()))
class B: pass
try: Fraction(B())
except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
class R(Object):
    def as_integer_ratio(self): return (14, 6)
p(Fraction(R()), Fraction.from_number(R()))
class B(Object): pass
Try(lambda: Fraction(B())).except_(TypeError, lambda e: p("no")).run()
""",
    ),
    "a Decimal's operands are named": Pair(
        python="""
p = lambda *each: print(each)
from decimal import Decimal
a, b = Decimal("9.9"), Decimal(7)
p(a.compare(other=b), a.fma(third=Decimal("0.9"), other=b), a.max(other=b), a.min(other=b))
p(a.copy_sign(other=b), a.remainder_near(other=b), a.same_quantum(other=b), b.scaleb(other=2))
""",
        poop="""
p = lambda *each: each.print()
a, b = Decimal("9.9"), Decimal(7)
p(a.compare(other=b), a.fma(third=Decimal("0.9"), other=b), a.max(other=b), a.min(other=b))
p(a.copy_sign(other=b), a.remainder_near(other=b), a.same_quantum(other=b), b.scaleb(other=2))
""",
    ),
    "a cache's info is a named tuple": Pair(
        python="""
p = lambda *each: print(each)
import functools
f = functools.lru_cache(maxsize=4)(lambda x: x)
f(1), f(1)
hits, misses, maxsize, currsize = f.cache_info()
p(hits, misses, maxsize, currsize, f.cache_info() == (1, 1, 4, 1), f.cache_info()[0])
print(str(f.cache_info()))
""",
        poop="""
p = lambda *each: each.print()
f = Functools.lru_cache(maxsize=4)(lambda x: x)
f(1), f(1)
hits, misses, maxsize, currsize = f.cache_info()
p(hits, misses, maxsize, currsize, f.cache_info() == (1, 1, 4, 1), f.cache_info().at(0))
str(f.cache_info()).print()
""",
    ),
    "cmp_to_key takes any number for an answer": Pair(
        python="""
p = lambda *each: print(each)
import functools
p(sorted([3, 1, 2], key=functools.cmp_to_key(lambda a, b: (a - b) / 2)))
p(sorted([3, 1, 2], key=functools.cmp_to_key(lambda a, b: a > b)))
""",
        poop="""
p = lambda *each: each.print()
p([3, 1, 2].sorted(key=Functools.cmp_to_key(lambda a, b: (a - b) / 2)))
p([3, 1, 2].sorted(key=Functools.cmp_to_key(lambda a, b: a > b)))
""",
    ),
    "a group is built from any sequence of exceptions": Pair(
        python="""
p = lambda *each: print(each)
from collections import deque
p(len(ExceptionGroup("a", deque([ValueError("x"), KeyError("y")])).exceptions))
try: ExceptionGroup("a", {ValueError("x")})
except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
p(ExceptionGroup("a", deque([ValueError("x"), KeyError("y")])).exceptions.len())
Try(lambda: ExceptionGroup("a", {ValueError("x")})).except_(TypeError, lambda e: p("no")).run()
""",
    ),
    "a dialect is any class or object with its settings": Pair(
        python="""
p = lambda *each: print(each)
import csv
class Semi:
    delimiter = ";"
p(next(csv.reader(["a;b"], Semi)), next(csv.reader(["a;b"], Semi())))
class Own:
    def __init__(self, d): self.delimiter = d
p(next(csv.reader(["a|b"], Own("|"))))
""",
        poop="""
p = lambda *each: each.print()
class Semi(Object):
    delimiter = ";"
p(Csv.reader(["a;b"], Semi).next(), Csv.reader(["a;b"], Semi()).next())
class Own(Object):
    def __init__(self, d): self.delimiter = d
p(Csv.reader(["a|b"], Own("|")).next())
""",
    ),
    "an iterator hints at what is left, and delitem refuses None": Pair(
        python="""
p = lambda *each: print(each)
import operator
i = iter([1, 2, 3])
p(operator.length_hint(i), next(i), operator.length_hint(i))
p(*(operator.length_hint(iter(x)) for x in (range(5), "abc", b"ab", (1,), {1: 2}, {1})))
p(operator.length_hint(map(str, [1, 2])), operator.length_hint(reversed([1, 2])))
xs = [1, 2, 3]
try: operator.delitem(xs, None)
except TypeError: p("no", xs)
d = {None: 1}
operator.delitem(d, None)
p(d)
""",
        poop="""
p = lambda *each: each.print()
i = [1, 2, 3].iter()
p(Operator.length_hint(i), i.next(), Operator.length_hint(i))
p(*(range(5), "abc", b"ab", (1,), {1: 2}, {1}).map(lambda x: Operator.length_hint(x.iter())))
p(Operator.length_hint([1, 2].map(lambda x: str(x))), Operator.length_hint([1, 2].reversed()))
xs = [1, 2, 3]
Try(lambda: Operator.delitem(xs, None)).except_(TypeError, lambda e: p("no", xs)).run()
d = {None: 1}
Operator.delitem(d, None)
p(d)
""",
    ),
    "a dict answers for a named parameter it lacks": Pair(
        python="""
p = lambda *each: print(each)
import sqlite3
from collections import defaultdict
class D(dict):
    def __missing__(self, key): return "m" + key
c = sqlite3.connect(":memory:")
p(c.execute("select :a, :b", D(b=1)).fetchone())
p(c.execute("select :a", defaultdict(lambda: 4)).fetchone())
try: c.execute("select :a", {})
except sqlite3.ProgrammingError: p("no")
c.close()
""",
        poop="""
p = lambda *each: each.print()
class D(dict):
    def __missing__(self, key): return "m" + key
c = Sqlite3.connect(":memory:")
p(c.execute("select :a, :b", D(b=1)).fetchone())
p(c.execute("select :a", defaultdict(lambda: 4)).fetchone())
Try(lambda: c.execute("select :a", {})).except_(Sqlite3.ProgrammingError, lambda e: p("no")).run()
c.close()
""",
    ),
    "a spooled file in memory has no name": Pair(
        python="""
p = lambda *each: print(each)
import tempfile
with tempfile.SpooledTemporaryFile() as f: p(f.name)
""",
        poop="""
p = lambda *each: each.print()
With(lambda: Tempfile.SpooledTemporaryFile()).do(lambda f: p(f.name))
""",
    ),
    "an Array read from a file opened to write fails as the file does": Pair(
        python="""
p = lambda *each: print(each)
import array
with open("a.bin", "wb") as f:
    try: array.array("b").fromfile(f, 1)
    except OSError: p("no")
""",
        poop="""
p = lambda *each: each.print()
With(lambda: Path("a.bin").open("wb")).do(lambda f: Try(lambda: Array("b").fromfile(f, 1)).except_(OSError, lambda e: p("no")).run())
""",
    ),
    "super is sent in a dataclass with slots": Pair(
        python="""
p = lambda *each: print(each)
from dataclasses import dataclass, make_dataclass
class Base:
    def hi(self): return "hi"
@dataclass(slots=True)
class A(Base):
    x: int
    def hi(self): return super().hi() + "!"
class B(A):
    def hi(self): return super().hi() + "?"
p(A(1).hi(), B(1).hi())
P = make_dataclass("P", [("x", int)], namespace={"next_x": lambda self: self.x + 1})
p(P(2).next_x())
""",
        poop="""
p = lambda *each: each.print()
class Base(Object):
    def hi(self): return "hi"
@Dataclasses.dataclass(slots=True)
class A(Base):
    x: int
    def hi(self): return super().hi() + "!"
class B(A):
    def hi(self): return super().hi() + "?"
p(A(1).hi(), B(1).hi())
P = Dataclasses.make_dataclass("P", [("x", int)], namespace={"next_x": lambda self: self.x + 1})
p(P(2).next_x())
""",
    ),
    "a subcommand and a group are made required later": Pair(
        python="""
p = lambda *each: print(each)
import argparse
q = argparse.ArgumentParser(prog="p", exit_on_error=False)
s = q.add_subparsers(dest="c")
p(s.required)
s.required = True
s.add_parser("a")
p(s.required, q.parse_args(["a"]).c)
g = q.add_mutually_exclusive_group()
g.required = True
p(g.required)
""",
        poop="""
p = lambda *each: each.print()
q = Argparse.ArgumentParser(prog="p", exit_on_error=False)
s = q.add_subparsers(dest="c")
p(s.required)
s.required = True
s.add_parser("a")
p(s.required, q.parse_args(["a"]).c)
g = q.add_mutually_exclusive_group()
g.required = True
p(g.required)
""",
    ),
    "an enum extends a class of the library or a dataclass": Pair(
        python="""
p = lambda *each: print(each)
from collections import Counter, OrderedDict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import Enum
class Day(date, Enum):
    FIRST = 2020, 1, 1
    SECOND = 2020, 1, 2
class Wait(timedelta, Enum):
    LONG = 2
class Rate(Decimal, Enum):
    LOW = "1.5"
class Votes(Counter, Enum):
    ALL = "aab"
class Order(OrderedDict, Enum):
    ONE = {"a": 1}
class Tagged(date, Enum):
    NEW = 2021, 1, 1
    def __init__(self, *given): self.count = len(given)
@dataclass
class Point:
    x: int
    y: int = 2
class Corner(Point, Enum):
    A = 1
    B = 1, 3
    def total(self): return self.x + self.y
p(str(Day.FIRST), str(Day.FIRST.value), Day.FIRST.year, Day.FIRST < Day.SECOND)
p(str(Day(date(2020, 1, 2))), Day.FIRST == date(2020, 1, 1), Day.FIRST.isoformat())
p(str(Wait.LONG), str(Wait.LONG.value), str(Rate.LOW), Rate.LOW + 1)
p(repr(Votes.ALL.value), Votes.ALL["a"], repr(Order.ONE.value))
p(Tagged.NEW.count, str(Tagged.NEW.value))
p(str(Corner.A), repr(Corner.A.value), Corner.B.total(), str(Corner(Point(1, 3))))
""",
        poop="""
p = lambda *each: each.print()
class Day(Date, Enum):
    FIRST = 2020, 1, 1
    SECOND = 2020, 1, 2
class Wait(TimeDelta, Enum):
    LONG = 2
class Rate(Decimal, Enum):
    LOW = "1.5"
class Votes(Counter, Enum):
    ALL = "aab"
class Order(OrderedDict, Enum):
    ONE = {"a": 1}
class Tagged(Date, Enum):
    NEW = 2021, 1, 1
    def __init__(self, *given): self.count = given.len()
@dataclass
class Point(Object):
    x: int
    y: int = 2
class Corner(Point, Enum):
    A = 1
    B = 1, 3
    def total(self): return self.x + self.y
p(str(Day.FIRST), str(Day.FIRST.value), Day.FIRST.year, Day.FIRST < Day.SECOND)
p(str(Day(Date(2020, 1, 2))), Day.FIRST == Date(2020, 1, 1), Day.FIRST.isoformat())
p(str(Wait.LONG), str(Wait.LONG.value), str(Rate.LOW), Rate.LOW + 1)
p(Votes.ALL.value.repr(), Votes.ALL.at("a"), Order.ONE.value.repr())
p(Tagged.NEW.count, str(Tagged.NEW.value))
p(str(Corner.A), Corner.A.value.repr(), Corner.B.total(), str(Corner(Point(1, 3))))
""",
    ),
    "an argument's choices are an enum": Pair(
        python="""
p = lambda *each: print(each)
import argparse
from enum import Enum, IntEnum, StrEnum
class Color(Enum):
    RED = "red"
class Size(StrEnum):
    BIG = "big"
class Level(IntEnum):
    LOW = 1
parser = argparse.ArgumentParser(prog="paint", exit_on_error=False)
parser.add_argument("--color", type=Color, choices=Color)
parser.add_argument("--name", choices=Color)
parser.add_argument("--size", type=Size, choices=Size)
parser.add_argument("--level", type=int, choices=Level)
given = parser.parse_args(["--color", "red", "--name", "red", "--size", "big", "--level", "1"])
p(str(given.color), given.name, str(given.size), given.level)
p(parser.format_help())
try: parser.parse_args(["--name", "green"])
except argparse.ArgumentError as e: p("no")
""",
        poop="""
p = lambda *each: each.print()
class Color(Enum):
    RED = "red"
class Size(StrEnum):
    BIG = "big"
class Level(IntEnum):
    LOW = 1
parser = Argparse.ArgumentParser(prog="paint", exit_on_error=False)
parser.add_argument("--color", type=Color, choices=Color)
parser.add_argument("--name", choices=Color)
parser.add_argument("--size", type=Size, choices=Size)
parser.add_argument("--level", type=int, choices=Level)
given = parser.parse_args(["--color", "red", "--name", "red", "--size", "big", "--level", "1"])
p(str(given.color), given.name, str(given.size), given.level)
p(parser.format_help())
Try(lambda: parser.parse_args(["--name", "green"])).except_(Argparse.ArgumentError, lambda e: p("no")).run()
""",
    ),
    "an argument group has a default and a conflict handler": Pair(
        python="""
p = lambda *each: print(each)
import argparse
parser = argparse.ArgumentParser(prog="paint")
parser.add_argument("--a")
group = parser.add_argument_group("g", argument_default=5, conflict_handler="resolve")
group.add_argument("--a", type=int)
group.add_argument("--b")
parser.add_argument_group("h", argument_default=None).add_argument("--c")
given = parser.parse_args(["--a", "1"])
p(given.a, given.b, given.c)
try: parser.add_argument_group("i", conflict_handler="none")
except ValueError as e: p(str(e))
""",
        poop="""
p = lambda *each: each.print()
parser = Argparse.ArgumentParser(prog="paint")
parser.add_argument("--a")
group = parser.add_argument_group("g", argument_default=5, conflict_handler="resolve")
group.add_argument("--a", type=int)
group.add_argument("--b")
parser.add_argument_group("h", argument_default=None).add_argument("--c")
given = parser.parse_args(["--a", "1"])
p(given.a, given.b, given.c)
Try(lambda: parser.add_argument_group("i", conflict_handler="none")).except_(ValueError, lambda e: p(e.message())).run()
""",
    ),
    "math multiplies a program's own numbers": Pair(
        python="""
p = lambda *each: print(each)
import math
class Vat:
    def __init__(self, v): self.v = v
    def __mul__(self, k): return Vat(self.v * k)
    def __rmul__(self, k): return Vat(k * self.v)
    def __add__(self, other): return Vat(self.v + other.v)
    def __radd__(self, k): return Vat(k + self.v)
class Odd(int):
    def __mul__(self, other): return "odd"
p(math.prod([Vat(2), 3, 4]).v, math.prod([3, Vat(2)]).v, math.prod([2, 3], start=Vat(1)).v)
p(math.prod([Odd(2)], start=Odd(3)), math.prod([]))
p(math.sumprod([Vat(2), Vat(3)], [4, 5]).v, math.sumprod([4, 5], [Vat(2), Vat(3)]).v)
try: math.sumprod([Vat(2)], [])
except ValueError as e: p(str(e))
""",
        poop="""
p = lambda *each: each.print()
class Vat(Object):
    def __init__(self, v): self.v = v
    def __mul__(self, k): return Vat(self.v * k)
    def __rmul__(self, k): return Vat(k * self.v)
    def __add__(self, other): return Vat(self.v + other.v)
    def __radd__(self, k): return Vat(k + self.v)
class Odd(int):
    def __mul__(self, other): return "odd"
p(Math.prod([Vat(2), 3, 4]).v, Math.prod([3, Vat(2)]).v, Math.prod([2, 3], start=Vat(1)).v)
p(Math.prod([Odd(2)], start=Odd(3)), Math.prod([]))
p(Math.sumprod([Vat(2), Vat(3)], [4, 5]).v, Math.sumprod([4, 5], [Vat(2), Vat(3)]).v)
Try(lambda: Math.sumprod([Vat(2)], [])).except_(ValueError, lambda e: p(e.message())).run()
""",
    ),
    "a Fraction's constructors take their argument by name": Pair(
        python="""
p = lambda *each: print(each)
from decimal import Decimal
from fractions import Fraction
p(str(Fraction.from_float(f=0.5)), str(Fraction.from_decimal(dec=Decimal("0.5"))), str(Fraction.from_number(number=3)))
""",
        poop="""
p = lambda *each: each.print()
p(str(Fraction.from_float(f=0.5)), str(Fraction.from_decimal(dec=Decimal("0.5"))), str(Fraction.from_number(number=3)))
""",
    ),
    "slices are ordered": Pair(
        python="""
p = lambda *each: print(each)
p(slice(1, 2) < slice(1, 3), slice(1, 2) >= slice(1, 2), slice(2) <= slice(2), slice(1, 2) > slice(0, 5))
p(repr(sorted([slice(3, 4), slice(1, 2)])))
try: slice(1) < slice(1, 2)
except TypeError: p("no")
try: slice(1, 2) < 3
except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
p(slice(1, 2) < slice(1, 3), slice(1, 2) >= slice(1, 2), slice(2) <= slice(2), slice(1, 2) > slice(0, 5))
p([slice(3, 4), slice(1, 2)].sorted().repr())
Try(lambda: slice(1) < slice(1, 2)).except_(TypeError, lambda e: p("no")).run()
Try(lambda: slice(1, 2) < 3).except_(TypeError, lambda e: p("no")).run()
""",
    ),
    "a median and quantiles take durations and a program's own amounts": Pair(
        python="""
p = lambda *each: print(each)
import statistics
from datetime import timedelta
class Money:
    def __init__(self, v): self.v = v
    def __lt__(self, other): return self.v < other.v
    def __add__(self, other): return Money(self.v + other.v)
    def __mul__(self, k): return Money(self.v * k)
    def __truediv__(self, k): return Money(self.v / k)
spans = [timedelta(8), timedelta(1), timedelta(3)]
p(str(statistics.median(spans)), str(statistics.median([timedelta(1), timedelta(2)])), statistics.median(["c", "a", "b"]))
p([str(cut) for cut in statistics.quantiles(spans, n=4)], [str(cut) for cut in statistics.quantiles(spans, n=2, method="inclusive")])
p(statistics.median([Money(3), Money(1)]).v, statistics.quantiles([Money(3), Money(1)], n=2)[0].v)
try: statistics.median(["a", "b"])
except TypeError: p("no")
try: statistics.median([1, "a"])
except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
class Money(Object):
    def __init__(self, v): self.v = v
    def __lt__(self, other): return self.v < other.v
    def __add__(self, other): return Money(self.v + other.v)
    def __mul__(self, k): return Money(self.v * k)
    def __truediv__(self, k): return Money(self.v / k)
spans = [TimeDelta(8), TimeDelta(1), TimeDelta(3)]
p(str(Statistics.median(spans)), str(Statistics.median([TimeDelta(1), TimeDelta(2)])), Statistics.median(["c", "a", "b"]))
p(list(Statistics.quantiles(spans, n=4).map(lambda cut: str(cut))), list(Statistics.quantiles(spans, n=2, method="inclusive").map(lambda cut: str(cut))))
p(Statistics.median([Money(3), Money(1)]).v, Statistics.quantiles([Money(3), Money(1)], n=2).at(0).v)
Try(lambda: Statistics.median(["a", "b"])).except_(TypeError, lambda e: p("no")).run()
Try(lambda: Statistics.median([1, "a"])).except_(TypeError, lambda e: p("no")).run()
""",
    ),
    "a field's metadata is read, not written": Pair(
        python="""
p = lambda *each: print(each)
import dataclasses
from dataclasses import dataclass, field
@dataclass
class Point:
    x: int = 1
    y: int = field(default=1, metadata={"unit": "cm"})
x, y = dataclasses.fields(Point)
p(repr(x.metadata), repr(y.metadata), y.metadata["unit"], y.metadata.get("scale", 1), y.metadata == {"unit": "cm"})
try: y.metadata["unit"] = "m"
except TypeError: p("no")
""",
        poop="""
p = lambda *each: each.print()
@dataclass
class Point(Object):
    x: int = 1
    y: int = field(default=1, metadata={"unit": "cm"})
x, y = Dataclasses.fields(Point)
p(x.metadata.repr(), y.metadata.repr(), y.metadata.at("unit"), y.metadata.get("scale", 1), y.metadata == {"unit": "cm"})
Try(lambda: y.metadata.at_put("unit", "m")).except_(AttributeError, lambda e: p("no")).run()
""",
    ),
    "a subclass whose __init__ sends nothing up keeps its value": Pair(
        python="""
p = lambda *each: print(each)
from collections import Counter, deque
from datetime import date, timedelta
from itertools import count
class Release(date):
    def __init__(self, *given): self.label = "v1"
r = Release(2024, 1, 2)
p(r.isoformat(), r.label, (r + timedelta(days=1)).isoformat())
class Span(timedelta):
    def __init__(self, days): self.label = "v2"
p(Span(3).days, Span(3).label)
class Ids(count):
    def __init__(self, start): self.label = "v3"
p(next(Ids(5)), Ids(5).label)
class Words(Counter):
    def __init__(self, title): self.title = title
w = Words("ab")
w.update("aab")
p(w.title, w["a"])
class Line(deque):
    def __init__(self, title): self.title = title
l = Line([1])
l.append(2)
p(list(l), l.title)
try: Release(2024, 13, 1)
except ValueError: p("no month 13")
""",
        poop="""
p = lambda *each: each.print()
class Release(Date):
    def __init__(self, *given): self.label = "v1"
r = Release(2024, 1, 2)
p(r.isoformat(), r.label, (r + TimeDelta(days=1)).isoformat())
class Span(TimeDelta):
    def __init__(self, days): self.label = "v2"
p(Span(3).days, Span(3).label)
class Ids(Itertools.count):
    def __init__(self, start): self.label = "v3"
p(Ids(5).next(), Ids(5).label)
class Words(Counter):
    def __init__(self, title): self.title = title
w = Words("ab")
w.update("aab")
p(w.title, w.at("a"))
class Line(deque):
    def __init__(self, title): self.title = title
l = Line([1])
l.append(2)
p(list(l), l.title)
Try(lambda: Release(2024, 13, 1)).except_(ValueError, lambda e: p("no month 13")).run()
""",
    ),
    "an enum over a date or a Decimal writes its own __init__": Pair(
        python="""
p = lambda *each: print(each)
from datetime import date
from decimal import Decimal
from enum import Enum
class Release(date, Enum):
    FIRST = 2024, 1, 2
    def __init__(self, year, month, day): self.quarter = (month + 2) // 3
p(Release.FIRST.isoformat(), Release.FIRST.quarter, Release.FIRST < date(2025, 1, 1))
class Rate(Decimal, Enum):
    LOW = "1.5"
    def __init__(self, text): self.label = "low"
p(str(Rate.LOW + 1), Rate.LOW.label)
""",
        poop="""
p = lambda *each: each.print()
class Release(Date, Enum):
    FIRST = 2024, 1, 2
    def __init__(self, year, month, day): self.quarter = (month + 2) // 3
p(Release.FIRST.isoformat(), Release.FIRST.quarter, Release.FIRST < Date(2025, 1, 1))
class Rate(Decimal, Enum):
    LOW = "1.5"
    def __init__(self, text): self.label = "low"
p(str(Rate.LOW + 1), Rate.LOW.label)
""",
    ),
    "a date made from an enum's member is looked up as one": Pair(
        python="""
p = lambda *each: print(each)
from datetime import date, timedelta
from enum import Enum
class Day(date, Enum):
    A = 2024, 1, 2
try: Day.A.replace(year=2020)
except ValueError as e: p(e.args[0])
try: Day.A + timedelta(days=1)
except ValueError as e: p(e.args[0])
try: Day.fromordinal(5)
except ValueError as e: p(e.args[0])
try: Day.fromisoformat("2024-01-02")
except ValueError as e: p(e.args[0])
""",
        poop="""
p = lambda *each: each.print()
class Day(Date, Enum):
    A = 2024, 1, 2
Try(lambda: Day.A.replace(year=2020)).except_(ValueError, lambda e: p(e.args.at(0))).run()
Try(lambda: Day.A + TimeDelta(days=1)).except_(ValueError, lambda e: p(e.args.at(0))).run()
Try(lambda: Day.fromordinal(5)).except_(ValueError, lambda e: p(e.args.at(0))).run()
Try(lambda: Day.fromisoformat("2024-01-02")).except_(ValueError, lambda e: p(e.args.at(0))).run()
""",
    ),
    "fromhex on a bytes enum names the value no member holds": Pair(
        python="""
p = lambda *each: print(each)
from enum import Enum
class Tag(bytes, Enum):
    A = b"a"
p(Tag.fromhex("61").name)
try: Tag.fromhex("62")
except ValueError as e: p(e.args[0])
""",
        poop="""
p = lambda *each: each.print()
class Tag(bytes, Enum):
    A = b"a"
p(Tag.fromhex("61").name)
Try(lambda: Tag.fromhex("62")).except_(ValueError, lambda e: p(e.args.at(0))).run()
""",
    ),
    "get_body takes one kind of body as text": Pair(
        python="""
p = lambda *each: print(each)
from email.message import EmailMessage
m = EmailMessage()
m.set_content("hi")
m.add_alternative("<p>hi</p>", subtype="html")
p(m.get_body("plain").get_content(), m.get_body("html").get_content(), m.get_body("related") is None)
""",
        poop="""
p = lambda *each: each.print()
m = Email.message.EmailMessage()
m.set_content("hi")
m.add_alternative("<p>hi</p>", subtype="html")
p(m.get_body("plain").get_content(), m.get_body("html").get_content(), m.get_body("related").is_none())
""",
    ),
    "a template writes each keyword as str has it": Pair(
        python="""
p = lambda *each: print(each)
from collections import Counter, deque, namedtuple
from enum import Enum
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money:
    def __str__(self): return "R$ 3"

from string import Template
p(Template("$a $b $c $d $e").substitute(a=Counter("aab"), b=Point(1, 2), c=Level.LOW, d=Money(), e=[Point(3, 4)]))
p(Template("$a $z").safe_substitute(a=Point(1, 2)))
""",
        poop="""
p = lambda *each: each.print()
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money(Object):
    def __str__(self): return "R$ 3"

p(String.Template("$a $b $c $d $e").substitute(a=Counter("aab"), b=Point(1, 2), c=Level.LOW, d=Money(), e=[Point(3, 4)]))
p(String.Template("$a $z").safe_substitute(a=Point(1, 2)))
""",
    ),
    "a help text writes a named tuple's default as str has it": Pair(
        python="""
p = lambda *each: print(each)
from collections import Counter, deque, namedtuple
from enum import Enum
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money:
    def __str__(self): return "R$ 3"
import argparse
parser = argparse.ArgumentParser(prog="p", add_help=False)
parser.add_argument("--at", default=Point(1, 2), help="starts at %(default)s")
parser.add_argument("--pay", default=Money(), help="pays %(default)s")
p(parser.format_help(), parser.parse_args([]).at.x)
""",
        poop="""
p = lambda *each: each.print()
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money(Object):
    def __str__(self): return "R$ 3"
parser = Argparse.ArgumentParser(prog="p", add_help=False)
parser.add_argument("--at", default=Point(1, 2), help="starts at %(default)s")
parser.add_argument("--pay", default=Money(), help="pays %(default)s")
p(parser.format_help(), parser.parse_args([]).at.x)
""",
    ),
    "a logged Counter and a named tuple print themselves": Pair(
        python="""
p = lambda *each: print(each)
from collections import Counter, deque, namedtuple
from enum import Enum
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money:
    def __str__(self): return "R$ 3"
import io, logging
out = io.StringIO()
handler = logging.StreamHandler(out)
line = logging.getLogger("line")
line.setLevel(logging.DEBUG)
line.propagate = False
line.addHandler(handler)
line.debug("%s %s %s %s", Counter("aab"), Point(1, 2), Money(), deque([Point(3, 4)]))
line.debug(Counter("a"))
line.debug("%(at)s %(n)d", {"at": Point(1, 2), "n": 2})
line.debug("%s %s", Level.LOW, frozenset([Point(5, 6)]))
p(out.getvalue())
""",
        poop="""
p = lambda *each: each.print()
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money(Object):
    def __str__(self): return "R$ 3"
out = Io.StringIO()
handler = Logging.StreamHandler(out)
line = Logging.getLogger("line")
line.setLevel(Logging.DEBUG)
line.propagate = False
line.addHandler(handler)
line.debug("%s %s %s %s", Counter("aab"), Point(1, 2), Money(), deque([Point(3, 4)]))
line.debug(Counter("a"))
line.debug("%(at)s %(n)d", {"at": Point(1, 2), "n": 2})
line.debug("%s %s", Level.LOW, frozenset([Point(5, 6)]))
p(out.getvalue())
""",
    ),
    "a csv field is written as str has it": Pair(
        python="""
p = lambda *each: print(each)
from collections import Counter, deque, namedtuple
from enum import Enum
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money:
    def __str__(self): return "R$ 3"
import csv, io
out = io.StringIO()
sheet = csv.writer(out, quoting=csv.QUOTE_NONNUMERIC)
sheet.writerow([Level.LOW, Point(1, 2), Money(), 1.5, "a", None])
rows = csv.DictWriter(out, ["a", "b", "c"], restval=Money())
rows.writerow({"a": Level.LOW, "b": Point(1, 2)})
p(out.getvalue())
p(next(csv.DictReader(["1"], ["a", "b"], restval=Level.LOW))["b"].name)
""",
        poop="""
p = lambda *each: each.print()
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money(Object):
    def __str__(self): return "R$ 3"
out = Io.StringIO()
sheet = Csv.writer(out, quoting=Csv.QUOTE_NONNUMERIC)
sheet.writerow([Level.LOW, Point(1, 2), Money(), 1.5, "a", None])
rows = Csv.DictWriter(out, ["a", "b", "c"], restval=Money())
rows.writerow({"a": Level.LOW, "b": Point(1, 2)})
p(out.getvalue())
p(Csv.DictReader(["1"], ["a", "b"], restval=Level.LOW).next().at("b").name)
""",
    ),
    "urlencode writes each key and value as str has it": Pair(
        python="""
p = lambda *each: print(each)
from collections import Counter, deque, namedtuple
from enum import Enum
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money:
    def __str__(self): return "R$ 3"
from urllib.parse import urlencode
p(urlencode({"a": Money(), "b": Level.LOW, "c": [Point(1, 2)]}))
p(urlencode([("c", [Level.LOW, Money()]), (Money(), "x")], doseq=True))
""",
        poop="""
p = lambda *each: each.print()
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money(Object):
    def __str__(self): return "R$ 3"
p(Urllib.parse.urlencode({"a": Money(), "b": Level.LOW, "c": [Point(1, 2)]}))
p(Urllib.parse.urlencode([("c", [Level.LOW, Money()]), (Money(), "x")], doseq=True))
""",
    ),
    "a parser keeps the str of a value it reads from a dict": Pair(
        python="""
p = lambda *each: print(each)
from collections import Counter, deque, namedtuple
from enum import Enum
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money:
    def __str__(self): return "R$ 3"
import configparser
ini = configparser.ConfigParser()
ini.read_dict({"s": {"a": Money(), "b": Level.LOW}})
ini.update({"t": {"at": Point(1, 2)}})
p(ini.get("s", "a"), ini.get("s", "b"), ini.get("t", "at"))
""",
        poop="""
p = lambda *each: each.print()
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money(Object):
    def __str__(self): return "R$ 3"
ini = Configparser.ConfigParser()
ini.read_dict({"s": {"a": Money(), "b": Level.LOW}})
ini.update({"t": {"at": Point(1, 2)}})
p(ini.get("s", "a"), ini.get("s", "b"), ini.get("t", "at"))
""",
    ),
    "a cookie's value is the str of what it is given": Pair(
        python="""
p = lambda *each: print(each)
from collections import Counter, deque, namedtuple
from enum import Enum
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money:
    def __str__(self): return "R$ 3"
from http.cookies import SimpleCookie
jar = SimpleCookie()
jar["a"] = Level.LOW
p(jar["a"].value, jar.output())
""",
        poop="""
p = lambda *each: each.print()
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money(Object):
    def __str__(self): return "R$ 3"
jar = Http.cookies.SimpleCookie()
jar.at_put("a", Level.LOW)
p(jar.at("a").value, jar.output())
""",
    ),
    "pprint names a subclass of Fraction": Pair(
        python="""
p = lambda *each: print(each)
from fractions import Fraction
from pprint import pformat
class Half(Fraction): pass
p(pformat([Half(1, 2)]))
""",
        poop="""
p = lambda *each: each.print()
class Half(Fraction): pass
p(Pprint.pformat([Half(1, 2)]))
""",
    ),
    "an empty Counter copies a mapping's counts as they are": Pair(
        python="""
p = lambda *each: print(each)
from collections import Counter, deque, namedtuple
from enum import Enum
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money:
    def __str__(self): return "R$ 3"
c = Counter({"a": Level.LOW})
p(c["a"].name, c + Counter("a"))
""",
        poop="""
p = lambda *each: each.print()
class Level(int, Enum):
    LOW = 1
Point = namedtuple("Point", ["x", "y"])
class Money(Object):
    def __str__(self): return "R$ 3"
c = Counter({"a": Level.LOW})
p(c.at("a").name, c + Counter("a"))
""",
    ),
    "a list asks for a length before it takes the first element": Pair(
        python="""
p = lambda *each: print(each)
class Long:
    def __iter__(self):
        yield p("read")

    def __length_hint__(self): return 10 ** 30

def attempt(block):
    try: block()
    except OverflowError: p("too long")
attempt(lambda: list(Long()))
attempt(lambda: [*Long()])
attempt(lambda: (*Long(),))
attempt(lambda: sorted(Long()))
p({*Long()})
""",
        poop="""
p = lambda *each: each.print()
class Long(Object):
    def __iter__(self):
        yield p("read")

    def __length_hint__(self): return 10 ** 30

attempt = lambda block: Try(block).except_(OverflowError, lambda e: p("too long")).run()
attempt(lambda: list(Long()))
attempt(lambda: [*Long()])
attempt(lambda: (*Long(),))
attempt(lambda: list(Long()).sorted())
p({*Long()})
""",
    ),
    "an iterator over a dict's items tells how many are left": Pair(
        python="""
p = lambda *each: print(each)
import operator
d = {1: 2, 3: 4}
pairs = iter(d.items())
p(operator.length_hint(pairs), operator.length_hint(reversed(d.items())))
next(pairs)
p(operator.length_hint(pairs))
""",
        poop="""
p = lambda *each: each.print()
d = {1: 2, 3: 4}
pairs = d.items().iter()
p(Operator.length_hint(pairs), Operator.length_hint(d.items().reversed()))
pairs.next()
p(Operator.length_hint(pairs))
""",
    ),
    "a shortened repr reads no deeper than it shows": Pair(
        python="""
p = lambda *each: print(each)
import functools
import reprlib
nested = functools.reduce(lambda inner, _: [inner], range(3000), [])
p(reprlib.repr(nested))
p(reprlib.repr({"a": nested, "b": (1, (2, [nested] * 9))}))
p(reprlib.Repr(maxlist=1, maxlevel=2).repr([[1, 2], nested]))
nested = [1]
nested.append(nested)
p(reprlib.repr(nested))
""",
        poop="""
p = lambda *each: each.print()
nested = Functools.reduce(lambda inner, _: [inner], range(3000), [])
p(Reprlib.repr(nested))
p(Reprlib.repr({"a": nested, "b": (1, (2, [nested] * 9))}))
p(Reprlib.Repr(maxlist=1, maxlevel=2).repr([[1, 2], nested]))
nested = [1]
nested.append(nested)
p(Reprlib.repr(nested))
""",
    ),
    "a moment answers the zone it was given": Pair(
        python="""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
p = lambda *each: print(each)
noon = datetime(2020, 1, 1, 12, tzinfo=timezone.utc)
brt = timezone(timedelta(hours=-3), "BRT")
tokyo = ZoneInfo("Asia/Tokyo")
p(noon.tzinfo is timezone.utc, noon.time().tzinfo, noon.timetz().tzinfo is timezone.utc)
p(noon.astimezone(brt).tzinfo is brt, noon.replace(tzinfo=tokyo).tzinfo is tokyo)
p(timezone(timedelta(0)) is timezone.utc, timezone(timedelta(0), "Z") is timezone.utc)
""",
        poop="""
p = lambda *each: each.print()
noon = DateTime(2020, 1, 1, 12, tzinfo=TimeZone.utc)
brt = TimeZone(TimeDelta(hours=-3), "BRT")
tokyo = ZoneInfo("Asia/Tokyo")
p(noon.tzinfo.is_identical(TimeZone.utc), noon.time().tzinfo, noon.timetz().tzinfo.is_identical(TimeZone.utc))
p(noon.astimezone(brt).tzinfo.is_identical(brt), noon.replace(tzinfo=tokyo).tzinfo.is_identical(tokyo))
p(TimeZone(TimeDelta(0)).is_identical(TimeZone.utc), TimeZone(TimeDelta(0), "Z").is_identical(TimeZone.utc))
""",
    ),
    "a program's ZoneInfo keeps its class, state and overrides in a moment": Pair(
        python="""
import copy
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
p = lambda *each: print(each)
class Office(ZoneInfo):
    def __init__(self, key):
        self.city = key.rpartition("/")[2]

    def tzname(self, dt):
        return "office " + super().tzname(dt)

office = Office("America/Sao_Paulo")
noon = datetime(2020, 1, 1, 12, tzinfo=office)
p(noon.tzinfo is office, noon.tzinfo.city, noon.tzname(), noon.strftime("%Z"))
p(Office("America/Sao_Paulo") is office, ZoneInfo("America/Sao_Paulo") is office)
p(copy.copy(office) is office, copy.deepcopy(noon).tzinfo is office)
p(type(Office.no_cache("UTC")).__name__, Office.no_cache("UTC") is Office("UTC"))
Office.clear_cache(only_keys=["America/Sao_Paulo"])
again = Office("America/Sao_Paulo")
p(again is office, str(noon.utcoffset()))
Office.clear_cache()
p(Office("America/Sao_Paulo") is again)
utc = ZoneInfo("UTC")
p(ZoneInfo("UTC") is utc, ZoneInfo.no_cache("UTC") is utc)
""",
        poop="""
p = lambda *each: each.print()
class Office(ZoneInfo):
    def __init__(self, key):
        self.city = key.rpartition("/").at(2)

    def tzname(self, dt):
        return "office " + super().tzname(dt)

office = Office("America/Sao_Paulo")
noon = DateTime(2020, 1, 1, 12, tzinfo=office)
p(noon.tzinfo.is_identical(office), noon.tzinfo.city, noon.tzname(), noon.strftime("%Z"))
p(Office("America/Sao_Paulo").is_identical(office), ZoneInfo("America/Sao_Paulo").is_identical(office))
p(Copy.copy(office).is_identical(office), Copy.deepcopy(noon).tzinfo.is_identical(office))
p(Office.no_cache("UTC").class_().name(), Office.no_cache("UTC").is_identical(Office("UTC")))
Office.clear_cache(only_keys=["America/Sao_Paulo"])
again = Office("America/Sao_Paulo")
p(again.is_identical(office), str(noon.utcoffset()))
Office.clear_cache()
p(Office("America/Sao_Paulo").is_identical(again))
utc = ZoneInfo("UTC")
p(ZoneInfo("UTC").is_identical(utc), ZoneInfo.no_cache("UTC").is_identical(utc))
""",
    ),
    "a named tuple refuses to replace a field it lacks": Pair(
        python="""
from collections import namedtuple
Point = namedtuple("Point", "x y")
try:
    Point(1, 2)._replace(z=3)
except TypeError as e:
    print(e)
""",
        poop="""
Point = namedtuple("Point", "x y")
Try(lambda: Point(1, 2).replace(z=3)).except_(TypeError, lambda e: e.message().print()).run()
""",
    ),
    "a template reads a member's and a subclass's own attributes": Pair(
        python="""
from enum import IntEnum, StrEnum

p = lambda *each: print(each)

class Level(IntEnum):
    LOW = 1

class Mode(StrEnum):
    READ = "r"

class Metres(float):
    unit = "m"

class Code(int):
    def __repr__(self):
        return f"Code {self + 0}"

p("{0.name} {0.value} {0} {0:03d}".format(Level.LOW))
p("{0.name} {0.value} {0} {0:>3}".format(Mode.READ))
p("{0.unit} {0} {0:.2f}".format(Metres(2.5)))
p("%s %.1f %d" % (Metres(2.5), Metres(2.5), Metres(2.5)))
p("%*d %c %c %x" % (Code(4), Level.LOW, Mode.READ, Code(65), Level.LOW))
p(f"{Code(7)!r} {Code(7)} {Code(7):03d}", "%r" % Code(7))
""",
        poop="""
p = lambda *each: each.print()

class Level(IntEnum):
    LOW = 1

class Mode(StrEnum):
    READ = "r"

class Metres(float):
    unit = "m"

class Code(int):
    def __repr__(self):
        return f"Code {self + 0}"

p("{0.name} {0.value} {0} {0:03d}".format(Level.LOW))
p("{0.name} {0.value} {0} {0:>3}".format(Mode.READ))
p("{0.unit} {0} {0:.2f}".format(Metres(2.5)))
p("%s %.1f %d" % (Metres(2.5), Metres(2.5), Metres(2.5)))
p("%*d %c %c %x" % (Code(4), Level.LOW, Mode.READ, Code(65), Level.LOW))
p(f"{Code(7)!r} {Code(7)} {Code(7):03d}", "%r" % Code(7))
""",
    ),
    "a list or a dict with its own __delitem__ still pops": Pair(
        python="""
p = lambda *each: print(each)
class Rows(list):
    def __delitem__(self, i):
        p("removed", i)
        super().pop(i)

class Kept(Rows):
    def pop(self, *key):
        return ("kept", super().pop(*key))

class Scores(dict):
    def __delitem__(self, key):
        p("removed", key)
        super().pop(key)

rows = Rows([1, 2, 3])
p(rows.pop(), rows, Kept([4, 5]).pop())
scores = Scores({"ann": 1, "bo": 2})
p(scores.pop("bo", 0), scores.pop("cy", 0), scores)
del rows[0]
del scores["ann"]
p(rows, scores)
""",
        poop="""
p = lambda *each: each.print()
class Rows(list):
    def __delitem__(self, i):
        p("removed", i)
        super().pop(i)

class Kept(Rows):
    def pop(self, *key):
        return ("kept", super().pop(*key))

class Scores(dict):
    def __delitem__(self, key):
        p("removed", key)
        super().pop(key)

rows = Rows([1, 2, 3])
p(rows.pop(), rows, Kept([4, 5]).pop())
scores = Scores({"ann": 1, "bo": 2})
p(scores.pop("bo", 0), scores.pop("cy", 0), scores)
rows.pop(0)
scores.pop("ann")
p(rows, scores)
""",
    ),
    "a copy of a frozendict's subclass is a plain frozendict": Pair(
        python="""
class Config(frozendict):
    pass
config = Config(debug=True)
print(type(config.copy()).__name__, config.copy() == config, type(config).__name__)
""",
        poop="""
class Config(frozendict):
    pass
config = Config(debug=True)
(config.copy().class_().name(), config.copy() == config, config.class_().name()).print()
""",
    ),
    "pprint names a program's bytearray subclass": Pair(
        python="""
from pprint import pformat
class Frame(bytearray):
    pass
print(pformat(Frame(b"ab")), pformat([Frame(b"c" * 90)]))
""",
        poop="""
class Frame(bytearray):
    pass
(Pprint.pformat(Frame(b"ab")), Pprint.pformat([Frame(b"c" * 90)])).print()
""",
    ),
    "urlencode reads the items a program's class answers": Pair(
        python="""
from urllib.parse import urlencode

class Sorted(dict):
    def items(self):
        return sorted(super().items())

class Form:
    def items(self):
        return [("q", "a b"), ("n", 1)]
print(urlencode(Sorted(b=2, a=1)), urlencode(Form()))
""",
        poop="""
class Sorted(dict):
    def items(self):
        return list(super().items()).sorted()

class Form:
    def items(self):
        return [("q", "a b"), ("n", 1)]
(Urllib.parse.urlencode(Sorted(b=2, a=1)), Urllib.parse.urlencode(Form())).print()
""",
    ),
    "mocks, their calls and what they answer (ADR 362)": Pair(
        python="""
from unittest.mock import ANY, DEFAULT, Mock, MagicMock, NonCallableMock, PropertyMock, call, create_autospec, seal, sentinel

m = Mock(return_value=3)
print(m(1, b="x"), m.called, m.call_count, m.call_args, m.call_args.args, m.call_args.kwargs)
m.save.return_value = "saved"
print(m.save("a"), m.save.call_args_list, m.method_calls)
m.db.open("w").write(5)
print(m.mock_calls == [call(1, b="x"), call.save("a"), call.db.open("w"), call.db.open().write(5)])
print(call.db.open("w").write(5).call_list())
m.assert_has_calls([call.save(ANY), call.db.open("w")])
m.save.assert_called_once_with("a")
for check in (
    lambda: m.save.assert_called_with("b", c=[1]),
    lambda: m.save.assert_not_called(),
    lambda: m.other.assert_called_once(),
    lambda: m.assert_has_calls([call.gone()]),
    lambda: m.save.assert_any_call(2),
):
    try:
        check()
    except AssertionError as e:
        print(e)
for name in ("asert_called", "assert_foo"):
    try:
        getattr(m, name)
    except AttributeError as e:
        print(e)
m.side_effect = [1, ValueError("bad"), DEFAULT]
print(m())
try:
    m()
except ValueError as e:
    print(e)
print(m())
m.side_effect = lambda *a: len(a) or DEFAULT
print(m(1, 2), m())
m.reset_mock(return_value=True, side_effect=True)
print(m.called, m.side_effect, m.mock_calls)
m.configure_mock(**{"size": 4, "save.return_value": 9, "save.side_effect": None})
print(m.size, m.save())
del m.size
print(hasattr(m, "size"), hasattr(m, "anything"))

class Store:
    limit = 3
    def __init__(self, path):
        self.path = path
    def put(self, key, value=None):
        return key
    @staticmethod
    def make(path):
        return Store(path)

s = Mock(spec=Store)
print(isinstance(s, Store), s.put("k") is s.put.return_value)
for bad in (lambda: s.nope, lambda: setattr(Mock(spec_set=Store), "nope", 1), lambda: Mock(spec=["a"]).b):
    try:
        bad()
    except AttributeError as e:
        print(e)
blueprint = create_autospec(Store)
made = blueprint("p")
made.put("k", value=1)
made.put.assert_called_once_with("k", 1)
for bad in (lambda: made.put(), lambda: blueprint(), lambda: blueprint.make(), lambda: made.put("k", other=1)):
    try:
        bad()
    except TypeError as e:
        print(e)
one = create_autospec(Store("here"))
print(isinstance(one, Store), isinstance(one.path, str))
double = create_autospec(lambda x, y=1: x)
double.return_value = 8
print(double(2))
double.assert_called_once_with(2)
seal(s)
try:
    s.make
except AttributeError as e:
    print(e)

g = MagicMock(**{"__add__.return_value": 7, "__len__.return_value": 2, "__iter__.return_value": [1, 2], "__str__.return_value": "me"})
print(g + 1, list(g), str(g), g == g, g != 1)
with MagicMock(**{"__enter__.return_value": "in"}) as entered:
    print(entered)
print(sentinel.a, sentinel.a is sentinel.a, sentinel.a == sentinel.b)
print(ANY == 3, 3 == ANY, [1, ANY] == [1, 2])

class Counted(Mock):
    def twice(self):
        return self.call_count * 2

c = Counted()
c()
c.child()
c.child()
print(c.twice(), c.child.twice(), type(c.child).__name__)

class Real:
    def go(self, x):
        return x + 1
w = Mock(wraps=Real())
print(w.go(2), w.go.call_args)
parent = Mock()
first = Mock(return_value=1)
parent.attach_mock(first, "first")
first(5)
print(parent.mock_calls)
print(NonCallableMock(name="quiet").x.call_count)
""",
        poop="""
M = Unittest.mock
ANY = M.ANY
call = M.call
m = M.Mock(return_value=3)
(m(1, b="x"), m.called, m.call_count, m.call_args, m.call_args.args, m.call_args.kwargs).print()
m.save.return_value = "saved"
(m.save("a"), m.save.call_args_list, m.method_calls).print()
m.db.open("w").write(5)
(m.mock_calls == [call(1, b="x"), call.save("a"), call.db.open("w"), call.db.open().write(5)]).print()
call.db.open("w").write(5).call_list().print()
m.assert_has_calls([call.save(ANY), call.db.open("w")])
m.save.assert_called_once_with("a")
(
    lambda: m.save.assert_called_with("b", c=[1]),
    lambda: m.save.assert_not_called(),
    lambda: m.other.assert_called_once(),
    lambda: m.assert_has_calls([call.gone()]),
    lambda: m.save.assert_any_call(2),
).do(lambda check: Try(check).except_(AssertionError, lambda e: e.message().print()).run())
("asert_called", "assert_foo").do(
    lambda name: Try(lambda: m.get_attr(name)).except_(AttributeError, lambda e: e.message().print()).run()
)
m.side_effect = [1, ValueError("bad"), M.DEFAULT]
m().print()
Try(lambda: m()).except_(ValueError, lambda e: e.message().print()).run()
m().print()
m.side_effect = lambda *a: (a.len() == 0).if_true_if_false(lambda: M.DEFAULT, lambda: a.len())
(m(1, 2), m()).print()
m.reset_mock(return_value=True, side_effect=True)
(m.called, m.side_effect, m.mock_calls).print()
m.configure_mock(**{"size": 4, "save.return_value": 9, "save.side_effect": None})
(m.size, m.save()).print()
del m.size
(m.has_attr("size"), m.has_attr("anything")).print()

class Store:
    limit = 3
    def __init__(self, path):
        self.path = path
    def put(self, key, value=None):
        return key
    @staticmethod
    def make(path):
        return Store(path)

s = M.Mock(spec=Store)
(s.is_instance(Store), s.put("k").is_identical(s.put.return_value)).print()
(lambda: s.nope, lambda: M.Mock(spec_set=Store).set_attr("nope", 1), lambda: M.Mock(spec=["a"]).b).do(
    lambda bad: Try(bad).except_(AttributeError, lambda e: e.message().print()).run()
)
blueprint = M.create_autospec(Store)
made = blueprint("p")
made.put("k", value=1)
made.put.assert_called_once_with("k", 1)
(lambda: made.put(), lambda: blueprint(), lambda: blueprint.make(), lambda: made.put("k", other=1)).do(
    lambda bad: Try(bad).except_(TypeError, lambda e: e.message().print()).run()
)
one = M.create_autospec(Store("here"))
(one.is_instance(Store), one.path.is_instance(str)).print()
double = M.create_autospec(lambda x, y=1: x)
double.return_value = 8
double(2).print()
double.assert_called_once_with(2)
M.seal(s)
Try(lambda: s.make).except_(AttributeError, lambda e: e.message().print()).run()

g = M.MagicMock(**{"__add__.return_value": 7, "__len__.return_value": 2, "__iter__.return_value": [1, 2], "__str__.return_value": "me"})
(g + 1, list(g), g.format(), g == g, g != 1).print()
With(lambda: M.MagicMock(**{"__enter__.return_value": "in"})).do(lambda entered: entered.print())
(M.sentinel.a, M.sentinel.a.is_identical(M.sentinel.a), M.sentinel.a == M.sentinel.b).print()
(ANY == 3, 3 == ANY, [1, ANY] == [1, 2]).print()

class Counted(M.Mock):
    def twice(self):
        return self.call_count * 2

c = Counted()
c()
c.child()
c.child()
(c.twice(), c.child.twice(), c.child.class_name()).print()

class Real:
    def go(self, x):
        return x + 1
w = M.Mock(wraps=Real())
(w.go(2), w.go.call_args).print()
parent = M.Mock()
first = M.Mock(return_value=1)
parent.attach_mock(first, "first")
first(5)
parent.mock_calls.print()
M.NonCallableMock(name="quiet").x.call_count.print()
""",
    ),
    "patches of a program and of a module, put back after (ADR 363)": Pair(
        python="""
import os
import unittest
from pathlib import Path
from unittest.mock import DEFAULT, MagicMock, PropertyMock, mock_open, patch

class Shop:
    tax = 2
    def price(self, item):
        return 10
    @property
    def size(self):
        return 1

def fetch(url):
    return "real " + url

def report():
    return fetch("u")

with patch("__main__.fetch", return_value="fake") as f:
    print(report(), f.call_args)
print(report())
with patch.object(Shop, "price", return_value=9) as p:
    print(Shop().price("tea"), p.call_args)
with patch.object(Shop, "price", autospec=True) as p:
    p.return_value = 5
    shop = Shop()
    print(shop.price("tea"), p.call_args == ((shop, "tea"), {}))
    shop.price.assert_called_once_with(shop, "tea")
    try:
        shop.price()
    except TypeError as e:
        print(e)
with patch.object(Shop, "size", new_callable=PropertyMock, return_value=4) as p:
    print(Shop().size, p.call_count)
print(Shop().size, Shop().price("x"))
with patch.object(os, "getcwd", return_value="/nowhere"):
    print(os.getcwd())
with patch("os.path.exists") as p:
    p.return_value = True
    print(os.path.exists("/no/such"))
print(os.getcwd() == "/nowhere", os.path.exists("/no/such"))
with patch.object(Path, "open", mock_open(read_data="one\\ntwo\\n")) as o:
    with Path("notes").open("w") as f:
        print(f.readline().strip(), f.read().strip())
        f.write("x")
    o.assert_called_once_with("w")
    o().write.assert_called_once_with("x")
prices = {"tea": 1}
with patch.dict(prices, {"pie": 2}, jam=3):
    print(prices)
with patch.dict(prices, clear=True):
    print(prices)
print(prices)
with patch.multiple(Shop, tax=7, price=DEFAULT) as made:
    print(Shop.tax, list(made), Shop().price is made["price"])
print(Shop.tax)
p = patch.object(Shop, "tax", 1)
print(p.start(), Shop.tax)
try:
    p.start()
except RuntimeError as e:
    print(e)
patch.stopall()
print(Shop.tax)
for bad in (lambda: patch.object(Shop, "gone").start(), lambda: patch.object(Shop, "tax", 1, return_value=2).start()):
    try:
        bad()
    except (AttributeError, TypeError) as e:
        print(str(e).replace("<class '__main__.Shop'>", "Shop"))
with patch.object(Shop, "gone", 5, create=True):
    print(Shop.gone)
print(hasattr(Shop, "gone"))

class TestShop(unittest.TestCase):
    @patch.object(Shop, "price")
    def test_price(self, price):
        price.return_value = 1
        self.assertEqual(Shop().price("a"), 1)
        price.assert_called_once_with("a")
    def test_failure(self):
        MagicMock(name="pay").assert_called_once()

result = unittest.main(exit=False, verbosity=0).result
print(result.testsRun, len(result.failures))
""",
        poop="""
M = Unittest.mock
patch = M.patch

class Shop:
    tax = 2
    def price(self, item):
        return 10
    @property
    def size(self):
        return 1

fetch = lambda url: "real " + url
report = lambda: fetch("u")

With(lambda: patch("__main__.fetch", return_value="fake")).do(lambda f: (report(), f.call_args).print())
report().print()
With(lambda: patch.object(Shop, "price", return_value=9)).do(lambda p: (Shop().price("tea"), p.call_args).print())

class Check:
    def run(self, p):
        p.return_value = 5
        shop = Shop()
        (shop.price("tea"), p.call_args == ((shop, "tea"), {})).print()
        shop.price.assert_called_once_with(shop, "tea")
        Try(lambda: shop.price()).except_(TypeError, lambda e: e.message().print()).run()

With(lambda: patch.object(Shop, "price", autospec=True)).do(lambda p: Check().run(p))
With(lambda: patch.object(Shop, "size", new_callable=M.PropertyMock, return_value=4)).do(lambda p: (Shop().size, p.call_count).print())
(Shop().size, Shop().price("x")).print()
With(lambda: patch.object(Os, "getcwd", return_value="/nowhere")).do(lambda p: Os.getcwd().print())

class Exists:
    def run(self, p):
        p.return_value = True
        Os.path.exists("/no/such").print()

With(lambda: patch("os.path.exists")).do(lambda p: Exists().run(p))
(Os.getcwd() == "/nowhere", Os.path.exists("/no/such")).print()

class Notes:
    def run(self, o):
        With(lambda: Path("notes").open("w")).do(lambda f: self.use(f))
        o.assert_called_once_with("w")
        o().write.assert_called_once_with("x")
    def use(self, f):
        (f.readline().strip(), f.read().strip()).print()
        f.write("x")

With(lambda: patch.object(Path, "open", M.mock_open(read_data="one\\ntwo\\n"))).do(lambda o: Notes().run(o))
prices = {"tea": 1}
With(lambda: patch.dict(prices, {"pie": 2}, jam=3)).do(lambda d: prices.print())
With(lambda: patch.dict(prices, clear=True)).do(lambda d: prices.print())
prices.print()
With(lambda: patch.multiple(Shop, tax=7, price=M.DEFAULT)).do(
    lambda made: (Shop.tax, list(made), Shop().price.is_identical(made.at("price"))).print()
)
Shop.tax.print()
p = patch.object(Shop, "tax", 1)
(p.start(), Shop.tax).print()
Try(lambda: p.start()).except_(RuntimeError, lambda e: e.message().print()).run()
patch.stopall()
Shop.tax.print()
(lambda: patch.object(Shop, "gone").start(), lambda: patch.object(Shop, "tax", 1, return_value=2).start()).do(
    lambda bad: Try(bad).except_((AttributeError, TypeError), lambda e: e.message().print()).run()
)
With(lambda: patch.object(Shop, "gone", 5, create=True)).do(lambda x: Shop.gone.print())
Shop.has_attr("gone").print()

class TestShop(Unittest.TestCase):
    def test_price(self, price):
        price.return_value = 1
        self.assertEqual(Shop().price("a"), 1)
        price.assert_called_once_with("a")
    test_price = patch.object(Shop, "price")(test_price)
    def test_failure(self):
        M.MagicMock(name="pay").assert_called_once()

result = Unittest.main(exit=False, verbosity=0).result
(result.testsRun, result.failures.len()).print()
""",
    ),
    "mocks that are awaited, and one another thread calls (ADR 362)": Pair(
        python="""
import asyncio
import threading
from unittest.mock import AsyncMock, MagicMock, ThreadingMock, call, create_autospec, patch

class Api:
    async def get(self, path):
        return "real"
    def close(self):
        pass

async def double(x):
    return x * 2

async def main():
    m = AsyncMock(return_value=3)
    print(await m(1), m.await_count, m.await_args, m.await_args_list)
    m.assert_awaited_once_with(1)
    m.side_effect = double
    print(await m(4))
    m.side_effect = [1, KeyError("k")]
    print(await m())
    try:
        await m()
    except KeyError as e:
        print(e.args[0])
    try:
        await m()
    except StopAsyncIteration:
        print("no more")
    api = create_autospec(Api, instance=True)
    api.get.return_value = "fake"
    print(await api.get("/"), type(api.close).__name__)
    api.get.assert_awaited_once_with("/")
    m.assert_has_awaits([call(1), call(4)])
    with patch.object(Api, "get", return_value="patched"):
        print(await Api().get("/x"))
    print(await Api().get("/x"))
    unused = AsyncMock(name="unused")
    try:
        unused.assert_awaited()
    except AssertionError as e:
        print(e)
    async with MagicMock(**{"__aenter__.return_value": "in"}) as entered:
        print(entered)

asyncio.run(main())
t = ThreadingMock(timeout=5)
threading.Thread(target=lambda: t.ready(1)).start()
t.ready.wait_until_called()
t.ready.wait_until_any_call_with(1)
print(t.mock_calls)
try:
    t.never.wait_until_called(timeout=0.01)
except AssertionError as e:
    print(e)
""",
        poop="""
M = Unittest.mock

class Api:
    async def get(self, path):
        return "real"
    def close(self):
        pass

class Main:
    async def double(self, x):
        return x * 2
    async def fails(self, m, kind, block):
        coro = m()
        await_try = Try(lambda: coro).except_(kind, block)
        await_try.await_()
    async def seen(self, value):
        value.print()
    async def patched(self):
        Api().get("/x").await_().print()
    async def run(self):
        m = M.AsyncMock(return_value=3)
        (m(1).await_(), m.await_count, m.await_args, m.await_args_list).print()
        m.assert_awaited_once_with(1)
        m.side_effect = self.double
        m(4).await_().print()
        m.side_effect = [1, KeyError("k")]
        m().await_().print()
        self.fails(m, KeyError, lambda e: e.message().print()).await_()
        self.fails(m, StopAsyncIteration, lambda e: "no more".print()).await_()
        api = M.create_autospec(Api, instance=True)
        api.get.return_value = "fake"
        (api.get("/").await_(), api.close.class_name()).print()
        api.get.assert_awaited_once_with("/")
        m.assert_has_awaits([M.call(1), M.call(4)])
        p = M.patch.object(Api, "get", return_value="patched")
        p.start()
        self.patched().await_()
        p.stop()
        self.patched().await_()
        unused = M.AsyncMock(name="unused")
        Try(lambda: unused.assert_awaited()).except_(AssertionError, lambda e: e.message().print()).run()
        AsyncWith(lambda: M.MagicMock(**{"__aenter__.return_value": "in"})).do(lambda entered: self.seen(entered)).await_()

Async.run(Main().run())
t = M.ThreadingMock(timeout=5)
Threading.Thread(target=lambda: t.ready(1)).start()
t.ready.wait_until_called()
t.ready.wait_until_any_call_with(1)
t.mock_calls.print()
Try(lambda: t.never.wait_until_called(timeout=0.01)).except_(AssertionError, lambda e: e.message().print()).run()
""",
    ),
}


# --- The comparison ---------------------------------------------------------


@pytest.fixture(scope="module")
def poop() -> Iterator[PoopRunner]:
    with PoopRunner() as runner:
        yield runner


def _sources(pair: Pair) -> tuple[str, str]:
    """Each side's program, with what its recipe adds."""
    recipe = pair.recipe
    sources = [pair.python, pair.poop]
    for old, new in recipe.swap:
        assert any(old in source for source in sources), f"nothing to swap: {old}"
        sources = [source.replace(old, new) for source in sources]
    own = (recipe.python_setup, recipe.poop_setup)
    whole = []
    for is_poop, source in enumerate(sources):
        body = echoed(source, poop=bool(is_poop)) if recipe.echo else source
        shown = (
            f"({each}).print()" if is_poop else f"print({each})" for each in recipe.show
        )
        whole.append(
            "\n".join([own[is_poop], recipe.setup, body, *shown, recipe.then[is_poop]])
        )
    return whole[0], whole[1]


def _outcome(
    run: Callable[[Program], Outcome], source: str, recipe: Recipe
) -> tuple[Outcome, bytes]:
    """What `source` left, and what the client it serves was answered."""
    program = Program(source, recipe.argv, recipe.stdin, recipe.files)
    if recipe.client is not None:
        port = free_port()
        with ThreadPoolExecutor(1) as pool:
            answered = pool.submit(recipe.client, port)
            outcome = run(_on(program, port))
            return outcome, answered.result()
    with recipe.server() if recipe.server else nullcontext() as server:
        return run(_on(program, server.port if server else 0)), b""


def _on(program: Program, port: int) -> Program:
    return replace(program, source=program.source.replace("{port}", str(port)))


def _values(line: str) -> list[str]:
    """A shown value's `str` and `repr`, or the line itself where a prompt or a
    child process wrote it."""
    try:
        return json.loads(line)
    except ValueError:
        return [line]


def _differences(python: list[str], poop: list[str]) -> set[tuple[str, str]]:
    return {
        pair
        for ours, theirs in zip(python, poop, strict=True)
        if ours != theirs
        for pair in zip(_values(ours), _values(theirs), strict=True)
        if pair[0] != pair[1]
    }


def _masked(outcome: Outcome, recipe: Recipe) -> Outcome:
    """`outcome` with what differs on every run left out, and only the lines of
    standard error the recipe compares."""

    def masked(text: str) -> str:
        for pattern in recipe.mask:
            text = re.sub(pattern, "…", text)
        return text

    return Outcome(
        shown=[masked(line) for line in outcome.shown],
        errors=[masked(line) for line in outcome.errors[recipe.errors]],
        status=outcome.status,
        files={name: masked(text) for name, text in outcome.files.items()},
    )


def _compare(pair: Pair, poop: PoopRunner, place: Path) -> None:
    recipe = pair.recipe
    python_source, poop_source = _sources(pair)
    python_run, python_answer = _outcome(
        lambda program: run_python(program, place / "python"), python_source, recipe
    )
    poop_run, poop_answer = _outcome(
        lambda program: poop.run(program, place / "poop"), poop_source, recipe
    )
    python, ours = _masked(python_run, recipe), _masked(poop_run, recipe)

    # Python's side first: it says what is right, so it has to run as expected,
    # and to show something, or the two would agree on nothing.
    trail = "\n".join(python_run.errors)
    assert python.status == (1 if recipe.fails else recipe.status), trail
    given = {
        name: as_text(content.encode() if isinstance(content, str) else content)
        for name, content in recipe.files
    }
    left = (python.shown, python.errors, python.status, python_answer)
    assert any(left) or python.files != given, (
        "the Python side shows nothing to compare: give the recipe `echo`, "
        "`show` or `then`"
    )

    trail = "\n".join(poop_run.errors)
    assert ours.status == (4 if recipe.fails else recipe.status), trail
    if recipe.differs:
        decided = {(each.python, each.poop) for each in recipe.differs}
        assert _differences(python.shown, ours.shown) == decided
    else:
        assert ours.shown == python.shown
    assert ours.errors == python.errors
    assert ours.files == python.files
    assert poop_answer == python_answer


def _cases(pairs: dict[str, Pair]) -> list[ParameterSet]:
    return [
        pytest.param(
            pair,
            id=name,
            marks=pytest.mark.xfail(reason=pair.recipe.bug, strict=True)
            if pair.recipe.bug
            else (),
        )
        for name, pair in pairs.items()
        if name not in _NOT_COMPARED
    ]


@pytest.mark.parametrize("pair", _cases(_recipes()))
def test_a_migration_recipe_does_what_python_does(
    pair: Pair, poop: PoopRunner, tmp_path: Path
) -> None:
    _compare(pair, poop, tmp_path)


@pytest.mark.parametrize("pair", _cases(_PROGRAMS))
def test_a_program_does_what_python_does(
    pair: Pair, poop: PoopRunner, tmp_path: Path
) -> None:
    _compare(pair, poop, tmp_path)


def test_every_entry_names_a_recipe_of_the_migration_guide() -> None:
    """A heading renamed in `MIGRATION.md` would leave its entry unused."""
    assert _RECIPES.keys() | _NOT_COMPARED.keys() <= _recipes().keys()
    assert not _RECIPES.keys() & _NOT_COMPARED.keys()


def test_every_decided_difference_cites_an_adr() -> None:
    cited = {
        each.adr
        for pair in (*_recipes().values(), *_PROGRAMS.values())
        for each in pair.recipe.differs
    }
    adrs = REPO_ROOT / "doc" / "adr"
    assert [adr for adr in cited if not list(adrs.glob(f"{adr:04}-*.md"))] == []
