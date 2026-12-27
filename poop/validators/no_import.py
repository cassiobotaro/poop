from typing import TYPE_CHECKING

from poop.validators.base import CollectingValidator, ErrorCollector

if TYPE_CHECKING:
    import ast

# The names a program is handed in place of an import, in the sentence for a
# module POOP does not mirror. `test_the_names_in_the_sentence_are_the_ones_a_program_is_handed`
# keeps it in step with `DEFAULT_NAMESPACE`.
_INJECTED = (
    "Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, "
    "Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, "
    "Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, "
    "Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, "
    "Glob, Zlib, Csv, dataclass, field, KW_ONLY, InitVar, Dataclasses, Operator, "
    "Base64, Hashlib, Uuid, ZoneInfo, Gzip, Tomllib, Functools, ElementTree, Email, "
    "Logging, Sqlite3, Html, Shlex, Graphlib, Pprint, HTTPStatus, HTTPMethod, "
    "Colorsys, Calendar, Unicodedata, Difflib, Urllib, Argparse, Struct, Array, "
    "Http, Cmath, Copy, Binascii, Mimetypes, Bz2, Lzma, Tempfile, Shutil, Zipfile, "
    "Tarfile, Configparser, Contextlib, Io, Filecmp, Quopri, Reprlib, Plistlib, "
    "Dbm, Locale, Gettext, Codecs, Pickle, Shelve, Poplib, Smtplib, Imaplib, "
    "Ftplib, Socketserver, Xmlrpc, Stat, Getpass, Contextvars, Hmac, Netrc, Zstd, "
    "Errno, Keyword, Ipaddress, Sched, Mailbox, Wave, Platform, Traceback, Ssl, "
    "Warnings, Timeit, Subprocess, Os, Unittest, Cmd, Stringprep, Pickletools, "
    "Linecache, Queue, Atexit, Webbrowser, Mmap, Threading, Signal, "
    "Multiprocessing, Sys, Socket, Select, Concurrent, Weakref, Abc, Typing"
)


def _unmirrored(module: str) -> str:
    """The refusal for a module outside the closed list of ADR 286."""
    return (
        f"import is forbidden — {module} is not a module POOP mirrors; "
        f"the names it injects ({_INJECTED}) are already in scope"
    )


