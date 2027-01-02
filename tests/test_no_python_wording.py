"""No failure a program can reach describes a construct POOP forbids.

The rewordings live in nine wrappers, two transformers and one translation
step, and each was verified where it was written. This is the test that says
they add up: it runs failing programs end to end, through the same path a user
sees, and refuses the phrases that name Python's constructs rather than POOP's
messages.

A per-site assertion cannot do this — the next wrapper is free to reintroduce
any of them, which is how the ten proposals accumulated in the first place.
"""

import ast
import codecs
import contextlib
import importlib
import inspect
import io
import os
import pathlib
import pkgutil
import re
import shelve
import struct
import tarfile
import tempfile
import unittest
import wave
import zipfile
import zoneinfo
from types import MethodType
from typing import Any, cast
lazy from collections.abc import AsyncIterator, Iterator

import pytest

import poop.types
from poop import Interpreter
from poop.errors import PoopError
from poop.transformers.sqlite3_ import Sqlite3
from poop.types import mirrors
from poop.types._message import poop_message
from poop.types._os_bridge import STRUCTS, DirEntry, Scandir, walked
from poop.types._selectors import is_message
from poop.types.abc_ import ABC, Abc
from poop.types.argparse_ import (
    Action,
    Argparse,
    ArgumentDefaultsHelpFormatter,
    ArgumentParser,
    BooleanOptionalAction,
    HelpFormatter,
    MetavarTypeHelpFormatter,
    Namespace,
    RawDescriptionHelpFormatter,
    RawTextHelpFormatter,
)
from poop.types.array_ import Array
from poop.types.async_ import Async, _AsCompleted
from poop.types.async_future import Future, Task
from poop.types.async_generator import AsyncGenerator
from poop.types.async_queue import LifoQueue, PriorityQueue, Queue
from poop.types.async_streams import Server, StreamReader, StreamWriter
from poop.types.async_subprocess import AsyncSubprocess, Process
from poop.types.async_sync import (
    Barrier,
    BoundedSemaphore,
    Condition,
    Event,
    Lock,
    Semaphore,
)
from poop.types.async_with import AsyncWith
from poop.types.atexit_ import Atexit
from poop.types.base64_ import Base64
from poop.types.binascii_ import Binascii
from poop.types.bisect_ import Bisect
from poop.types.block import Block, BoundBlock
from poop.types.boolean import false, true
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.bz2_ import Bz2, BZ2Compressor, BZ2Decompressor
from poop.types.calendar_ import (
    BaseCalendar,
    Calendar,
    Day,
    HTMLCalendar,
    Month,
    TextCalendar,
)
from poop.types.chain_map import ChainMap
from poop.types.cmath_ import Cmath
from poop.types.cmd_ import Cmd, CmdModule
from poop.types.codecs_ import CodecInfo, Codecs, IncrementalDecoder, IncrementalEncoder
from poop.types.colorsys_ import Colorsys
from poop.types.complex import Complex
from poop.types.concurrent_futures import (
    AsCompleted,
    Concurrent,
    DoneAndNotDoneFutures,
    Executor,
    FuturesModule,
    Map,
    ProcessPoolExecutor,
    ThreadPoolExecutor,
)
from poop.types.concurrent_futures import Future as ConcurrentFuture
from poop.types.configparser_ import (
    BasicInterpolation,
    ConfigParser,
    Configparser,
    ExtendedInterpolation,
    Interpolation,
    RawConfigParser,
)
from poop.types.contextlib_ import (
    AsyncExitStack,
    AsyncGeneratorContextManager,
    Contextlib,
    ExitStack,
    GeneratorContextManager,
    aclosing,
    chdir,
    closing,
    nullcontext,
    redirect_stderr,
    redirect_stdout,
    suppress,
)
from poop.types.contextvars_ import Context as VarContext
from poop.types.contextvars_ import ContextVar, Contextvars
from poop.types.copy_ import Copy
from poop.types.coroutine import Coroutine, discard
from poop.types.counter import Counter
from poop.types.csv_ import Csv
from poop.types.dataclasses_ import Dataclasses, Field
from poop.types.datetime_ import Date, DateTime, Time, TimeDelta, TimeZone
from poop.types.dbm_ import Database, Dbm
from poop.types.decimal_ import Decimal
from poop.types.decimal_context import Context
from poop.types.default_dict import DefaultDict
from poop.types.deque import Deque
from poop.types.dict import Dict
from poop.types.difflib_ import Difflib
from poop.types.elementtree_ import ElementTree
from poop.types.ellipsis import ellipsis
from poop.types.email_ import (
    Email,
    EmailMessage,
    ErrorsModule,
    MessageModule,
    ParserModule,
    PolicyModule,
    UtilsModule,
)
from poop.types.enum_ import (
    Enum,
    EnumCheck,
    Flag,
    FlagBoundary,
    IntEnum,
    IntFlag,
    StrEnum,
    auto,
    member,
    nonmember,
    verify,
)
from poop.types.errno_ import Errno
from poop.types.error import Error
from poop.types.exceptions import MIRRORS, PoopExcMeta
from poop.types.file import File
from poop.types.filecmp_ import Filecmp, dircmp
from poop.types.fileinput_ import FileInput, Fileinput
from poop.types.float import Float
from poop.types.fnmatch_ import Fnmatch
from poop.types.formatter import Formatter
from poop.types.fraction import Fraction
from poop.types.frozen_dict import FrozenDict
from poop.types.frozen_set import FrozenSet
from poop.types.ftplib_ import FTP, FTP_TLS, Ftplib
from poop.types.functools_ import Functools, SingleDispatchMethod
from poop.types.generator import Generator
from poop.types.getpass_ import Getpass
from poop.types.gettext_ import Gettext, GNUTranslations, NullTranslations
from poop.types.glob_ import Glob, GlobIterator
from poop.types.graphlib_ import Graphlib, TopologicalSorter
from poop.types.grp_ import Grp, struct_group
from poop.types.gzip_ import Gzip
from poop.types.hashlib_ import Hashlib
from poop.types.heapq_ import Heapq, Merge
from poop.types.hmac_ import Hmac
from poop.types.html_ import Html
from poop.types.html_entities import EntitiesModule
from poop.types.html_parser import HTMLParser
from poop.types.html_parser import ParserModule as HtmlParserModule
from poop.types.http_ import Http
from poop.types.http_client import ClientModule, HTTPConnection, HTTPSConnection
from poop.types.http_cookiejar import (
    Cookie,
    CookieJar,
    CookiejarModule,
    CookiePolicy,
    DefaultCookiePolicy,
    FileCookieJar,
    LWPCookieJar,
    MozillaCookieJar,
)
from poop.types.http_cookies import BaseCookie, CookiesModule, SimpleCookie
from poop.types.http_server import (
    BaseHTTPRequestHandler,
    HTTPServer,
    HTTPSServer,
    ServerModule,
    SimpleHTTPRequestHandler,
    ThreadingHTTPServer,
    ThreadingHTTPSServer,
)
from poop.types.http_status import HTTPMethod, HTTPStatus
from poop.types.imaplib_ import IMAP4, IMAP4_SSL, IMAP4_stream, Imaplib
from poop.types.int import Int
from poop.types.io_ import BytesIO, Io, StringIO
from poop.types.ipaddress_ import (
    Ipaddress,
    IPv4Address,
    IPv4Interface,
    IPv4Network,
    IPv6Address,
    IPv6Interface,
    IPv6Network,
)
from poop.types.itertools_ import Count, Itertools
from poop.types.json_ import Json
from poop.types.keyword_ import Keyword
from poop.types.linecache_ import Linecache
from poop.types.list import List
from poop.types.locale_ import Locale
from poop.types.logging_ import (
    FileHandler,
    Filter,
    Handler,
    Logger,
    LoggerAdapter,
    Logging,
    LogRecord,
    NullHandler,
    StreamHandler,
)
from poop.types.logging_ import Formatter as LogFormatter
from poop.types.logging_config import ConfigModule
from poop.types.logging_handlers import (
    BaseRotatingHandler,
    BufferingHandler,
    DatagramHandler,
    HandlersModule,
    HTTPHandler,
    MemoryHandler,
    QueueHandler,
    QueueListener,
    RotatingFileHandler,
    SMTPHandler,
    SocketHandler,
    SysLogHandler,
    TimedRotatingFileHandler,
    WatchedFileHandler,
)
from poop.types.lzma_ import Lzma, LZMACompressor, LZMADecompressor
from poop.types.mailbox_ import (
    MH,
    MMDF,
    Mailbox,
    MailboxMessage,
    Maildir,
    MaildirMessage,
    Mbox,
    MboxMessage,
    MHMessage,
    MMDFMessage,
)
from poop.types.mapping_proxy import MappingProxy
from poop.types.math_ import Math
from poop.types.memory_view import MemoryView
from poop.types.meta import PoopMeta
from poop.types.mimetypes_ import Mimetypes
from poop.types.mmap_ import Mmap, mmap
from poop.types.multiprocessing_ import Barrier as ProcessBarrier
from poop.types.multiprocessing_ import BoundedSemaphore as ProcessBoundedSemaphore
from poop.types.multiprocessing_ import Condition as ProcessCondition
from poop.types.multiprocessing_ import Connection as ProcessConnection
from poop.types.multiprocessing_ import Event as ProcessEvent
from poop.types.multiprocessing_ import (
    ForkContext,
    ForkServerContext,
    MultiprocessingModule,
    SpawnContext,
)
from poop.types.multiprocessing_ import JoinableQueue as ProcessJoinableQueue
from poop.types.multiprocessing_ import Lock as ProcessLock
from poop.types.multiprocessing_ import Queue as ProcessQueue
from poop.types.multiprocessing_ import RLock as ProcessRLock
from poop.types.multiprocessing_ import Semaphore as ProcessSemaphore
from poop.types.multiprocessing_ import SimpleQueue as ProcessSimpleQueue
from poop.types.multiprocessing_manager import (
    AcquirerProxy,
    ArrayProxy,
    AutoProxy,
    BarrierProxy,
    BaseProxy,
    Cell,
    ConditionProxy,
    DictProxy,
    EventProxy,
    ListProxy,
    NamespaceProxy,
    SetProxy,
    SyncManager,
    ValueProxy,
)
from poop.types.multiprocessing_pool import (
    ApplyResult,
    AsyncResult,
    IMapIterator,
    MapResult,
    Pool,
)
from poop.types.multiprocessing_shared import (
    RawArray,
    RawBytes,
    RawText,
    RawValue,
    Synchronized,
    SynchronizedArray,
    SynchronizedString,
)
from poop.types.named_tuple import namedtuple
from poop.types.netrc_ import Netrc, netrc
from poop.types.none import none
from poop.types.normal_dist import NormalDist
from poop.types.object import Object
from poop.types.operator_ import Operator
from poop.types.ordered_dict import OrderedDict
from poop.types.os_ import Environ, EnvironB, Os, OsPath, PipeFile
from poop.types.path_ import Path, PathIterator, PurePosixPath, PureWindowsPath
from poop.types.pickle_ import Global, Pickle, Pickler, Unpickler, dumped, loaded
from poop.types.pickletools_ import Pickletools
from poop.types.platform_ import Platform
from poop.types.plistlib_ import UID, Plistlib
from poop.types.plistlib_ import Plistlib as _Plistlib
from poop.types.poplib_ import POP3, POP3_SSL, Poplib
from poop.types.pprint_ import Pprint, PrettyPrinter
from poop.types.program_iterator import ProgramIterator
from poop.types.pwd_ import Pwd, struct_passwd
from poop.types.queue_ import LifoQueue as ThreadLifoQueue
from poop.types.queue_ import PriorityQueue as ThreadPriorityQueue
from poop.types.queue_ import Queue as ThreadQueue
from poop.types.queue_ import QueueModule, SimpleQueue
from poop.types.quitter import quit as quit_
from poop.types.quopri_ import Quopri
from poop.types.random_ import Random, RandomGenerator, SystemRandomGenerator
from poop.types.range import Range
from poop.types.re_ import Re
from poop.types.reprlib_ import Repr, Reprlib
from poop.types.sched_ import Event as SchedEvent
from poop.types.sched_ import Sched, Scheduler
from poop.types.secrets_ import Secrets
from poop.types.select_ import Epoll, Poll, Select
from poop.types.selectors_ import Selectors
from poop.types.sentinel import Sentinel
from poop.types.set import Set
from poop.types.shelve_ import Shelf, Shelve
from poop.types.shlex_ import Shlex
from poop.types.shutil_ import Shutil
from poop.types.signal_ import SignalModule, StructSiginfo
from poop.types.simple_namespace import SimpleNamespace
from poop.types.slice import Slice
from poop.types.smtplib_ import SMTP, SMTP_SSL, Smtplib
from poop.types.socket_ import Socket, SocketObject
from poop.types.socketserver_ import (
    BaseRequestHandler as SocketRequestHandler,
)
from poop.types.socketserver_ import (
    BaseServer,
    DatagramRequestHandler,
    ForkingTCPServer,
    ForkingUDPServer,
    ForkingUnixDatagramServer,
    ForkingUnixStreamServer,
    Socketserver,
    StreamRequestHandler,
    TCPServer,
    ThreadingTCPServer,
    ThreadingUDPServer,
    ThreadingUnixDatagramServer,
    ThreadingUnixStreamServer,
    UDPServer,
    UnixDatagramServer,
    UnixStreamServer,
)
from poop.types.sqlite3_ import Connection, Row
from poop.types.ssl_ import Ssl
from poop.types.stat_ import Stat
from poop.types.statistics_ import LinearRegression, Statistics
from poop.types.string import Str
from poop.types.string_ import String
from poop.types.stringprep_ import Stringprep
from poop.types.struct_ import Struct
from poop.types.subprocess_ import CompletedProcess, Popen, Subprocess
from poop.types.sys_ import Sys
from poop.types.tarfile_ import TarFile, Tarfile, TarInfo
from poop.types.task_group import TaskGroup
from poop.types.tempfile_ import SpooledFile, Tempfile, TemporaryDirectory
from poop.types.template import Template
from poop.types.termios_ import Termios
from poop.types.text_wrapper import TextWrapper
from poop.types.textwrap_ import Textwrap
from poop.types.threading_ import Barrier as ThreadBarrier
from poop.types.threading_ import BoundedSemaphore as ThreadBoundedSemaphore
from poop.types.threading_ import Condition as ThreadCondition
from poop.types.threading_ import Event as ThreadEvent
from poop.types.threading_ import (
    ExceptHookArgs,
    Local,
    RLock,
    SerializeIterator,
    Thread,
    ThreadingModule,
)
from poop.types.threading_ import Lock as ThreadLock
from poop.types.threading_ import Semaphore as ThreadSemaphore
from poop.types.threading_ import Timer as ThreadTimer
from poop.types.time_ import get_clock_info as _get_clock_info
from poop.types.time_ import gmtime as _gmtime
from poop.types.timeit_ import Timeit, Timer
from poop.types.timeout import Timeout
from poop.types.tomllib_ import Tomllib
from poop.types.traceback_ import Traceback
from poop.types.try_ import Try
from poop.types.tty_ import Tty
from poop.types.tuple import Tuple
from poop.types.typing_ import Typing
from poop.types.unicodedata_ import Unicodedata
from poop.types.unittest_ import IsolatedAsyncioTestCase as UnittestAsyncTestCase
from poop.types.unittest_ import TestCase as UnittestTestCase
from poop.types.unittest_ import TestProgram as UnittestTestProgram
from poop.types.unittest_ import TestResult as UnittestTestResult
from poop.types.unittest_ import Unittest
from poop.types.unittest_mock import (
    ANY,
    SENTINEL,
    AsyncMock,
    Call,
    MagicMock,
    Mock,
    NonCallableMagicMock,
    NonCallableMock,
    PropertyMock,
    SentinelObject,
    SpecdFunction,
    ThreadingMock,
)
from poop.types.unittest_patch import MockModule, Patcher, PatchMaker
from poop.types.urllib_ import Parse, Urllib
from poop.types.urllib_openers import OpenerDirector, RequestModule
from poop.types.urllib_request import (
    ErrorModule,
    HTTPResponse,
    Request,
    RequestRate,
    RobotFileParser,
    RobotParserModule,
)
from poop.types.uuid_ import UUID, Uuid
from poop.types.warnings_ import WarningMessage, Warnings, catch_warnings
from poop.types.wave_ import Wave, Wave_read, Wave_write
from poop.types.weakref_ import (
    ReferenceType,
    WeakKeyDictionary,
    WeakMethod,
    Weakref,
    WeakSet,
    WeakValueDictionary,
    finalize,
)
from poop.types.webbrowser_ import BaseBrowser, Webbrowser
from poop.types.with_ import With
from poop.types.xmlrpc_ import Xmlrpc
from poop.types.xmlrpc_client import (
    Binary,
    MultiCall,
    RemoteMethod,
    ServerProxy,
)
from poop.types.xmlrpc_client import ClientModule as XmlrpcClientModule
from poop.types.xmlrpc_client import DateTime as XmlrpcDateTime
from poop.types.xmlrpc_server import (
    DocXMLRPCRequestHandler,
    DocXMLRPCServer,
    SimpleXMLRPCRequestHandler,
    SimpleXMLRPCServer,
)
from poop.types.xmlrpc_server import ServerModule as XmlrpcServerModule
from poop.types.zipfile_ import Path as ZipfilePath
from poop.types.zipfile_ import ZipFile, Zipfile, ZipInfo
from poop.types.zlib_ import Zlib
from poop.types.zoneinfo_ import ZoneInfo
from poop.types.zstd_ import (
    CompressionParameter,
    DecompressionParameter,
    Strategy,
    Zstd,
    ZstdCompressor,
    ZstdDecompressor,
    ZstdDict,
)
from tests._support import REPO_ROOT, SWEPT_PACKAGES, native_http_response