# The modules POOP mirrors, a closed list (ADR 286), each with its own ADR in
# `doc/adr/` and the sentence that tells the reader who reaches for one its
# spelling rather than that it does not exist.
_MIRRORED: dict[str, str] = {
    "math": "import is forbidden — math is already in scope as Math, "
    "as in Math.sqrt(2)",
    "random": "import is forbidden — random is already in scope as Random, "
    "as in Random.randint(1, 6)",
    "statistics": "import is forbidden — statistics is already in scope as "
    "Statistics, as in Statistics.mean([1, 2, 3])",
    "json": "import is forbidden — json is already in scope as Json, "
    "as in Json.dumps([1, 2])",
    "re": "import is forbidden — re is already in scope as Re, "
    'as in Re.search("a+", "baa")',
    "decimal": "import is forbidden — decimal is already in scope as Decimal, "
    'as in Decimal("1.10")',
    "textwrap": "import is forbidden — textwrap is already in scope as "
    'Textwrap, as in Textwrap.fill("some text", width=40)',
    "string": "import is forbidden — string is already in scope as String, "
    'as in String.capwords("hello world")',
    "fractions": "import is forbidden — fractions is already in scope as "
    "Fraction, as in Fraction(3, 4)",
    "enum": "import is forbidden — enum is already in scope as Enum, IntEnum, "
    "StrEnum, Flag, IntFlag and auto, as in class Color(Enum)",
    "heapq": "import is forbidden — heapq is already in scope as Heapq, "
    "as in Heapq.nsmallest(2, [3, 1, 2])",
    "itertools": "import is forbidden — itertools is already in scope as "
    "Itertools, as in Itertools.count(1)",
    "bisect": "import is forbidden — bisect is already in scope as Bisect, "
    "as in Bisect.bisect([1, 3, 5], 4)",
    "datetime": "import is forbidden — datetime's types are already in scope "
    "as Date, Time, DateTime, TimeDelta and TimeZone, as in Date.today()",
    "time": "import is forbidden — time is already in scope as Time, "
    "as in Time.sleep(1)",
    "secrets": "import is forbidden — secrets is already in scope as Secrets, "
    "as in Secrets.token_hex(16)",
    "pathlib": "import is forbidden — pathlib is already in scope as Path, "
    'as in Path("data.txt")',
    "asyncio": "import is forbidden — asyncio is already in scope as Async, "
    "as in Async.run(obj.main())",
    "collections": "import is forbidden — collections is already in scope as "
    "Counter, deque, defaultdict, OrderedDict, namedtuple and ChainMap, "
    'as in Counter("abracadabra")',
    "base64": "import is forbidden — base64 is already in scope as Base64, "
    'as in Base64.b64encode(b"hi")',
    "hashlib": "import is forbidden — hashlib is already in scope as Hashlib, "
    'as in Hashlib.sha256(b"poop")',
    "uuid": "import is forbidden — uuid is already in scope as Uuid, "
    "as in Uuid.uuid4()",
    "fnmatch": "import is forbidden — fnmatch is already in scope as Fnmatch, "
    'as in Fnmatch.fnmatch("poop.py", "*.py")',
    "glob": "import is forbidden — glob is already in scope as Glob, "
    'as in Glob.glob("*.txt")',
    "zlib": "import is forbidden — zlib is already in scope as Zlib, "
    'as in Zlib.compress(b"data")',
    "csv": "import is forbidden — csv is already in scope as Csv, "
    'as in Csv.reader(["a,b", "1,2"])',
    "dataclasses": "import is forbidden — dataclasses is already in scope as "
    "dataclass, field, KW_ONLY, InitVar and Dataclasses, as in @dataclass "
    "over class Point(Object)",
    "operator": "import is forbidden — operator is already in scope as Operator, "
    "as in Operator.add(1, 2)",
    "zoneinfo": "import is forbidden — zoneinfo is already in scope as "
    'ZoneInfo, as in ZoneInfo("America/Sao_Paulo")',
    "gzip": "import is forbidden — gzip is already in scope as Gzip, "
    'as in Gzip.compress(b"data")',
    "tomllib": "import is forbidden — tomllib is already in scope as Tomllib, "
    "as in Tomllib.loads('a = 1')",
    "functools": "import is forbidden — functools is already in scope as Functools, "
    "as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])",
    "xml": "import is forbidden — xml.etree.ElementTree is already in scope as "
    'ElementTree, as in ElementTree.fromstring("<a/>")',
    "email": "import is forbidden — email is already in scope as Email, "
    "as in Email.message_from_string(text)",
    "logging": "import is forbidden — logging is already in scope as Logging, "
    'as in Logging.getLogger("app")',
    "sqlite3": "import is forbidden — sqlite3 is already in scope as Sqlite3, "
    'as in Sqlite3.connect(":memory:")',
    "html": "import is forbidden — html is already in scope as Html, "
    'as in Html.escape("<b>")',
    "shlex": "import is forbidden — shlex is already in scope as Shlex, "
    "as in Shlex.split(\"cp 'my file' dest\")",
    "graphlib": "import is forbidden — graphlib is already in scope as Graphlib, "
    'as in Graphlib.TopologicalSorter({"b": ["a"]})',
    "pprint": "import is forbidden — pprint is already in scope as Pprint, "
    "as in Pprint.pprint(data, width=40)",
    "http": "import is forbidden — http is already in scope as Http, HTTPStatus and "
    'HTTPMethod, as in Http.client.HTTPConnection("example.com")',
    "colorsys": "import is forbidden — colorsys is already in scope as Colorsys, "
    "as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)",
    "calendar": "import is forbidden — calendar is already in scope as Calendar, "
    "as in Calendar.isleap(2028)",
    "unicodedata": "import is forbidden — unicodedata is already in scope as Unicodedata, "
    'as in Unicodedata.name("é")',
    "difflib": "import is forbidden — difflib is already in scope as Difflib, "
    'as in Difflib.get_close_matches("appel", ["apple", "ape"])',
    "urllib": "import is forbidden — urllib is already in scope as Urllib, "
    'as in Urllib.parse.quote("a b")',
    "argparse": "import is forbidden — argparse is already in scope as Argparse, "
    'as in Argparse.ArgumentParser(prog="app")',
    "struct": "import is forbidden — struct is already in scope as Struct, "
    'as in Struct.pack(">I", 1)',
    "array": "import is forbidden — array is already in scope as Array, "
    'as in Array("i", [1, 2])',
    "cmath": "import is forbidden — cmath is already in scope as Cmath, "
    "as in Cmath.sqrt(-1)",
    "copy": "import is forbidden — copy is already in scope as Copy, "
    "as in Copy.deepcopy(xs)",
    "binascii": "import is forbidden — binascii is already in scope as Binascii, "
    'as in Binascii.hexlify(b"hi")',
    "mimetypes": "import is forbidden — mimetypes is already in scope as Mimetypes, "
    'as in Mimetypes.guess_type("page.html")',
    "bz2": "import is forbidden — bz2 is already in scope as Bz2, "
    'as in Bz2.compress(b"data")',
    "lzma": "import is forbidden — lzma is already in scope as Lzma, "
    'as in Lzma.compress(b"data")',
    "tempfile": "import is forbidden — tempfile is already in scope as Tempfile, "
    "as in Tempfile.TemporaryFile()",
    "shutil": "import is forbidden — shutil is already in scope as Shutil, "
    'as in Shutil.copy("a.txt", "b.txt")',
    "zipfile": "import is forbidden — zipfile is already in scope as Zipfile, "
    'as in Zipfile.ZipFile("a.zip")',
    "tarfile": "import is forbidden — tarfile is already in scope as Tarfile, "
    'as in Tarfile.open("a.tar.gz")',
    "configparser": "import is forbidden — configparser is already in scope as Configparser, "
    "as in Configparser.ConfigParser()",
    "contextlib": "import is forbidden — contextlib is already in scope as Contextlib, "
    "as in Contextlib.suppress(KeyError)",
    "io": "import is forbidden — io is already in scope as Io, as in Io.StringIO()",
    "filecmp": "import is forbidden — filecmp is already in scope as Filecmp, "
    'as in Filecmp.cmp("a.txt", "b.txt")',
    "quopri": "import is forbidden — quopri is already in scope as Quopri, "
    'as in Quopri.encodestring(b"a=b")',
    "reprlib": "import is forbidden — reprlib is already in scope as Reprlib, "
    "as in Reprlib.repr(xs)",
    "plistlib": "import is forbidden — plistlib is already in scope as Plistlib, "
    "as in Plistlib.loads(data)",
    "dbm": "import is forbidden — dbm is already in scope as Dbm, "
    'as in Dbm.open("cache", "c")',
    "locale": "import is forbidden — locale is already in scope as Locale, "
    'as in Locale.setlocale(Locale.LC_ALL, "")',
    "gettext": "import is forbidden — gettext is already in scope as Gettext, "
    'as in Gettext.translation("app", "locale")',
    "codecs": "import is forbidden — codecs is already in scope as Codecs, "
    'as in Codecs.encode("olá", "utf-8")',
    "pickle": "import is forbidden — pickle is already in scope as Pickle, "
    "as in Pickle.dumps(xs)",
    "shelve": "import is forbidden — shelve is already in scope as Shelve, "
    'as in Shelve.open("cache")',
    "poplib": "import is forbidden — poplib is already in scope as Poplib, "
    'as in Poplib.POP3("mail.example.com")',
    "smtplib": "import is forbidden — smtplib is already in scope as Smtplib, "
    'as in Smtplib.SMTP("mail.example.com")',
    "imaplib": "import is forbidden — imaplib is already in scope as Imaplib, "
    'as in Imaplib.IMAP4("mail.example.com")',
    "ftplib": "import is forbidden — ftplib is already in scope as Ftplib, "
    'as in Ftplib.FTP("ftp.example.com")',
    "socketserver": "import is forbidden — socketserver is already in scope as Socketserver, "
    "as in class Echo(Socketserver.StreamRequestHandler)",
    "xmlrpc": "import is forbidden — xmlrpc is already in scope as Xmlrpc, "
    'as in Xmlrpc.client.ServerProxy("http://localhost:8000")',
    "stat": "import is forbidden — stat is already in scope as Stat, "
    'as in Stat.filemode(Path("a.txt").stat().st_mode)',
    "getpass": "import is forbidden — getpass is already in scope as Getpass, "
    "as in Getpass.getuser()",
    "contextvars": "import is forbidden — contextvars is already in scope as "
    'Contextvars, as in Contextvars.ContextVar("user")',
    "hmac": "import is forbidden — hmac is already in scope as Hmac, "
    'as in Hmac.new(b"key", b"msg", "sha256")',
    "netrc": "import is forbidden — netrc is already in scope as Netrc, "
    'as in Netrc.netrc().authenticators("example.com")',
    "compression.zstd": "import is forbidden — compression.zstd is already in scope as Zstd, "
    'as in Zstd.compress(b"data")',
    "errno": "import is forbidden — errno is already in scope as Errno, "
    "as in Errno.ENOENT",
    "keyword": "import is forbidden — keyword is already in scope as Keyword, "
    'as in Keyword.iskeyword("class")',
    "ipaddress": "import is forbidden — ipaddress is already in scope as Ipaddress, "
    'as in Ipaddress.ip_address("192.0.2.1")',
    "sched": "import is forbidden — sched is already in scope as Sched, "
    "as in Sched.scheduler()",
    "mailbox": "import is forbidden — mailbox is already in scope as Mailbox, "
    'as in Mailbox.mbox("inbox")',
    "wave": "import is forbidden — wave is already in scope as Wave, "
    'as in Wave.open("tone.wav")',
    "platform": "import is forbidden — platform is already in scope as Platform, "
    "as in Platform.system()",
    "traceback": "import is forbidden — traceback is already in scope as Traceback, "
    "as in Traceback.format_exc()",
    "ssl": "import is forbidden — ssl is already in scope as Ssl, "
    "as in Ssl.create_default_context()",
    "warnings": "import is forbidden — warnings is already in scope as Warnings, "
    'as in Warnings.warn("careful")',
    "timeit": "import is forbidden — timeit is already in scope as Timeit, "
    "as in Timeit.timeit(lambda: 2 ** 10, number=1000)",
    "subprocess": "import is forbidden — subprocess is already in scope as "
    'Subprocess, as in Subprocess.run(["ls", "-l"])',
    "os": "import is forbidden — os is already in scope as Os, as in Os.getcwd()",
    "unittest": "import is forbidden — unittest is already in scope as Unittest, "
    "as in class TestSum(Unittest.TestCase)",
    "cmd": "import is forbidden — cmd is already in scope as Cmd, "
    "as in class Shell(Cmd.Cmd)",
    "stringprep": "import is forbidden — stringprep is already in scope as Stringprep, "
    'as in Stringprep.in_table_c11(" ")',
    "pickletools": "import is forbidden — pickletools is already in scope as Pickletools, "
    "as in Pickletools.dis(Pickle.dumps(xs))",
    "linecache": "import is forbidden — linecache is already in scope as Linecache, "
    'as in Linecache.getline("notes.txt", 1)',
    "queue": "import is forbidden — queue is already in scope as Queue, "
    "as in Queue.Queue()",
    "atexit": "import is forbidden — atexit is already in scope as Atexit, "
    'as in Atexit.register(lambda: "bye".print())',
    "webbrowser": "import is forbidden — webbrowser is already in scope as Webbrowser, "
    'as in Webbrowser.open("https://python.org")',
    "mmap": "import is forbidden — mmap is already in scope as Mmap, "
    'as in Mmap.mmap(Path("data.bin").open("r+b"), 0)',
    "threading": "import is forbidden — threading is already in scope as Threading, "
    'as in Threading.Thread(target=lambda: "hi".print()).start()',
    "signal": "import is forbidden — signal is already in scope as Signal, "
    'as in Signal.signal(Signal.SIGTERM, lambda signum, frame: "bye".print())',
    "multiprocessing": "import is forbidden — multiprocessing is already in scope as Multiprocessing, "
    'as in Multiprocessing.get_context("fork").Process(target=lambda: "hi".print()).start()',
    "socket": "import is forbidden — socket is already in scope as Socket, "
    'as in Socket.create_connection(("example.com", 80))',
    "select": "import is forbidden — select is already in scope as Select, "
    "as in Select.select([sock], [], [], 1.0)",
    "concurrent": "import is forbidden — concurrent is already in scope as Concurrent, "
    "as in Concurrent.futures.ThreadPoolExecutor()",
    "weakref": "import is forbidden — weakref is already in scope as Weakref, "
    "as in Weakref.ref(obj)",
    "abc": "import is forbidden — abc is already in scope as Abc, "
    "as in class Shape(Abc.ABC)",
    "typing": "import is forbidden — typing is already in scope as Typing, "
    "as in count: Typing.Optional[int] = None",
    "sys": "import is forbidden — sys is already in scope as Sys, "
    'as in Sys.stderr.write("oops\\n")',
}