# Each pattern names a construct POOP does not have. `indices` and `index out
# of range` describe subscripting (no_subscript); `operand type(s)` and `not
# supported between instances` describe an operator as a type-level protocol
# rather than a message; `<lambda>` and `positional argument` describe a
# block as a Python function; `word()` is a method spelt as a call.
_FORBIDDEN = {
    "subscripting": re.compile(r"indices|index out of range|out of bounds"),
    "operator-as-protocol": re.compile(
        r"operand type\(s\)|not supported between instances"
    ),
    "a block as a function": re.compile(r"<lambda>|positional argument"),
    "a message as a call": re.compile(r"\b\w+\(\)|\b\w+\.\w+\("),
    "a banned dunder": re.compile(r"__\w+__"),
    # The metaclasses, and the union `type.__or__` builds: words no program
    # can write, which a class-side operator used to answer with.
    "a POOP internal": re.compile(r"_AliasMeta|PoopMeta|PoopExcMeta|typing\.Union"),
    # PEP 479's report on a `StopIteration` inside a generator's own frame:
    # a map's or a filter's, which a program did not write as one. A
    # program's own generator is named `generator` (ADR 264).
    "a generator's internals": re.compile(r"generator raised"),
    # CPython's format-spec reports. Nothing in them is a call, a dunder or an
    # operator, so the six patterns above ran over ~17 leaking sites every time
    # the suite ran and passed. `object of type 'int'` names the type-level
    # protocol POOP rewrites everywhere else, and "format code" / "format
    # specifier" describe a spec the reader wrote inside a template.
    # CPython's *argument* report. Nothing in it is a call, a
    # dunder or an operator either, so about forty receiver/message sites ran
    # under the patterns above and passed.
    "a CPython argument report": re.compile(
        r"is required, not '|argument should be|must be None or|"
        r"expected a \w+-like object|has no len\(\)|bad argument type for built-in|"
        r"requires string as left operand|"
        # Three more of CPython's most common sentences, as bare of calls and
        # dunders as the ones above: an integer argument handed something
        # else, and a conversion the program never asked for.
        r"cannot be interpreted as|cannot convert '|"
        # "Iterable" is the protocol `no_iter` bans; POOP says "a collection".
        r"object is not|\biterable\b|"
        # The message as a bare word, and "arg" — `startswith first arg must
        # be str or a tuple of str` and its `must only contain` twin.
        r"must be str\b|first arg must be|must only contain"
    ),
    "a CPython format report": re.compile(
        r"object of type|Unknown format code|Invalid format specifier|"
        r"Unknown conversion specifier"
    ),
    # CPython naming its own implementation: `Python int too large to convert
    # to C ssize_t`, about a length POOP holds in an `Int`.
    "the C underneath": re.compile(r"\bssize_t\b|\bPython int\b"),
    # CPython's report of a collection changed under a loop: `dictionary
    # changed size during iteration`. POOP's own says `changed while it was
    # being iterated`.
    "a loop the program did not write": re.compile(r"changed size during iteration"),
    # `property 'p' of 'A' object has no setter`: POOP's own sentence says
    # the attribute is computed, as `_NO_SETTER` rewords it.
    "a setter": re.compile(r"\bsetter\b"),
}

# Programs whose failure a reader is meant to understand. Kept as source, not
# as calls into the types, so the assertion covers the whole path — including
# `describe`, which is where the operator translation runs.
_FAILING = [
    '"abc".at(10)',
    '"abc".at("x")',
    "[1, 2].at(9)",
    '[1, 2].at("x")',
    "(1, 2).at(9)",
    'b"ab".at(9)',
    'bytearray(b"ab").at(9)',
    "range(3).at(9)",
    'memoryview(b"ab").at(9)',
    '{"a": 1}.at("b")',
    "[].pop()",
    "[1, 2].pop(9)",
    "[1, 2].index(9)",
    "(1, 2).index(9)",
    "range(5).index(9)",
    'memoryview(b"ab").index(9)',
    'b"ab".ord()',
    '"ab".ord()',
    "[1, 2].remove(9)",
    # `del_attr` was the one member of the getattr-substitute family with no
    # refusal of its own, so CPython named `__dict__` — the dunder
    # `_reject_dunder` will not even let a program spell.
    '"abc".del_attr("zzz")',
    # A method read by *writing* it stayed a native bound method, so asking it
    # anything answered `'function' object has no attribute 'print'` — the
    # value described as exactly the kind of thing a block is, then refusing
    # what every block answers.
    '"abc".upper.nope()',
    "[1].del_attr('append')",
    # `has_next` exists so exhaustion can be *asked* about; it answered
    # `dictionary changed size during iteration`, which `next` reworded.
    'd = {"a": 1}\nit = d.iter()\nit.next()\nd.at_put("b", 2)\nit.has_next()',
    # The `r`-prefixed searches were left on `_faithful`, so the same mistake
    # one letter apart answered in two vocabularies.
    '"abc".rfind(lambda c: c)',
    '"abc".rindex(lambda c: c)',
    # `pow() 3rd argument cannot be 0` names the builtin `no_pow` forbids; the
    # float form answered CPython's *signature* instead of the operation.
    "(2).pow(3, 0)",
    "(2.0).pow(3, 5)",
    # The six removals: `popitem()`, `pop from …` and `bytearray` are exactly
    # what this sweep is for, and three answered a bare repr with no sentence.
    '{"a": 1}.pop("b")',
    "{}.popitem()",
    "{1}.remove(2)",
    "set().pop()",
    "bytearray().pop()",
    'bytearray(b"a").remove(98)',
    '"abc".slice(slice("a", 2))',
    '[1, 2].slice(slice("a", 2))',
    # A constructor call the converter could not take used to fall through to
    # the wrapper class, whose `__init__` CPython then named.
    "list(1, 2)",
    'complex("abc")',
    "complex([1], 2)",
    "(-1).chr()",
    'd = {"a": 1}\nd.do(lambda p: d.at_put("b", 2))',
    'str(b"ab", "utf-8", "strict", 1)',
    # The converters' own codec argument: `bytes(text, …)` reached into
    # `_value` and called `str.encode`, so it was the one encoding in the
    # language `_codec.py` never saw, and answered CPython's advice to import
    # a module POOP forbids.
    'bytes("ab", "rot13")',
    'bytes("é", "ascii")',
    'bytes("ab", 5)',
    'bytearray("ab")',
    'bytearray("ab", "rot13")',
    "memoryview(b'ab', 1)",
    'int("abc")',
    'float("abc")',
    'int("ff", 99)',
    "[].min()",
    "[].max()",
    "[1, 2].zip([1], strict=True).do(lambda p: p.print())",
    '[1, "a"].sorted()',
    '[1, "a"].min()',
    '[1, "a"].max()',
    '("a" + 1)',
    # One message, two syntaxes, and only the template was worded.
    '(2.5).format("d")',
    '(5).format("zzz")',
    '"{0:d}".format(2.5)',
    '[1].format(">6")',
    '"{0:>6}".format([1])',
    # Printf `%`, whose sentences called the template a `format string`.
    '"%d %d" % (1,)',
    '"%d" % (1, 2)',
    '"%(k)s" % {"j": 1}',
    # `unhashable type: 'list'` — no call, no dunder, no operator,
    # and no reason either.
    "[1, 2].hash()",
    '{"a": 1}.keys().hash()',
    'memoryview(bytearray(b"ab")).hash()',
    # CPython put the module in front of a program's class, and the module
    # was the executor's marker: `cannot use '__poop__.A' as a set element`.
    "class A:\n    def __eq__(self, o):\n        return True\n{A()}",
    # A slot whose answer CPython checks was refused by naming the slot:
    # `A.__index__() must return an int, not str`.
    'class A:\n    def __format__(self, spec):\n        return 5\n"{:z}".format(A())',
    'class A:\n    def __index__(self):\n        return "x"\nrange(A())',
    "class A:\n    def __iter__(self):\n        return 5\nlist(A())",
    "class A:\n    def __len__(self):\n        return -1\nA().len()",
    # The digit limit's remedy was a call into a module no program can
    # import: `use sys.set_int_max_str_digits() to increase the limit`.
    "(10 ** 5000).print()",
    # The refusal of an index past the end counted the range with `len`,
    # which fails past a C integer and said so.
    "range(10**30).at(10**31)",
    # `do` reworded a mutation mid-walk and the other walking messages did
    # not.
    "d = {1: 2, 2: 3}\nd.reduce(0, lambda a, k: d.at_put(k + 10, 0))",
    # An assignment to a property offered the setter it lacks.
    "class A:\n    @property\n    def p(self):\n        return 1\na = A()\na.p = 5",
    # A call on a value that is no block was CPython's `object is not
    # callable`.
    "(1)()",
    # `*` was the one operator still worded by CPython.
    '([1, 2] * "a")',
    '("a" * "b")',
    '(b"ab" * 2.5)',
    "xs = [1]\nxs *= 'a'",
    # A spread into a literal named a constructor call the reader
    # never wrote.
    "[*5]",
    "(*5,)",
    "{*5}",
    "{**5}",
    # The assignment leaked the `__dict__` sentence already removed from
    # `set_attr` and `del_attr`.
    '"abc".x = 5',
    "[1, 2].x = 5",
    '(1 + "a")',
    '(1 < "a")',
    "([1] + 1)",
    '(2 ** "a")',
    '(5).divmod("a")',
    "b = lambda x: x\nb(1, 2)",
    # PEP 479 turned this into `generator raised StopIteration` — a report
    # about a generator the program did not write.
    "i = [1].iter()\nlist([1, 2, 3].map(lambda v: i.next()))",
    "i = [1].iter()\nlist([1, 2, 3].filter(lambda v: i.next()))",
    "i = [].iter()\n[1, 2, 3].find(lambda v: i.next())",
    "i = [1].iter()\ni.next()\ni.next()",
    "b = lambda: 1\nb(9)",
    # The two constructs `DEFAULT_NAMESPACE` hands users directly: a non-block
    # was reported by CPython's call machinery, one frame deep.
    # `Str.format` is POOP's documented template surface, and every one of
    # its failures was CPython's: a bare `KeyError: 'a'`, an index error
    # naming the "positional args tuple", and a spec error naming a "format
    # code" for an "object of type". The sweep varies *arguments*, never the
    # receiver's own text, which is why it never saw these.
    '"{a}".format(b=1)',
    '"{}".format()',
    '"{}{}".format(1)',
    '"{:d}".format("a")',
    '"{".format()',
    "Try()",
    "Try(lambda: 1, lambda: 2)",
    "With()",
    "With(lambda: 1, lambda: 2)",
    "Try(5).run()",
    "Try(lambda: 1).except_(Exception, 5)",
    "Try(lambda: 1).else_(5)",
    "Try(lambda: 1).else_()",
    "Try(lambda: 1).else_(lambda n: n).else_(lambda n: n)",
    'KeyError("outer").raise_from(5)',
    'KeyError("outer").raise_from(ValueError)',
    'KeyError("outer").raise_from()',
    'KeyError("outer").raise_from(ValueError("a"), ValueError("b"))',
    "With(5).do(lambda x: x)",
    # A receiver that cannot be entered, and one that can be entered but never
    # exited: CPython names the missing dunder in both.
    "With(lambda: 5).do(lambda x: x)",
    "class C(Object):\n    def __enter__(self):\n        return 1\n"
    "With(lambda: C()).do(lambda x: x)",
    # An asynchronous enter that answers what cannot be awaited: CPython names
    # `__aenter__` and `__await__`.
    "class C(Object):\n    def __aenter__(self):\n        return 1\n"
    "    async def __aexit__(self, kind, error, traceback):\n        pass\n"
    "    async def main(self):\n"
    "        AsyncWith(lambda: self).do(lambda x: Async.sleep(0)).await_()\n"
    "Async.run(C().main())",
    # Awaiting what a synchronous send answered: CPython's sentence names no
    # remedy.
    "class C(Object):\n    def sync(self):\n        return 1\n"
    "    async def main(self):\n        return self.sync().await_()\n"
    "Async.run(C().main())",
]


# Every operator POOP allows, over every pair of receiver kinds. The program
# list above covers operators only where someone thought to add a line, and
# `*` was missing from it — `("a" + 1)` and `([1] + 1)` were there and no `*`
# was, which is how 95 sites in one operator survived every run of this file.
_OPERATORS = ["+", "-", "*", "/", "//", "%", "**", "<", "<=", ">", ">=", "&", "|", "^"]
_OPERANDS = [
    "5",
    "2.5",
    '"ab"',
    "True",
    "[1]",
    "(1,)",
    "{1}",
    '{"a": 1}',
    'b"ab"',
    'bytearray(b"ab")',
    "None",
    "range(2)",
    "1 + 2j",
    "(lambda: 1)",
    # The set-like views carry `|`, `&`, `-` and `^` of their own, in both
    # directions, and were on neither side of any pair here.
    '{"a": 1}.keys()',
    '{"a": 1}.items()',
    '{"a": 1}.values()',
    # A class is a receiver too — a bare builtin name, a mirror, a user
    # class — and every operator on one used to name the metaclass.
    "int",
    "ValueError",
    "Object",
]


@pytest.mark.parametrize("operator", _OPERATORS)
@pytest.mark.parametrize("left", _OPERANDS)
def test_no_operator_answers_a_forbidden_construct(operator: str, left: str) -> None:
    for right in _OPERANDS:
        source = f"({left} {operator} {right})"
        try:
            Interpreter().run_source(source + "\n")
        except PoopError as exc:
            message = str(exc)
            named = [
                construct
                for construct, pattern in _FORBIDDEN.items()
                if pattern.search(message)
            ]
            assert named == [], f"{source!r} answered {message!r}, naming {named}"


# `xs += 5` is its own dunder, so the binary pairs above never reach it — the
# one augmented line in `_FAILING` was `*=`, which is how `+=` on a list kept
# CPython's sentence.
@pytest.mark.parametrize(
    "operator", [op for op in _OPERATORS if op not in ("<", "<=", ">", ">=")]
)
@pytest.mark.parametrize("left", _OPERANDS)
def test_no_augmented_operator_answers_a_forbidden_construct(
    operator: str, left: str
) -> None:
    for right in _OPERANDS:
        source = f"xs = {left}\nxs {operator}= {right}"
        try:
            Interpreter().run_source(source + "\n")
        except PoopError as exc:
            message = str(exc)
            named = [
                construct
                for construct, pattern in _FORBIDDEN.items()
                if pattern.search(message)
            ]
            assert named == [], f"{source!r} answered {message!r}, naming {named}"


def _failure(source: str) -> str:
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(source)
    return str(info.value)


@pytest.mark.parametrize("source", _FAILING)
def test_no_failure_names_a_forbidden_construct(source: str) -> None:
    message = _failure(source)
    named = [
        construct
        for construct, pattern in _FORBIDDEN.items()
        if pattern.search(message)
    ]
    assert named == [], f"{source!r} answered {message!r}, naming {named}"


@pytest.mark.parametrize("source", _FAILING)
def test_every_failure_still_says_something(source: str) -> None:
    """Guards the sweep: an empty message passes every pattern above."""
    message = _failure(source).split(": ", 1)[-1]
    assert len(message.split()) >= 3


@pytest.mark.parametrize("source", _FAILING)
def test_the_reported_class_is_one_a_program_can_spell(source: str) -> None:
    """The class in an uncaught report is the class `except_` matches.

    `MessageNotUnderstood` is POOP's own class, outside `MIRRORS`, and it was
    named in the report for every unknown selector in the language — while the
    handler that caught it was told `AttributeError` and `MessageNotUnderstood`
    itself answered `NameError: name ... is not defined`. One failure under two
    names, the same disagreement already closed for the `Unicode*` family.
    """
    reported = _failure(source).split(":", 1)[0]
    assert reported in MIRRORS, f"{source!r} reported {reported!r}, which is unnamable"


def test_the_sweep_would_catch_a_regression() -> None:
    """The patterns are not vacuous — CPython's own wording trips them."""
    leaked = "TypeError: unsupported operand type(s) for +: 'str' and 'int'"
    assert _FORBIDDEN["operator-as-protocol"].search(leaked)
    assert _FORBIDDEN["subscripting"].search("IndexError: list index out of range")
    assert _FORBIDDEN["a message as a call"].search("list.index(x): x not in list")


# --- the static half: every message POOP *writes* itself ---
#
# The list above is opt-in by program, so a leak survives simply by not being
# on it — which is how three of these accumulated. The POOP-authored half is
# statically checkable: walk the packages for the string literals handed to a
# `mirrors.<Name>` call and run the same patterns over them. That catches a new
# `complex()` the day it is written, without anyone remembering to add a
# program. The same argument `tests/test_mirrored_raises.py` makes for the
# *class* half of the rule.