def _mirror(module: str | None) -> str | None:
    """The sentence for an import of a mirrored module or a submodule of one.

    The longest mirrored prefix wins, so `compression.zstd` is found under its
    own name while the rest of the `compression` package is not mirrored.
    """
    if module is None:
        return None
    parts = module.split(".")
    prefixes = (".".join(parts[:n]) for n in range(len(parts), 0, -1))
    return next((_MIRRORED[p] for p in prefixes if p in _MIRRORED), None)


def in_scope_as(module: str) -> str | None:
    """`math is already in scope as Math, …`, or `None` for a module not mirrored."""
    sentence = _MIRRORED.get(module)
    return sentence and sentence.removeprefix("import is forbidden — ")


class _Visitor(ErrorCollector):
    def visit_Import(self, node: ast.Import) -> None:
        named = (_mirror(alias.name) for alias in node.names)
        self.report(
            next((m for m in named if m), None) or _unmirrored(node.names[0].name),
            node,
        )

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        # `from compression import zstd` names the mirrored module in the
        # alias, not in `node.module`.
        named = (
            (_mirror(f"{node.module}.{alias.name}") for alias in node.names)
            if node.module
            else iter(())
        )
        self.report(
            _mirror(node.module)
            or next((m for m in named if m), None)
            or _unmirrored("." * node.level + (node.module or "")),
            node,
        )


class NoImportValidator(CollectingValidator):
    visitor = _Visitor