# A message may legitimately quote the POOP spelling the reader should write,
# and a POOP message shown with its arguments looks like a Python call to the
# patterns above. Listed as fragments, so an exemption says which *phrase* is
# sanctioned rather than blessing a whole message forever.
_EXEMPT: tuple[str, ...] = (
    # And `MultiprocessingModule`'s.
    'as in Multiprocessing.get_context("fork")',
    # And `SignalModule`'s.
    'as in Signal.signal(Signal.SIGTERM, lambda signum, frame: "bye".print())',
    # And `Sys`'s.
    'as in Sys.stderr.write("oops\\n")',
    # And `ThreadingModule`'s.
    "as in Threading.current_thread()",
    'as in Threading.Thread(target=lambda: "hi".print()).start()',
    # And `Mmap`'s.
    'as in Mmap.mmap(Path("data.bin").open("r+b"), 0)',
    # And `Webbrowser`'s.
    'as in Webbrowser.open("https://python.org")',
    # And `Atexit`'s.
    'as in Atexit.register(lambda: "bye".print())',
    # And `QueueModule`'s.
    "as in Queue.Queue()",
    # And `Linecache`'s.
    'as in Linecache.getline("notes.txt", 1)',
    # And `Pickletools`'s.
    "as in Pickletools.dis(Pickle.dumps(xs))",
    # And `Stringprep`'s.
    'as in Stringprep.in_table_c11(" ")',
    # And `Cmd`'s.
    "as in class Shell(Cmd.Cmd)",
    # And `Subprocess`'s.
    'as in Subprocess.run(["ls", "-l"])',
    # And `Os`'s.
    "as in Os.getcwd()",
    'as in Os.path.join("a", "b.txt")',
    'as in Os.environ.at("HOME")',
    # `Platform`\'s.
    "as in Platform.system()",
    # And the openers' and `Http.cookiejar`'s.
    "as in Urllib.request.build_opener(handler)",
    "as in Http.cookiejar.CookieJar()",
    'as in Http.cookiejar.LWPCookieJar("cookies.txt")',
    "as in jar.add_cookie_header(request)",
    # And `Traceback`'s.
    "as in Traceback.format_exc()",
    # And `Warnings`'.
    'as in Warnings.warn("careful")',
    # And `Timeit`'s.
    "as in Timeit.timeit(lambda: 2 ** 10, number=1000)",
    # And `Unittest`'s, and the block its `assertRaises` asks for.
    "as in Unittest.main()",
    "as in Unittest.mock.Mock(return_value=3)",
    'as in Unittest.mock.patch("__main__.fetch")',
    "(ZeroDivisionError, lambda: 1 / 0)",
    "obj.get_attr(...) / obj.at(...)",
    # `Slice` answers a message spelt `indices`; a refusal has to name it.
    "#indices's length",
    # `Math`'s refusal of an instance shows the send it is for.
    "as in Math.sqrt(2)",
    # And `Random`'s.
    "as in Random.randint(1, 6)",
    # And `Statistics`'s.
    "as in Statistics.mean([1, 2, 3])",
    # And `Json`'s.
    "as in Json.dumps([1, 2])",
    # And `Re`'s.
    'as in Re.search("a+", "baa")',
    # `Decimal`'s refusals show the class-side spelling a program writes.
    "as in Decimal.Context(prec=6)",
    # And `Textwrap`'s.
    'as in Textwrap.fill("some text", width=40)',
    # And `String`'s.
    'as in String.capwords("hello world")',
    # And `Heapq`'s.
    "as in Heapq.nsmallest(2, [3, 1, 2])",
    # And `Itertools`'s, both the instance refusal and `islice`'s arity one.
    "as in Itertools.count(1)",
    # And `Async`'s.
    "as in Async.run(obj.main())",
    "write Itertools.islice(xs, 5)",
    # And `Bisect`'s.
    "as in Bisect.bisect([1, 3, 5], 4)",
    # And `Functools`'s.
    "as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])",
    # And `Operator`'s.
    "as in Operator.add(1, 2)",
    # And `Csv`'s.
    'as in Csv.reader(["a,b", "1,2"])',
    # And `Glob`'s.
    'as in Glob.glob("*.txt")',
    # And `Urllib`'s.
    'as in Urllib.parse.quote("a b")',
    # And `Email`'s, and its submodules'.
    "as in Email.message_from_string(text)",
    'as in Email.utils.parseaddr("Ana <ana@example.com>")',
    "as in Email.policy.default.clone(max_line_length=100)",
    # And `ElementTree`'s.
    'as in ElementTree.fromstring("<a/>")',
    # And `Html`'s, and its submodules'.
    "as in class Links(Html.parser.HTMLParser)",
    'as in Html.entities.html5.at("eacute;")',
    # And `Logging`'s.
    'as in Logging.getLogger("app")',
    'as in Logging.handlers.RotatingFileHandler("app.log")',
    'as in Logging.config.dictConfig({"version": 1})',
    'as in Urllib.request.urlopen("https://example.com")',
    "as in Urllib.parse.urlencode(d).encode()",
    "as in Try(...).except_(Urllib.error.HTTPError, lambda e: e.code.print())",
    'as in Urllib.robotparser.RobotFileParser("https://example.com/robots.txt")',
    # And `Argparse`'s, which show how a program gets each of its objects.
    'as in Argparse.ArgumentParser(prog="app")',
    'as in p.add_argument("--name")',
    'as in p.add_argument_group("output")',
    "as in p.add_mutually_exclusive_group()",
    "as in p.add_subparsers()",
    # And `Http`'s.
    'as in Http.client.HTTPConnection("example.com")',
    'as in Http.cookies.SimpleCookie("a=1; b=2")',
    'as in Http.server.HTTPServer(("127.0.0.1", 8000), MyHandler)',
    "as in class Hello(Http.server.BaseHTTPRequestHandler)",
    # And `Time`'s, which shows how a program gets a clock's facts.
    'as in Time.get_clock_info("time")',
    # And `Fnmatch`'s.
    'as in Fnmatch.fnmatch("poop.py", "*.py")',
    # And `Array`'s.
    'as in Array("i", [1, 2])',
    # And `Secrets`'s.
    "as in Secrets.token_hex(16)",
    # And `Struct`'s.
    'as in Struct.pack(">I", 1)',
    # And `File`'s, which shows how a program gets one.
    'as in Path("a.txt").open()',
    # And `Base64`'s.
    'as in Base64.b64encode(b"hi")',
    # And `Hashlib`'s.
    'as in Hashlib.sha256(b"poop")',
    # And `Ssl`'s, and the refusals of the context it answers.
    "as in Ssl.create_default_context()",
    "as in Ssl.SSLContext(Ssl.PROTOCOL_TLS_CLIENT)",
    'as in context.load_verify_locations("ca.pem")',
    'certfile="cert.pem")',
    # And `Hmac`'s.
    'as in Hmac.new(b"key", b"msg", "sha256")',
    # And `Uuid`'s.
    "as in Uuid.uuid4()",
    # And `Zlib`'s, and the refusals of the two objects it answers.
    'as in Zlib.compress(b"data")',
    "as in Zlib.compressobj()",
    "as in Zlib.decompressobj()",
    # And `Dataclasses`'.
    "as in Dataclasses.asdict(point)",
    # And `Gzip`'s,.
    'as in Gzip.compress(b"data")',
    # And `Tomllib`'s.
    "as in Tomllib.loads('a = 1')",
    # And `Sqlite3`'s, and the refusals of the objects it answers.
    'as in Sqlite3.connect(":memory:")',
    "as in conn.cursor()",
    'as in conn.blobopen("t", "data", 1)',
    # And `Colorsys`'s.
    "as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)",
    # And `Calendar`'s.
    "as in Calendar.isleap(2028)",
    # And `Unicodedata`'s.
    'as in Unicodedata.name("é")',
    # And `Difflib`'s.
    'as in Difflib.get_close_matches("appel", ["apple", "ape"])',
    # And `Html`'s, `Shlex`'s, `Graphlib`'s and `Pprint`'s.
    'as in Html.escape("<b>")',
    "as in Shlex.split(\"cp 'my file' dest\")",
    'as in Graphlib.TopologicalSorter({"b": ["a"]})',
    "as in Pprint.pprint(data, width=40)",
    # And `Wave`'s.
    'as in Wave.open("tone.wav")',
    # And `Contextlib`'s.
    "as in Contextlib.suppress(KeyError)",
    # And `Configparser`'s.
    "as in Configparser.ConfigParser()",
    # And `Tarfile`'s.
    'as in Tarfile.open("a.tar.gz")',
    # And `Zipfile`'s.
    'as in Zipfile.ZipFile("a.zip")',
    # And `Shutil`'s.
    'as in Shutil.copy("a.txt", "b.txt")',
    # And `Tempfile`'s.
    "as in Tempfile.TemporaryFile()",
    # And `Lzma`'s.
    'as in Lzma.compress(b"data")',
    # And `Bz2`'s.
    'as in Bz2.compress(b"data")',
    # And `Mimetypes`'s.
    'as in Mimetypes.guess_type("page.html")',
    # And `Binascii`'s.
    'as in Binascii.hexlify(b"hi")',
    # And `Contextvars`'s.
    'as in Contextvars.ContextVar("user")',
    # And `Token`'s.
    'as in user.set("ana")',
    # And `Copy`'s.
    "as in Copy.deepcopy(xs)",
    # And `Poplib`'s.
    'as in Poplib.POP3("mail.example.com")',
    # And `Smtplib`'s.
    'as in Smtplib.SMTP("mail.example.com")',
    # And `Imaplib`'s.
    'as in Imaplib.IMAP4("mail.example.com")',
    # And `Ftplib`'s.
    'as in Ftplib.FTP("ftp.example.com")',
    # And `Socketserver`'s.
    "as in class Echo(Socketserver.StreamRequestHandler)",
    # And `Socketserver`'s servers'.
    'as in Socketserver.TCPServer(("127.0.0.1", 9000), MyHandler)',
    # And `Getpass`'s.
    "as in Getpass.getuser()",
    # And `Mailbox`'s.
    'as in Mailbox.mbox("inbox")',
    # And `Xmlrpc`'s.
    'as in Xmlrpc.client.ServerProxy("http://localhost:8000")',
    "as in Concurrent.futures.ThreadPoolExecutor()",
    "from Multiprocessing.get_context('fork')",
    # And `Errno`'s.
    "as in Errno.ENOENT",
    # And `Zstd`'s.
    'as in Zstd.compress(b"data")',
    # And `Xmlrpc.server`'s.
    'as in Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 8000))',
    # And `Ipaddress`'s.
    'as in Ipaddress.ip_address("192.0.2.1")',
    # And `Stat`'s.
    'as in Stat.filemode(Path("a.txt").stat().st_mode)',
    # And `Shelve`'s.
    'as in Shelve.open("cache")',
    # And `Pickle`'s.
    "as in Pickle.dumps(xs)",
    # And `Codecs`'s.
    'as in Codecs.encode("olá", "utf-8")',
    # And `Gettext`'s.
    'as in Gettext.translation("app", "locale")',
    # And `Locale`'s.
    'as in Locale.setlocale(Locale.LC_ALL, "")',
    # And `Dbm`'s.
    'as in Dbm.open("cache", "c")',
    # And `Plistlib`'s.
    "as in Plistlib.loads(data)",
    # And `Reprlib`'s.
    "as in Reprlib.repr(xs)",
    # And `Netrc`'s.
    'as in Netrc.netrc().authenticators("example.com")',
    # And `Quopri`'s.
    'as in Quopri.encodestring(b"a=b")',
    # And `Keyword`'s.
    'as in Keyword.iskeyword("class")',
    # And `Filecmp`'s.
    'as in Filecmp.cmp("a.txt", "b.txt")',
    # And `Io`'s.
    "as in Io.StringIO()",
    # And `Cmath`'s.
    "as in Cmath.sqrt(-1)",
    # And `Sched`'s.
    "as in Sched.scheduler()",
)


def _mirror_messages() -> list[tuple[pathlib.Path, int, str]]:
    """Every string literal handed to a `mirrors.<Name>` call, with its site."""
    found: list[tuple[pathlib.Path, int, str]] = []
    for package in SWEPT_PACKAGES:
        for path in sorted(package.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call) or not _is_mirror(node.func):
                    continue
                for arg in node.args:
                    text = _literal_text(arg)
                    if text:
                        found.append((path, node.lineno, text))
    return found


def _is_mirror(func: ast.expr) -> bool:
    return (
        isinstance(func, ast.Attribute)
        and isinstance(func.value, ast.Name)
        and func.value.id == "mirrors"
    )


def _literal_text(node: ast.expr) -> str:
    """The literal parts of `node` — an f-string's placeholders are unknown."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(
            part.value
            for part in node.values
            if isinstance(part, ast.Constant) and isinstance(part.value, str)
        )
    return ""


def test_the_static_sweep_finds_the_messages() -> None:
    """A walker that stopped matching would report a clean run."""
    assert len(_mirror_messages()) > 30


@pytest.mark.parametrize(
    ("path", "lineno", "message"),
    _mirror_messages(),
    ids=lambda arg: f"{arg.name}" if isinstance(arg, pathlib.Path) else str(arg)[:40],
)
def test_no_poop_authored_message_names_a_forbidden_construct(
    path: pathlib.Path, lineno: int, message: str
) -> None:
    if any(fragment in message for fragment in _EXEMPT):
        return
    named = [
        construct
        for construct, pattern in _FORBIDDEN.items()
        if pattern.search(message)
    ]
    assert named == [], (
        f"{path.relative_to(REPO_ROOT)}:{lineno} composes {message!r}, naming {named}"
    )


# --- the mechanical half: every message, sent wrong ---
#
# `_FAILING` above is opt-in *by program*, which its own docstring calls the
# weak half ("a leak survives simply by not being on it"). Items 3, 5, 6, 7 and
# 8 of the backlog were each found by writing one more program by hand. This
# sweeps instead: every public message on every wrapper, called with
# wrong-typed arguments, checked with the same patterns. It found 47 distinct
# leaks across 114 receiver/message sites the day it was written, and it keeps
# finding the next one without anyone remembering to add a program.
#
# "Every wrapper" was a promise the sample list did not keep: it held the
# seventeen values a program *writes*, and none of the ones a program only
# *receives* — a view, an iterator, a lazy `map`, a caught error. Fifteen
# receivers and some 560 messages went unswept until the list was checked
# against `poop/types` itself (`test_every_wrapper_has_a_sweep_sample`); all
# fifteen were clean the day they were added, which is the point of checking.

_SAMPLES: dict[str, object] = {}


@pytest.fixture(scope="module", autouse=True)
def _close_the_sample_archive() -> Iterator[None]:
    """Close the sample `ZipFile` once the sweep is done.

    Left open, it is closed by `ZipFile.__del__` at interpreter exit, after
    the codecs it writes with are gone, and the run ends on an ignored
    `AttributeError`.
    """
    yield
    archive = _SAMPLES.get("ZipFile")
    if isinstance(archive, ZipFile):
        archive._native.close()


def _receivers() -> dict[str, object]:
    """One live value per wrapper, built the way a program would."""
    if _SAMPLES:
        return _SAMPLES

    mapping = Dict()
    mapping.at_put(Str("a"), Int(1))
    xs = List(Int(1), Int(2))
    _SAMPLES.update(
        {
            "int": Int(5),
            "the calls of a mock": Mock().mock_calls,
            "generator": Generator._of(value for value in (Int(1), Int(2))),
            "float": Float(2.5),
            "complex": Complex(complex(1, 2)),
            "bool": true,
            "str": Str("abc"),
            "bytes": Bytes(b"ab"),
            "bytearray": ByteArray(bytearray(b"ab")),
            "list": xs,
            "tuple": Tuple(Int(1), Int(2)),
            "dict": mapping,
            "set": Set(Int(1)),
            "frozenset": FrozenSet(Int(1)),
            "frozendict": FrozenDict._wrapping({Str("a"): Int(1)}),
            "range": Range(Int(0), Int(3)),
            "slice": Slice(Int(0), Int(2)),
            "sentinel": Sentinel(Str("M")),
            "none": none,
            "ellipsis": ellipsis,
            # Only a call exits, and the sweep sends messages.
            "quitter": quit_,
            # Two views, since `hash` and `readonly` answer differently over
            # bytes that can change.
            "memoryview": MemoryView(memoryview(b"ab")),
            "memoryview(bytearray)": MemoryView(memoryview(bytearray(b"ab"))),
            "mappingproxy": MappingProxy(mapping),
            "dict_keys": mapping.keys(),
            "dict_values": mapping.values(),
            "dict_items": mapping.items(),
            # One iterator of each kind the language hands out. They are
            # stateful, but a wrong-typed argument never advances one.
            "list_iterator": xs.iter(),
            "collection_iterator": WeakSet().iter(),
            "tuple_iterator": Tuple(Int(1)).iter(),
            "str_iterator": Str("ab").iter(),
            "bytes_iterator": Bytes(b"ab").iter(),
            "bytearray_iterator": ByteArray(bytearray(b"ab")).iter(),
            "memory_iterator": MemoryView(memoryview(b"ab")).iter(),
            "set_iterator": Set(Int(1)).iter(),
            "frozenset_iterator": FrozenSet(Int(1)).iter(),
            "range_iterator": Range(Int(0), Int(3)).iter(),
            "dict_keyiterator": mapping.iter(),
            "dict_valueiterator": mapping.values().iter(),
            "dict_itemiterator": mapping.items().iter(),
            "dict_reversekeyiterator": mapping.reversed(),
            "dict_reversevalueiterator": mapping.values().reversed(),
            "dict_reverseitemiterator": mapping.items().reversed(),
            "iterator": ProgramIterator(iter([Int(1)])),
            "enumerate": xs.enumerate(),
            "zip": xs.zip(xs),
            "map": xs.map(lambda x: x),
            "filter": xs.filter(lambda x: x),
            "block": Block(lambda x: x),
            "bound block": BoundBlock(
                MethodType(Functools.cache(Block(lambda x: x)), Int(1))
            ),
            "error": Error(mirrors.ValueError("boom")),
            "coroutine": _closed_coroutine(),
            # Not entered: entering needs a running event loop.
            "Timeout": Timeout._of(1.0),
            # What `Async` answers that a program builds outside a loop.
            "Lock": Lock(),
            "Event": Event(),
            "Condition": Condition(),
            "Semaphore": Semaphore(),
            "BoundedSemaphore": BoundedSemaphore(),
            "Barrier": Barrier(Int(2)),
            "Queue": Queue(),
            "LifoQueue": LifoQueue(),
            "PriorityQueue": PriorityQueue(),
            # What `Queue` builds: `queue`'s, which wait as Python's do, so
            # each holds more than the sweep's `get(True)` takes.
            "queue.Queue": _stocked(ThreadQueue()),
            "queue.LifoQueue": _stocked(ThreadLifoQueue()),
            "queue.PriorityQueue": _stocked(ThreadPriorityQueue()),
            "SimpleQueue": _stocked(SimpleQueue()),
            # What `Threading` builds. None is started, and each is built so
            # the sweep's arguments find nothing to wait for: the event is
            # set, the semaphores hold more than the sweep takes, and the
            # barrier lets one party through.
            "Thread": Thread(),
            "threading.Timer": ThreadTimer(Int(5), Block(lambda: none)),
            "RLock": RLock(),
            "threading.Semaphore": ThreadSemaphore(Int(100)),
            "threading.BoundedSemaphore": ThreadBoundedSemaphore(Int(100)),
            "threading.Event": _set_event(),
            "threading.Barrier": ThreadBarrier(Int(1)),
            "local": Local(),
            "ExceptHookArgs": ExceptHookArgs._caught(mirrors.ValueError("boom"), none),
            "serialize_iterator": SerializeIterator(xs),
            # What `Multiprocessing` builds that answers at once: a process
            # not yet started, and the locks a second acquire
            # does not wait on.
            "multiprocessing.Process": MultiprocessingModule.Process(),
            "ForkProcess": MultiprocessingModule.get_context(Str("fork")).Process(),
            "SpawnProcess": MultiprocessingModule.get_context(Str("spawn")).Process(),
            "ForkServerProcess": MultiprocessingModule.get_context(
                Str("forkserver")
            ).Process(),
            "multiprocessing.RLock": ProcessRLock(),
            "multiprocessing.Semaphore": ProcessSemaphore(Int(100)),
            "multiprocessing.BoundedSemaphore": ProcessBoundedSemaphore(Int(100)),
            "multiprocessing.Event": _set_process_event(),
            "multiprocessing.Barrier": ProcessBarrier(Int(1)),
            # `Signal`'s enums' members, and what `sigwaitinfo` answers.
            "Signals": SignalModule.SIGUSR1,
            "Handlers": SignalModule.SIG_DFL,
            "Sigmasks": SignalModule.SIG_BLOCK,
            "struct_siginfo": StructSiginfo(List(*(Int(n) for n in range(7)))),
            # What `Concurrent.futures` answers.
            # Resolved, so `result` and `exception` answer rather than wait.
            "concurrent.Future": _resolved_future(),
            "DoneAndNotDoneFutures": DoneAndNotDoneFutures(Set(), Set()),
            "concurrent.as_completed": AsCompleted._of(iter(())),
            "Executor.map": Map._of([], None),
            "singledispatchmethod": SingleDispatchMethod(lambda _self, x: x),
            # What `Weakref` builds, over a set the sweep keeps alive.
            "ReferenceType": ReferenceType(_KEPT),
            "WeakMethod": WeakMethod(_KEPT.len),
            "WeakKeyDictionary": WeakKeyDictionary(),
            "WeakValueDictionary": WeakValueDictionary(),
            "WeakSet": _KEPT,
            "finalize": finalize(_KEPT, lambda: none),
            # `Socket`'s enums' members.
            "AddressFamily": Socket.AF_INET,
            "SocketKind": Socket.SOCK_STREAM,
            "MsgFlag": Socket.MSG_PEEK,
            "AddressInfo": Socket.AI_PASSIVE,
            # What `Mmap` builds: memory no file backs.
            "mmap": mmap(Int(-1), Int(4)),
            "as_completed": _AsCompleted._of(iter(())),
            "Date": Date(Int(2026), Int(12), Int(7)),
            "Time": Time(Int(9), Int(30)),
            "DateTime": DateTime(Int(2026), Int(12), Int(7), Int(9), Int(30)),
            "TimeDelta": TimeDelta(days=Int(1)),
            "TimeZone": TimeZone(TimeDelta(hours=Int(-3)), Str("BRT")),
            "Decimal": Decimal(Str("1.5")),
            "Context": Context(),
            "SignalDict": Context().traps,
            "Fraction": Fraction(Int(3), Int(4)),
            "NormalDist": NormalDist(Int(0), Int(1)),
            "LinearRegression": LinearRegression(Float(2.0), Float(0.0)),
            # What `Re` answers: a compiled pattern, a match, and the
            # iterator `finditer` hands out.
            "Pattern": Re.compile(Str("(a)(?P<b>b)?")),
            "Match": Re.search(Str("(a)(?P<b>b)?"), Str("xab")),
            "callable_iterator": Re.finditer(Str("a"), Str("aa")),
            # What `Heapq.merge` answers.
            "merge": Merge(iter(())),
            # What `Zlib.compressobj` and `Zlib.decompressobj` answer.
            "Compress": Zlib.compressobj(),
            "Decompress": Zlib.decompressobj(),
            # What `Calendar` holds and answers: its calendar classes, the
            # iterators they hand out, and its two enums' members.
            "Calendar": BaseCalendar(),
            "TextCalendar": TextCalendar(),
            "HTMLCalendar": HTMLCalendar(),
            "iterweekdays": BaseCalendar().iterweekdays(),
            "itermonthdays": BaseCalendar().itermonthdays(Int(2026), Int(2)),
            "itermonthdays2": BaseCalendar().itermonthdays2(Int(2026), Int(2)),
            "itermonthdays3": BaseCalendar().itermonthdays3(Int(2026), Int(2)),
            "itermonthdays4": BaseCalendar().itermonthdays4(Int(2026), Int(2)),
            "Day": Day.MONDAY,
            "Month": Month.JANUARY,
            # What `Unicodedata` holds and answers.
            "UCD": Unicodedata.ucd_3_2_0,
            "GraphemeBreakIterator": Unicodedata.iter_graphemes(Str("ab")),
            "Segment": Unicodedata.iter_graphemes(Str("ab")).next(),
            # What `Difflib` holds and answers.
            "SequenceMatcher": Difflib.SequenceMatcher(),
            "Differ": Difflib.Differ(),
            "HtmlDiff": Difflib.HtmlDiff(),
            "difflib.Match": Difflib.Match(Int(0), Int(0), Int(0)),
            "ndiff": Difflib.ndiff(List(), List()),
            "restore": Difflib.restore(List(), Int(1)),
            "unified_diff": Difflib.unified_diff(List(), List()),
            "context_diff": Difflib.context_diff(List(), List()),
            "diff_bytes": Difflib.diff_bytes(Difflib.unified_diff, List(), List()),
            "compare": Difflib.Differ().compare(List(), List()),
            "get_grouped_opcodes": Difflib.SequenceMatcher().get_grouped_opcodes(),
            "TextWrapper": TextWrapper(),
            "Template": Template(Str("$who")),
            "Formatter": Formatter(),
            # What `Graphlib` answers: a sorter and the walk `static_order`
            # hands out; and `Pprint`'s printer.
            "TopologicalSorter": TopologicalSorter(),
            "static_order": TopologicalSorter().static_order(),
            "PrettyPrinter": PrettyPrinter(),
            # What `Sched` answers: a scheduler and the events it queues.
            "scheduler": Scheduler(),
            # What a program subclasses from `Cmd`.
            "Cmd": Cmd(),
            # What `Subprocess.run` answers.
            "CompletedProcess": CompletedProcess(List(Str("true")), Int(0)),
            # The openers' machinery, and `Http.cookiejar`'s.
            "Cookie": _cookie(),
            "CookieJar": CookieJar(),
            "FileCookieJar": FileCookieJar(),
            "CookiePolicy": CookiePolicy(),
            "DefaultCookiePolicy": DefaultCookiePolicy(),
            "OpenerDirector": OpenerDirector(),
            **{f"Urllib.{kind.__name__}": kind() for kind in _HANDLERS},
            # What `Unittest.main(exit=False)` answers, and its result.
            "TestResult": UnittestTestResult(unittest.TestResult()),
            "SubTest": UnittestTestCase().subTest(),
            "TestProgram": UnittestTestProgram(
                UnittestTestResult(unittest.TestResult())
            ),
            # What `Timeit` answers: a timer.
            "Timer": Timer(Block(lambda: none)),
            "Sched.Event": SchedEvent(
                Int(1), Int(1), Int(0), Block(lambda: none), Tuple(), Dict()
            ),
            # Every iterator `Itertools` answers, and the two it hands out
            # inside its answers.
            **_itertools_samples(),
            "Enum": _member(Enum, "Color", "RED GREEN", "RED"),
            "IntEnum": _member(IntEnum, "Prio", "LOW HIGH", "HIGH"),
            "StrEnum": _member(StrEnum, "Mode", "READ", "READ"),
            "Flag": _member(Flag, "Perm", "R W", "R"),
            "IntFlag": _member(IntFlag, "Bits", "A B", "B"),
            "EnumCheck": EnumCheck.UNIQUE,
            "FlagBoundary": FlagBoundary.KEEP,
            "partial": Functools.partial(Block(lambda x: x)),
            "PlaceholderType": Functools.Placeholder,
            "KeyWrapper": Functools.cmp_to_key(Block(lambda a, b: Int(0)))(Int(1)),
            "lru_cache_wrapper": Functools.cache(Block(lambda x: x)),
            "CacheInfo": Functools.cache(Block(lambda x: x)).cache_info(),
            "singledispatch": Functools.singledispatch(Block(lambda x: x)),
            "attrgetter": Operator.attrgetter(Str("real")),
            "itemgetter": Operator.itemgetter(Int(0)),
            "methodcaller": Operator.methodcaller(Str("upper")),
            # What `Csv` builds and answers.
            "Dialect": Csv.get_dialect(Str("excel")),
            "excel": Csv.excel(),
            "excel_tab": Csv.excel_tab(),
            "unix_dialect": Csv.unix_dialect(),
            "Sniffer": Csv.Sniffer(),
            "reader": Csv.reader(List(Str("a,b"))),
            "DictReader": Csv.DictReader(List(Str("a"), Str("1"))),
            "writer": Csv.writer(_Sink()),
            "DictWriter": Csv.DictWriter(_Sink(), List(Str("a"))),
            "Counter": Counter(Str("abca")),
            "deque": Deque(xs, Int(5)),
            "deque_iterator": Deque(xs).iter(),
            "defaultdict": DefaultDict(List, mapping),
            "OrderedDict": OrderedDict(mapping),
            "ChainMap": ChainMap(mapping, Dict()),
            "ZoneInfo": ZoneInfo(Str("UTC")),
            "namedtuple": namedtuple(Str("Point"), Str("x y"))(Int(1), Int(2)),
            # A real file in a directory of its own: the sweep sends `unlink`,
            # `rename` and `chmod` to it, and runs from that directory, so a
            # relative target the wrong arguments name lands there too.
            "Path": _sample_file(),
            "PurePosixPath": PurePosixPath(Str("a/b.txt")),
            "PureWindowsPath": PureWindowsPath(Str("C:/a/b.txt")),
            "File": File._of(io.StringIO("a\n"), binary=False),
            "path_iterator": PathIterator(iter(())),
            "glob_iterator": GlobIterator(iter(())),
            "Message": Email.message_from_string(Str("Subject: a\n\nb")),
            "EmailMessage": _sample_email(),
            "MIMEPart": MessageModule.MIMEPart(),
            "message_iterator": _sample_email().walk(),
            "EmailPolicy": PolicyModule.default,
            "Compat32": PolicyModule.compat32,
            "Parser": ParserModule.Parser(),
            "HeaderParser": ParserModule.HeaderParser(),
            "BytesParser": ParserModule.BytesParser(),
            "BytesHeaderParser": ParserModule.BytesHeaderParser(),
            "Element": _sample_element(),
            "element_iterator": _sample_element().iter(),
            "Element.iterfind": _sample_element().iterfind(Str("b")),
            "ElementTree.parse": ElementTree.parse(
                File._of(io.StringIO("<a><b/></a>"), binary=False)
            ),
            "XMLPullParser": ElementTree.XMLPullParser(),
            "IterParseIterator": ElementTree.iterparse(
                File._of(io.StringIO("<a><b/></a>"), binary=False)
            ),
            "struct_time": _gmtime(Int(0)),
            "ClockInfo": _get_clock_info(Str("time")),
            "stat_result": _sample_file().stat(),
            "PathInfo": _sample_file().info,
            # What `Argparse` hands out. `parse_args` and `error` end the
            # program on a usage error, so the parser never raises on parsing:
            # `exit_on_error` is off.
            "ArgumentParser": _sample_parser(),
            "Action": _sample_parser().add_argument(Str("--x")),
            "Action (built)": Action(List(Str("--x")), Str("x")),
            "ArgumentGroup": _sample_parser().add_argument_group(Str("g")),
            "MutuallyExclusiveGroup": _sample_parser().add_mutually_exclusive_group(),
            "SubParsersAction": _sample_parser().add_subparsers(),
            "Namespace": Namespace(x=Int(1)),
            "ParseResult": Parse.urlparse(Str("https://u:p@x.org:8/a;b?c=1#d")),
            "SplitResult": Parse.urlsplit(Str("https://u:p@x.org:8/a?c=1#d")),
            "DefragResult": Parse.urldefrag(Str("https://x.org/a#d")),
            "ParseResultBytes": Parse.urlparse(Bytes(b"https://x.org/a")),
            "SplitResultBytes": Parse.urlsplit(Bytes(b"https://x.org/a")),
            "DefragResultBytes": Parse.urldefrag(Bytes(b"https://x.org/a#d")),
            "HTTPStatus": HTTPStatus.NOT_FOUND,
            "HTTPMethod": HTTPMethod.GET,
            # What `Logging` hands out. The logger is one of its own, so the
            # handlers the sweep adds to it reach no other test.
            "Logger": Logger(Str("sweep")),
            "LoggerAdapter": LoggerAdapter(Logger(Str("sweep"))),
            "Handler": Handler(),
            "StreamHandler": StreamHandler(),
            "FileHandler": FileHandler(Str(str(_SWEEP_DIR / "sweep.log"))),
            "NullHandler": NullHandler(),
            "BaseRotatingHandler": BaseRotatingHandler(_sweep_log("base"), Str("a")),
            "RotatingFileHandler": RotatingFileHandler(_sweep_log("size")),
            "TimedRotatingFileHandler": TimedRotatingFileHandler(_sweep_log("time")),
            "WatchedFileHandler": WatchedFileHandler(_sweep_log("watched")),
            # Port 9 of this machine, where nothing listens.
            "SocketHandler": SocketHandler(Str("127.0.0.1"), Int(9)),
            "DatagramHandler": DatagramHandler(Str("127.0.0.1"), Int(9)),
            "SysLogHandler": SysLogHandler(Tuple(Str("127.0.0.1"), Int(9))),
            "SMTPHandler": SMTPHandler(
                Tuple(Str("127.0.0.1"), Int(9)),
                Str("a@x.org"),
                List(Str("b@x.org")),
                Str("hi"),
            ),
            "HTTPHandler": HTTPHandler(Str("127.0.0.1:9"), Str("/")),
            "BufferingHandler": BufferingHandler(Int(2)),
            "MemoryHandler": MemoryHandler(Int(2)),
            "QueueHandler": QueueHandler(ThreadQueue()),
            "QueueListener": QueueListener(_stocked(ThreadQueue())),
            "logging.Formatter": LogFormatter(),
            "Filter": Filter(),
            "LogRecord": LogRecord(
                Str("sweep"), Int(20), Str("sweep.py"), Int(1), Str("hi"), none, none
            ),
            # A response read off memory, and one from a `data:` URL: the
            # sweep never reaches the network.
            "HTTPResponse": HTTPResponse._of(native_http_response()),
            "addinfourl": RequestModule.urlopen(Str("data:,a")),
            "HTTPMessage": HTTPResponse._of(native_http_response()).headers,
            "Request": Request(Str("http://x.org/a")),
            "RobotFileParser": RobotFileParser(),
            "HTMLParser": HTMLParser(),
            "RequestRate": RequestRate(Int(1), Int(2)),
            # A connection is built without reaching the network: it
            # connects on its first request.
            "HTTPConnection": HTTPConnection(Str("127.0.0.1")),
            "HTTPSConnection": HTTPSConnection(Str("127.0.0.1")),
            "SimpleCookie": SimpleCookie(Str("a=1")),
            "BaseCookie": BaseCookie(Str("a=1")),
            "Morsel": SimpleCookie(Str("a=1")).at(Str("a")),
            # Built but never bound: the sweep opens no port.
            "HTTPServer": HTTPServer(
                Tuple(Str("127.0.0.1"), Int(0)), BaseHTTPRequestHandler, False
            ),
            "TCPServer": TCPServer(
                Tuple(Str("127.0.0.1"), Int(0)), SocketRequestHandler, False
            ),
            "ThreadingTCPServer": ThreadingTCPServer(
                Tuple(Str("127.0.0.1"), Int(0)), SocketRequestHandler, False
            ),
            "UDPServer": UDPServer(
                Tuple(Str("127.0.0.1"), Int(0)), SocketRequestHandler, False
            ),
            "ThreadingUDPServer": ThreadingUDPServer(
                Tuple(Str("127.0.0.1"), Int(0)), SocketRequestHandler, False
            ),
            "UnixStreamServer": UnixStreamServer(
                Str(str(_SWEEP_DIR / "s1")), SocketRequestHandler, False
            ),
            "UnixDatagramServer": UnixDatagramServer(
                Str(str(_SWEEP_DIR / "s2")), SocketRequestHandler, False
            ),
            "ThreadingUnixStreamServer": ThreadingUnixStreamServer(
                Str(str(_SWEEP_DIR / "s3")), SocketRequestHandler, False
            ),
            "ThreadingUnixDatagramServer": ThreadingUnixDatagramServer(
                Str(str(_SWEEP_DIR / "s4")), SocketRequestHandler, False
            ),
            "ForkingTCPServer": ForkingTCPServer(
                Tuple(Str("127.0.0.1"), Int(0)), SocketRequestHandler, False
            ),
            "ForkingUDPServer": ForkingUDPServer(
                Tuple(Str("127.0.0.1"), Int(0)), SocketRequestHandler, False
            ),
            "ForkingUnixStreamServer": ForkingUnixStreamServer(
                Str(str(_SWEEP_DIR / "s5")), SocketRequestHandler, False
            ),
            "ForkingUnixDatagramServer": ForkingUnixDatagramServer(
                Str(str(_SWEEP_DIR / "s6")), SocketRequestHandler, False
            ),
            "ThreadingHTTPServer": ThreadingHTTPServer(
                Tuple(Str("127.0.0.1"), Int(0)), BaseHTTPRequestHandler, False
            ),
            # Never activated, so the certificate is never read.
            "HTTPSServer": HTTPSServer(
                Tuple(Str("127.0.0.1"), Int(0)),
                BaseHTTPRequestHandler,
                False,
                certfile=Str("cert.pem"),
            ),
            "ThreadingHTTPSServer": ThreadingHTTPSServer(
                Tuple(Str("127.0.0.1"), Int(0)),
                BaseHTTPRequestHandler,
                False,
                certfile=Str("cert.pem"),
            ),
            # What `Ssl` answers, and its enums' members.
            "SSLContext": Ssl.create_default_context(),
            "SSLMethod": Ssl.PROTOCOL_TLS_CLIENT,
            "VerifyMode": Ssl.CERT_REQUIRED,
            "TLSVersion": Ssl.TLSVersion.TLSv1_2,
            "Purpose": Ssl.Purpose.SERVER_AUTH,
            # What `Mailbox` opens, one mailbox of each format, and the
            # messages each answers.
            **_mailbox_samples(),
            # What `Hashlib` answers: a fixed-size hash, a SHAKE, and the
            # two BLAKE2 classes.
            "HASH": Hashlib.sha256(Bytes(b"a")),
            "HASHXOF": Hashlib.shake_128(Bytes(b"a")),
            "blake2b": Hashlib.blake2b(Bytes(b"a")),
            "blake2s": Hashlib.blake2s(Bytes(b"a")),
            # What `Hmac` answers.
            "HMAC": Hmac.new(Bytes(b"k"), Bytes(b"a"), Str("sha256")),
            # What `Uuid` answers, and its enum's members.
            "UUID": UUID(Str("12345678-1234-5678-1234-567812345678")),
            "SafeUUID": Uuid.SafeUUID.safe,
            # What `Sqlite3` answers, over a database in memory.
            **_sqlite3_samples(),
            # A compiled format, and the iterator `iter_unpack` hands out.
            "Struct": Struct(Str("<H")),
            "unpack_iterator": Struct(Str("<H")).iter_unpack(Bytes(b"\x01\x00")),
            # An array, and the iterator `iter` hands out.
            "array": Array(Str("i"), List(Int(1), Int(2))),
            "arrayiterator": Array(Str("i"), List(Int(1))).iter(),
            # `Bz2`'s streaming compressor and decompressor.
            "BZ2Compressor": BZ2Compressor(),
            "BZ2Decompressor": BZ2Decompressor(),
            # And `Lzma`'s.
            "LZMACompressor": LZMACompressor(),
            "LZMADecompressor": LZMADecompressor(),
            # What `Tempfile.TemporaryDirectory` answers, removed when the
            # sweep's process ends.
            "TemporaryDirectory": TemporaryDirectory(),
            "SpooledFile": SpooledFile._of(
                cast("Any", tempfile.SpooledTemporaryFile()),  # noqa: SIM115 — in memory
                binary=True,
            ),
            # What `Zipfile` answers, over an archive in memory.
            "ZipFile": _sample_zip(),
            "Zipfile.Path": ZipfilePath(_sample_zip(), Str("a.txt")),
            "ZipInfo": ZipInfo(Str("a.txt")),
            # What `Random.Random` and `Random.SystemRandom` answer.
            "Random.Random": RandomGenerator(Int(7)),
            "Random.SystemRandom": SystemRandomGenerator(),
            # What `Tarfile` answers, over an archive in memory.
            "TarFile": _sample_tar(),
            "TarInfo": TarInfo(Str("a.txt")),
            # What `Configparser` answers.
            "ConfigParser": _sample_config(),
            "RawConfigParser": RawConfigParser(),
            "SectionProxy": _sample_config().at(Str("a")),
            "Interpolation": Interpolation(),
            "BasicInterpolation": BasicInterpolation(),
            "ExtendedInterpolation": ExtendedInterpolation(),
            # What `Contextlib` answers.
            "ExitStack": ExitStack(),
            "AsyncExitStack": AsyncExitStack(),
            "suppress": suppress(),
            "closing": closing(Str("a")),
            "nullcontext": nullcontext(),
            "chdir": chdir(Str(".")),
            "redirect_stdout": redirect_stdout(_sample_text_file()),
            "redirect_stderr": redirect_stderr(_sample_text_file()),
            "GeneratorContextManager": GeneratorContextManager._of(
                Generator._of(value for value in (Int(1),))
            ),
            "AsyncGeneratorContextManager": AsyncGeneratorContextManager._of(
                _one_value()
            ),
            "aclosing": aclosing(AsyncExitStack()),
            # What `Async.TaskGroup()` builds, never entered.
            "TaskGroup": TaskGroup(),
            # What `Io` answers.
            "StringIO": StringIO(Str("a\nb")),
            "BytesIO": BytesIO(Bytes(b"ab")),
            # What `Filecmp.dircmp` answers.
            "dircmp": dircmp(Str("."), Str(".")),
            # What `Netrc.netrc` answers, over a file the sweep writes.
            "netrc": _sample_netrc(),
            # What `Reprlib.Repr` answers.
            "Repr": Repr(),
            # What `Plistlib` answers.
            "UID": UID(Int(1)),
            "PlistFormat": _Plistlib.FMT_XML,
            # What `Dbm.open` answers, over a file the sweep makes.
            "Database": _sample_database(),
            # What `Gettext.translation` answers when no catalog is found.
            "NullTranslations": NullTranslations(),
            # And what it answers over a catalog, here an empty one.
            "GNUTranslations": GNUTranslations(
                File._of(
                    io.BytesIO(struct.pack("<7I", 0x950412DE, 0, 0, 28, 28, 0, 0)),
                    binary=True,
                )
            ),
            # What `Codecs` answers.
            "CodecInfo": CodecInfo._of(codecs.lookup("utf-8")),
            "IncrementalEncoder": IncrementalEncoder._of("utf-8", "strict"),
            "IncrementalDecoder": IncrementalDecoder._of("utf-8", "strict"),
            # What `Pickle` answers, over a file in memory.
            "Pickler": Pickler(File._of(io.BytesIO(), binary=True)),
            "Unpickler": Unpickler(File._of(io.BytesIO(), binary=True)),
            "global": Global._of("os", "getcwd"),
            # What `Os.stat`, `Os.scandir` and `Os.walk` answer, over this
            # suite's own directory.
            "struct_result": STRUCTS["stat_result"]._of(os.stat(_HERE)),  # noqa: PTH116 — the native `os.stat` answers
            "DirEntry": DirEntry._of(next(os.scandir(_HERE))),
            "scandir": Scandir._of(os.scandir(_HERE)),
            "walk": walked("walk", Str(str(_HERE))),
            # What `Pool.imap` answers, over values already in hand.
            "IMapIterator": IMapIterator(iter([Int(1), Int(2)])),
            # What a program builds from `Json` to encode and decode.
            "JSONEncoder": Json.JSONEncoder(),
            "JSONDecoder": Json.JSONDecoder(),
            # A program's context variable, the token its `set` answers, and a
            # context of its own, so the sweep's `set` and `run` leave the
            # process's context alone.
            "ContextVar": ContextVar(Str("sweep")),
            "Token": ContextVar(Str("sweep")).set(Int(1)),
            "contextvars Context": VarContext(),
            # XML-RPC's own values, which `Xmlrpc.client` builds and answers.
            "xmlrpc Binary": Binary(Bytes(b"ab")),
            "xmlrpc DateTime": XmlrpcDateTime(Str("20260101T10:00:00")),
            # `Zstd`'s streaming compressor and decompressor, a dictionary
            # and what `get_frame_info` answers.
            "ZstdCompressor": ZstdCompressor(),
            "ZstdDecompressor": ZstdDecompressor(),
            "ZstdDict": ZstdDict(Bytes(b"0123456789abcdef"), is_raw=True),
            "FrameInfo": Zstd.get_frame_info(Zstd.compress(Bytes(b"x"))),
            "CompressionParameter": CompressionParameter.window_log,
            "DecompressionParameter": DecompressionParameter.window_log_max,
            "Strategy": Strategy.fast,
            # What `Ipaddress` answers.
            "IPv4Address": IPv4Address(Str("192.0.2.1")),
            "IPv6Address": IPv6Address(Str("2001:db8::1")),
            "IPv4Network": IPv4Network(Str("192.0.2.0/30")),
            "IPv6Network": IPv6Network(Str("2001:db8::/126")),
            "IPv4Interface": IPv4Interface(Str("192.0.2.5/24")),
            "IPv6Interface": IPv6Interface(Str("2001:db8::1/64")),
            "AddressIterator": IPv4Network(Str("192.0.2.0/30")).hosts(),
            # A `Warnings` manager, and what it records.
            "catch_warnings": catch_warnings(),
            "WarningMessage": WarningMessage(
                UserWarning("sweep"), UserWarning, "prog.py", 1, None
            ),
            # Over no file at all, which `Fileinput` reads as standard input.
            "FileInput": FileInput(List().iter()),
            "SimpleNamespace": SimpleNamespace(a=Int(1)),
            # What `Pwd` and `Grp` answer.
            "struct_passwd": struct_passwd(Str("abcdefg")),
            "struct_group": struct_group(List(Str("g"), Str("x"), Int(1), List())),
            # A selector watching nothing, and its map.
            "SelectSelector": Selectors.SelectSelector(),
            "SelectorMapping": Selectors.SelectSelector().get_map(),
            "SelectorKey": Selectors.SelectorKey(Int(0), Int(0), Int(1), none),
            # What `Shelve.open` answers, here over a `dict` in memory.
            # What `Wave.open` answers, over files in memory.
            "Wave_read": Wave_read(File._of(io.BytesIO(_sample_wav()), binary=True)),
            "Wave_write": Wave_write(File._of(io.BytesIO(), binary=True)),
            "Shelf": Shelf._of(
                shelve.Shelf({}, serializer=dumped, deserializer=loaded)
            ),
        }
    )
    return _SAMPLES


def _sweep_log(name: str) -> Str:
    return Str(str(_SWEEP_DIR / f"{name}.log"))


def _stocked[Q: ThreadQueue | SimpleQueue](sample: Q) -> Q:
    """`sample` holding more items than the sweep's sends take."""
    for n in range(50):
        sample.put(Int(n))
    return sample


def _set_process_event() -> ProcessEvent:
    """A set `Multiprocessing.Event`, whose `wait` answers at once."""
    event = ProcessEvent()
    event.set()
    return event


def _set_event() -> ThreadEvent:
    event = ThreadEvent()
    event.set()
    return event


def _sample_wav() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as w:
        w.setparams((1, 1, 8000, 0, "NONE", "not compressed"))
        w.writeframes(b"ab")
    return buffer.getvalue()


def _sample_database() -> Database:
    import dbm.dumb  # noqa: PLC0415 — only here

    # `dbm.dumb` holds no connection open, so the sweep leaves none behind.
    path = pathlib.Path(tempfile.mkdtemp()) / "sweep"
    return Database._of(dbm.dumb.open(str(path), "n"))


def _sample_zip() -> ZipFile:
    archive = object.__new__(ZipFile)
    archive._native = zipfile.ZipFile(io.BytesIO(), "w")
    # Named, since a `Zipfile.Path` prints the name of its archive.
    archive._native.filename = "a.zip"
    archive._native.writestr("a.txt", "a")
    return archive


def _sample_tar() -> TarFile:
    return TarFile._of(tarfile.open(fileobj=io.BytesIO(), mode="w"))


def _sample_text_file() -> File:
    return File._of(io.StringIO(), binary=False)


def _sample_netrc() -> netrc:
    path = pathlib.Path(tempfile.mkdtemp()) / "creds"
    path.write_text("machine a login b password c\n", encoding="utf-8")
    return netrc(Str(str(path)))


def _sample_config() -> ConfigParser:
    config = ConfigParser()
    config.read_string(Str("[a]\nk = v\nn = 1\n"))
    return config


def _sample_element() -> object:
    return ElementTree.fromstring(Str('<a k="v">t<b/></a>'))


def _sample_email() -> EmailMessage:
    message = EmailMessage()
    message.at_put(Str("Subject"), Str("a"))
    message.set_content(Str("b"))
    return message


def _sample_parser() -> ArgumentParser:
    return ArgumentParser(exit_on_error=false)


def _member(base: type, name: str, members: str, which: str) -> object:
    """A member of an enum built from `base` through the functional API."""
    return cast("Any", base)(Str(name), Str(members)).at(Str(which))


_SWEEP_DIR = pathlib.Path(tempfile.mkdtemp(prefix="poop-sweep-"))
_HERE = pathlib.Path(__file__).parent


def _sample_file() -> Path:
    native = _SWEEP_DIR / "sample.txt"
    native.write_text("a\n", encoding="utf-8")
    return Path(Str(str(native)))


def _mailbox_samples() -> dict[str, object]:
    def at(name: str) -> Str:
        return Str(str(_SWEEP_DIR / name))

    box = Mbox(at("mbox"))
    box.add(Str("Subject: a\n\nb\n"))
    text = Str("Subject: a\n\nb\n")
    return {
        "mbox": box,
        "Maildir": Maildir(at("maildir")),
        "MH": MH(at("mh")),
        "MMDF": MMDF(at("mmdf")),
        "mailbox_iterator": box.iterkeys(),
        "mailbox.Message": MailboxMessage(text),
        "MaildirMessage": MaildirMessage(text),
        "mboxMessage": MboxMessage(text),
        "MHMessage": MHMessage(text),
        "MMDFMessage": MMDFMessage(text),
    }


def _itertools_samples() -> dict[str, object]:
    xs = List(Int(1), Int(2))
    block = Block(lambda x: x)
    pair = Block(lambda a, b: a)
    grouper = Itertools.groupby(xs).next().at(Int(1))
    return {
        "accumulate": Itertools.accumulate(xs),
        "batched": Itertools.batched(xs, Int(1)),
        "chain": Itertools.chain(xs),
        "combinations": Itertools.combinations(xs, Int(1)),
        "combinations_with_replacement": Itertools.combinations_with_replacement(
            xs, Int(1)
        ),
        "compress": Itertools.compress(xs, xs),
        # Over nothing, or the consuming messages the sweep sends would walk
        # it forever; `count` cannot be made finite, see `_UNSAMPLED`.
        "cycle": Itertools.cycle(List()),
        "dropwhile": Itertools.dropwhile(block, xs),
        "filterfalse": Itertools.filterfalse(block, xs),
        "groupby": Itertools.groupby(xs),
        "grouper": grouper,
        "islice": Itertools.islice(xs, Int(1)),
        "pairwise": Itertools.pairwise(xs),
        "permutations": Itertools.permutations(xs),
        "product": Itertools.product(xs),
        "repeat": Itertools.repeat(Int(1), Int(1)),
        "starmap": Itertools.starmap(pair, List(Tuple(Int(1), Int(2)))),
        "takewhile": Itertools.takewhile(block, xs),
        "tee": Itertools.tee(xs).at(Int(0)),
        "zip_longest": Itertools.zip_longest(xs),
    }


def _sqlite3_samples() -> dict[str, object]:
    conn: Connection = Sqlite3.connect(Str(":memory:"))
    conn.execute(Str("CREATE TABLE t (data BLOB)"))
    conn.execute(Str("INSERT INTO t VALUES (x'0102')"))
    conn.row_factory = Row
    row = conn.execute(Str("SELECT * FROM t")).fetchone()
    conn.row_factory = None
    return {
        "Connection": conn,
        "Cursor": conn.execute(Str("SELECT * FROM t")),
        "Row": row,
        "Blob": conn.blobopen(Str("t"), Str("data"), Int(1)),
        "dump_iterator": conn.iterdump(),
    }


class _Sink:
    """What a `Csv` writer writes to: anything that answers `write`."""

    def write(self, line: object) -> object:
        return line


async def _nothing() -> None:
    pass


async def _one_value() -> AsyncIterator[object]:
    """An async generator never started, which CPython collects without a warning."""
    yield Int(1)


def _closed_coroutine() -> Coroutine:
    """A coroutine the sweep can hold without one ever being awaited.

    Closed at once: CPython warns about a coroutine collected unawaited, and a
    closed one is finished, not forgotten.
    """
    raw = _nothing()
    raw.close()
    return Coroutine._of(raw)


# The wrappers a program never holds a value of, and so the sweep cannot
# sample: `Try`, `With` and `AsyncWith` run the blocks they are built from, and
# their refusals are pinned in `test_try_.py`, `test_with_.py` and
# `test_async_with.py`; the exception mirrors are classes a program raises or
# catches, met at runtime only as the `Error` that *is* sampled. `Async`,
# `Math`, `Random`, `Statistics`, `Json`, `Re`, `Textwrap`, `String`,
# `Heapq`, `Bisect`, `Glob`, `Fnmatch`, `Secrets`, `Base64`, `Hashlib`, `Uuid`, `Functools`, `Sqlite3`, `Colorsys`, `Calendar`,
# `Unicodedata`, `Difflib`, `Urllib` and its four modules, `Http` and its three have no
# instances at all: their messages are read off the class, and their
# refusals are pinned in `test_async.py`, `test_math.py`, `test_random.py`,
# `test_statistics.py`, `test_json.py`, `test_re.py`, `test_textwrap.py`,
# `test_string_module.py`, `test_heapq.py`, `test_bisect.py`, `test_glob.py`, `test_fnmatch.py`,
# `test_secrets.py`, `test_base64.py`, `test_hashlib.py`, `test_uuid.py`, `test_functools.py`, `test_sqlite3.py`,
# `test_colorsys.py`, `test_calendar.py`, `test_unicodedata.py` and
# `test_difflib.py`. An `auto` lives only in a class body, where `enum`
# replaces it with the member's value as it is assigned; its refusals are
# pinned in `test_enum.py`, with those of `member`, `nonmember` and `verify`. `Itertools` has no instances either, and
# `Itertools.count` never ends, so every consuming message the sweep sends it
# would walk forever; both are pinned in `test_itertools.py`. `Dataclasses`
# has no instances, and a `Field` is answered only by `Dataclasses.fields`;
# both are pinned in `test_dataclasses.py`. A `Future` and a `Task` are built
# only inside a running event loop; their refusals are pinned in
# `test_async_tasks.py`.
# A request handler is built only by a server, one per request, and so is the
# socket a `Socketserver` handler is handed; their refusals are pinned in
# `test_http_server.py` and `test_socketserver.py`. A mail or file session reaches a
# server as it is built or connected, so it is sampled only against a scripted
# one; its refusals are pinned in
# `test_poplib.py`, `test_smtplib.py`, `test_imaplib.py` and `test_ftplib.py`.
# An XML-RPC proxy, its methods and a multicall reach a server, and an XML-RPC
# server listens as it is built; all are pinned in `test_xmlrpc.py`.
_UNSAMPLED: frozenset[type] = frozenset(
    {
        # Every step of an async generator answers a coroutine, which the
        # sweep would leave unawaited; `test_async_generator.py` pins its
        # refusals.
        AsyncGenerator,
        # `asyncio`'s streams and servers exist only over a live connection,
        # and their reads answer coroutines the sweep would leave unawaited;
        # `test_async_streams.py` pins their refusals.
        Server,
        StreamReader,
        StreamWriter,
        # A `Process` runs a program as it is made, and `Async.subprocess`
        # has no instances; `test_async_subprocess.py` pins their refusals.
        Process,
        AsyncSubprocess,
        ThreadingModule,
        SignalModule,
        MultiprocessingModule,
        # `Sys.exit` ends the sweep and `Sys.stdin` waits on standard input;
        # `test_sys.py` pins its messages.
        Sys,
        # A context holds its `Process` class, which the sweep would call
        # as a message and CPython's arity sentence names by its
        # initializer's class; `test_multiprocessing.py` pins the contexts.
        ForkContext,
        SpawnContext,
        ForkServerContext,
        # A lock or condition the sweep's `acquire` holds, as `Threading`'s
        # below; and the queues and pipe ends, whose `get`, `recv` and
        # `join` wait for a value no one sends. `test_multiprocessing.py`
        # pins their refusals.
        ProcessLock,
        ProcessCondition,
        ProcessQueue,
        ProcessJoinableQueue,
        ProcessSimpleQueue,
        ProcessConnection,
        # A pool forks its workers for a call, and a result waits for one;
        # `test_multiprocessing_pool.py` pins their refusals.
        Pool,
        AsyncResult,
        ApplyResult,
        MapResult,
        # Shared C values are built by the module's messages, and a wrapper's
        # `acquire(True, True)` would wait out its timeout;
        # `test_multiprocessing_shared.py` pins their refusals.
        RawValue,
        RawArray,
        RawText,
        RawBytes,
        Synchronized,
        SynchronizedArray,
        SynchronizedString,
        # A manager forks a server, and each proxy sends its messages there;
        # `test_multiprocessing_manager.py` pins their refusals.
        SyncManager,
        Cell,
        BaseProxy,
        ListProxy,
        SetProxy,
        DictProxy,
        ArrayProxy,
        ValueProxy,
        NamespaceProxy,
        AcquirerProxy,
        ConditionProxy,
        EventProxy,
        BarrierProxy,
        AutoProxy,
        # The sweep's `acquire` holds each, and its `acquire(True, True)`
        # and `wait(3)` would then wait out their timeouts;
        # `test_threading.py` pins their refusals.
        ThreadLock,
        ThreadCondition,
        Mmap,
        # The sweep's `"zz"` would be handed to the user's browser;
        # `test_webbrowser.py` pins their refusals with a fake one.
        Webbrowser,
        BaseBrowser,
        Atexit,
        QueueModule,
        Linecache,
        Pickletools,
        Stringprep,
        RequestModule,
        ErrorModule,
        RobotParserModule,
        Urllib,
        Parse,
        Http,
        ClientModule,
        CookiesModule,
        ServerModule,
        BaseHTTPRequestHandler,
        SimpleHTTPRequestHandler,
        Html,
        Shlex,
        Graphlib,
        Sched,
        Pprint,
        Tomllib,
        Gzip,
        Future,
        Task,
        Csv,
        Zlib,
        Sqlite3,
        Secrets,
        Try,
        With,
        AsyncWith,
        Async,
        Math,
        Random,
        Statistics,
        Json,
        Re,
        Textwrap,
        String,
        Heapq,
        auto,
        member,
        nonmember,
        verify,
        Itertools,
        Count,
        Bisect,
        ElementTree,
        Email,
        MessageModule,
        ParserModule,
        PolicyModule,
        UtilsModule,
        ErrorsModule,
        Glob,
        Base64,
        Hashlib,
        Hmac,
        Uuid,
        Fnmatch,
        # `Argparse` has no instances, and the classes a program passes it by
        # name have none either.
        Argparse,
        BooleanOptionalAction,
        HelpFormatter,
        RawDescriptionHelpFormatter,
        RawTextHelpFormatter,
        ArgumentDefaultsHelpFormatter,
        MetavarTypeHelpFormatter,
        Logging,
        HtmlParserModule,
        EntitiesModule,
        HandlersModule,
        ConfigModule,
        Dataclasses,
        Field,
        Operator,
        Functools,
        Colorsys,
        Calendar,
        Unicodedata,
        Difflib,
        Cmath,
        Contextvars,
        Copy,
        Binascii,
        Mimetypes,
        Bz2,
        Lzma,
        Tempfile,
        Shutil,
        Zipfile,
        Tarfile,
        Configparser,
        Contextlib,
        Shelve,
        Mailbox,
        Poplib,
        POP3,
        POP3_SSL,
        Smtplib,
        SMTP,
        SMTP_SSL,
        Imaplib,
        IMAP4,
        IMAP4_SSL,
        IMAP4_stream,
        Ftplib,
        FTP,
        FTP_TLS,
        Socketserver,
        SocketRequestHandler,
        StreamRequestHandler,
        DatagramRequestHandler,
        # A socket is built on the network; `test_socket.py` pins its refusals.
        Socket,
        SocketObject,
        # `select` waits on descriptors; `test_select.py` pins its refusals.
        Select,
        Poll,
        Epoll,
        # Classes with no instances, whose functions their own tests pin.
        Fileinput,
        Grp,
        Pwd,
        Selectors,
        Termios,
        Tty,
        # A class with no instances, whose functions `test_weakref.py` pins.
        Weakref,
        # A class with no instances, whose functions `test_abc.py` pins; its
        # `ABC` is a base, sampled through a program's subclass there.
        Abc,
        ABC,
        # A class with no instances, whose functions `test_typing.py` pins.
        Typing,
        # An executor starts threads or forks children; `test_concurrent.py`
        # pins its refusals and its classes'.
        Concurrent,
        FuturesModule,
        Executor,
        ThreadPoolExecutor,
        ProcessPoolExecutor,
        # A server that is never built: `BaseServer` refuses construction.
        BaseServer,
        Getpass,
        Xmlrpc,
        Platform,
        Subprocess,
        # A `Popen` starts a program as it is built; `test_subprocess.py`
        # pins its refusals.
        Popen,
        Os,
        OsPath,
        # What `Os.popen` answers runs a command as it is built;
        # `test_os.py` pins its refusals.
        PipeFile,
        # The sweep's `"zz"` would be written to the process's environment;
        # `test_os.py` pins its refusals.
        Environ,
        EnvironB,
        CmdModule,
        Traceback,
        Warnings,
        Timeit,
        Unittest,
        # A mock answers whatever it is sent, and no refusal of its own;
        # `test_unittest_mock.py` pins the ones it has.
        MockModule,
        type(ANY),
        AsyncMock,
        Call,
        MagicMock,
        Mock,
        NonCallableMagicMock,
        NonCallableMock,
        PropertyMock,
        SentinelObject,
        type(SENTINEL),
        SpecdFunction,
        ThreadingMock,
        # A patch writes on what it is sent, and nothing puts it back here.
        PatchMaker,
        Patcher,
        UnittestAsyncTestCase,
        UnittestTestCase,
        Ipaddress,
        Errno,
        Zstd,
        CookiejarModule,
        # The sweep's `"zz"` would be a file they write; `test_http_cookiejar.py`
        # pins their refusals.
        LWPCookieJar,
        MozillaCookieJar,
        XmlrpcClientModule,
        XmlrpcServerModule,
        ServerProxy,
        RemoteMethod,
        MultiCall,
        SimpleXMLRPCRequestHandler,
        DocXMLRPCRequestHandler,
        SimpleXMLRPCServer,
        DocXMLRPCServer,
        Stat,
        Pickle,
        Codecs,
        Gettext,
        Locale,
        Dbm,
        Plistlib,
        Reprlib,
        Netrc,
        Quopri,
        Keyword,
        Filecmp,
        Io,
        Wave,
        Ssl,
    }
)


def _wrapper_classes() -> dict[type, str]:
    """Every public wrapper class defined under `poop.types`, by first name.

    A wrapper is a `PoopMeta` class a program can hold a value of: not an
    alias (those carry `_converter` and are the bare builtin *names*), not a
    mirror (`PoopExcMeta`), not a private mixin. `__module__` is cloaked to
    `builtins` on every wrapper, so the walk reads the modules' namespaces
    rather than asking a class where it came from.
    """
    found: dict[type, str] = {}
    for module in pkgutil.iter_modules(poop.types.__path__):
        namespace = vars(importlib.import_module(f"poop.types.{module.name}"))
        for name, cls in namespace.items():
            if (
                inspect.isclass(cls)
                and isinstance(cls, PoopMeta)
                and not isinstance(cls, PoopExcMeta)
                and issubclass(cls, Object)
                and not name.startswith("_")
                and "_converter" not in cls.__dict__
            ):
                found.setdefault(cls, f"{module.name}.{name}")
    return found


_HANDLERS = (
    RequestModule.HTTPPasswordMgr,
    RequestModule.HTTPPasswordMgrWithDefaultRealm,
    RequestModule.HTTPPasswordMgrWithPriorAuth,
    RequestModule.BaseHandler,
    RequestModule.HTTPErrorProcessor,
    RequestModule.HTTPDefaultErrorHandler,
    RequestModule.HTTPRedirectHandler,
    RequestModule.HTTPCookieProcessor,
    RequestModule.ProxyHandler,
    RequestModule.AbstractBasicAuthHandler,
    RequestModule.HTTPBasicAuthHandler,
    RequestModule.ProxyBasicAuthHandler,
    RequestModule.AbstractDigestAuthHandler,
    RequestModule.HTTPDigestAuthHandler,
    RequestModule.ProxyDigestAuthHandler,
    RequestModule.HTTPHandler,
    RequestModule.HTTPSHandler,
    RequestModule.FileHandler,
    RequestModule.FTPHandler,
    RequestModule.CacheFTPHandler,
    RequestModule.DataHandler,
    RequestModule.UnknownHandler,
)


def _cookie() -> Cookie:
    no, name = false, Str("a")
    return Cookie(
        *(Int(0), name, Str("1"), none, no, name, no, no, Str("/"), no, no),
        *(none, no, none, none, Dict()),
    )


# Alive for the whole sweep, so the `Weakref` samples have an object.
_KEPT = WeakSet()


def _resolved_future() -> ConcurrentFuture:
    future = ConcurrentFuture()
    future.set_result(Int(1))
    return future


def test_every_wrapper_has_a_sweep_sample() -> None:
    """The sample list is checked against `poop/types`, not maintained by eye."""
    sampled = tuple(type(value) for value in _receivers().values())
    unsampled = sorted(
        label
        for cls, label in _wrapper_classes().items()
        if cls not in _UNSAMPLED and not any(issubclass(s, cls) for s in sampled)
    )
    assert unsampled == [], f"no sweep sample for {unsampled}"
    # The exemptions are real classes, not stale names.
    assert all(cls in _wrapper_classes() for cls in _UNSAMPLED)
    assert all(type(cls) is PoopExcMeta for cls in MIRRORS.values())


def _wrong_arguments() -> list[object]:
    return [Str("zz"), Int(3), List(Int(1)), Block(lambda x: x), true, none, Dict()]


# CPython's wrong-arity report is the one shape deliberately left to it:
# `_cloak`'s docstring says so, and it only renames the callee. Everything
# else is POOP's to word.
#
# The shape is exempt; the name inside it is not. CPython names the class that
# *defines* the method, so the callee must be one CPython would name: the
# class itself for a class receiver; for an instance, the class it answers to
# `class_()`, `object` for a message `Object` defines, or the wrapper a
# program's subclass extends.
# The oracle reads those off the receiver, independently of how
# `_MethodBlock` chooses — skipping the name is how `[1].map(1, 2)` blamed
# `object.map()` and `int.hash(1)` a bare `hash()` while this sweep passed.
_ARITY = re.compile(
    r"(takes|missing|got) .*(positional argument|argument)|"
    r"takes no arguments|"
    r"expected \d+ arguments"
)

# Messages that must not be *sent* by the sweep: they block, exit, or mutate
# the shared sample in a way later cases would read. `print` is sent, with
# stdout redirected: listing it here hid `end must be None or a string, not
# int` on the most-sent message in the language. `serve_forever` serves until
# another thread shuts the server down; its refusals are pinned in
# `test_http_server.py`.
_UNSENDABLE = frozenset(
    {"input", "does_not_understand", "while_true", "while_false", "serve_forever"}
)

_CALLEE = re.compile(r"^(?:(?P<cls>[\w.]+)\.)?(?P<name>\w+)\(\) ")


def _callees_cpython_would_name(receiver: object, name: str) -> set[str]:
    """The classes an arity sentence for `receiver.name(...)` may name."""
    if isinstance(receiver, type):
        return {receiver.__name__}
    # The class the receiver says it is, not its type's name: a caught error
    # is cloaked as `object` and answers `class_()` with its exception's class,
    # and reading the type let `object.message()` pass for a `ValueError`.
    names = {receiver.class_().__name__}
    if name in vars(Object):
        names.add("object")
    # Only for a program's subclass, whose own type is no wrapper: for a
    # wrapper, the nearest wrapper is itself, and a caught error's is `Error`,
    # cloaked as `object` — the very name this oracle must refuse it.
    if type(receiver).__module__ != "builtins":
        wrapper = next(
            (
                cls
                for cls in type(receiver).__mro__
                if isinstance(cls, PoopMeta) and cls.__module__ == "builtins"
            ),
            None,
        )
        if wrapper is not None:
            names.add(wrapper.__name__)
    return names


def _misnamed(receiver: object, name: str, text: str) -> str | None:
    """The class an arity sentence names, when CPython would not name it."""
    found = _CALLEE.match(text)
    if found is None:
        return None
    held = next(
        (vars(k)[name] for k in type(receiver).__mro__ if name in vars(k)), None
    )
    if isinstance(held, property):
        # An attribute that holds a class or another class's message, which
        # `EmailPolicy.message_factory` and `Formatter.converter` are: CPython
        # names what it holds.
        return None
    named = found["cls"] or "(no class)"
    return None if named in _callees_cpython_would_name(receiver, name) else named


def _sweep_failures() -> list[tuple[str, str, str]]:
    """(receiver, message, text) for every leak the wrong-argument sweep finds."""
    # A class is a receiver too — `A.format(5)` and `A.del_attr(...)` answered
    # CPython where the instance side answered POOP — but only here: the
    # samples are shared with sweeps that read instance-side descriptors.
    receivers = {**_receivers(), "class": Int}
    # `ZoneInfo.reset_tzpath` takes one of the wrong arguments, an empty
    # collection, which would leave the tests after this one with no zones.
    zones = Tuple(*(Str(path) for path in zoneinfo.TZPATH))
    try:
        with contextlib.chdir(_SWEEP_DIR):
            return _sweep(receivers)
    finally:
        ZoneInfo.reset_tzpath(zones)


def _sweep(receivers: dict[str, object]) -> list[tuple[str, str, str]]:
    found: dict[tuple[str, str], tuple[str, str, str]] = {}
    for label, receiver in receivers.items():
        for name in sorted(dir(receiver)):
            if not is_message(name) or name in _UNSENDABLE:
                continue
            try:
                message = getattr(receiver, name, None)
            except ValueError:  # `sentinel`, of a process that has not started
                continue
            if not callable(message):
                continue
            for bad in _wrong_arguments():
                # Six as well: over-supplying is the one arity failure no
                # sentinel default catches, so every message reaches CPython.
                for args in ((bad,), (bad, bad), (bad,) * 6):
                    try:
                        with contextlib.redirect_stdout(io.StringIO()):
                            # A message that takes the argument answers a
                            # coroutine, closed so it does not warn unawaited.
                            discard(message(*args))
                    except BaseException as exc:  # noqa: BLE001
                        leak = _leak(receiver, name, poop_message(exc))
                        if leak is not None:
                            found.setdefault((label, name), (label, name, leak))
    return sorted(found.values())


def _leak(receiver: object, name: str, text: str) -> str | None:
    """What a failure's text gets wrong, or None when it is POOP's to answer."""
    if _ARITY.search(text):
        wrong = _misnamed(receiver, name, text)
        return None if wrong is None else f"names {wrong}: {text}"
    if any(f in text for f in _EXEMPT):
        return None
    if any(pattern.search(text) for pattern in _FORBIDDEN.values()):
        return text
    return None


def test_no_message_leaks_pythons_wording_when_sent_wrong() -> None:
    leaks = _sweep_failures()
    assert leaks == [], "\n".join(
        f"{label}.{name} -> {text!r}" for label, name, text in leaks
    )


def test_the_sweep_actually_sends_messages() -> None:
    """A sweep that stopped reaching the wrappers would report a clean run."""
    sendable = sum(
        1
        for receiver in _receivers().values()
        for name in dir(receiver)
        if is_message(name) and name not in _UNSENDABLE
    )
    # Over a thousand since the receivers a program only *receives* joined;
    # the 500 the first list cleared would not notice losing them again.
    assert sendable > 1000
