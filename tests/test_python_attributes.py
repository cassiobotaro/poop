"""What Python reads as an attribute, POOP reads as an attribute.

`doc/adr/0114-a-python-attribute-is-an-attribute.md`: a data attribute or a
property of the Python object a POOP type mirrors is an attribute of the POOP
type (a `property`, or a plain value on the class), and a Python method is a
message. The sweep compares each type with a
native instance of what it mirrors, so a field added as a message, or a method
added as a property, fails here whichever side it is written on.
"""

import argparse
import array
import calendar
import collections
import csv
import dataclasses
import datetime
import decimal
import difflib
import email.message
import email.parser
import email.policy
import enum
import fractions
import hashlib
import html.parser
import http
import http.client
import http.cookiejar
import http.cookies
import http.server
import inspect
import io
import logging
import logging.handlers
import pathlib
import queue
import re
import sqlite3
import statistics
import string
import struct
import textwrap
import time
import unicodedata
import urllib.parse
import urllib.request
import urllib.robotparser
import uuid
import xml.etree.ElementTree as ET
import zoneinfo
from types import FunctionType

import pytest

from poop import Interpreter
from poop.errors import ExecutionError
from poop.types._descriptor import message
from poop.types.argparse_ import Action, ArgumentGroup, ArgumentParser
from poop.types.array_ import Array
from poop.types.boolean import Boolean
from poop.types.calendar_ import BaseCalendar, HTMLCalendar, TextCalendar
from poop.types.chain_map import ChainMap
from poop.types.complex import Complex
from poop.types.counter import Counter
from poop.types.csv_dialect import Dialect, Sniffer, excel
from poop.types.csv_rows import DictReader, DictWriter, Reader, Writer
from poop.types.dataclasses_ import Field
from poop.types.datetime_ import Date, DateTime, Time, TimeDelta
from poop.types.decimal_ import Decimal
from poop.types.decimal_context import Context
from poop.types.default_dict import DefaultDict
from poop.types.deque import Deque
from poop.types.dict_items import DictItems
from poop.types.dict_keys import DictKeys
from poop.types.dict_values import DictValues
from poop.types.difflib_ import Differ, HtmlDiff, SequenceMatcher
from poop.types.difflib_ import Match as DiffMatch
from poop.types.elementtree_ import Element, Tree
from poop.types.email_ import (
    BytesParser,
    Compat32,
    EmailMessage,
    EmailPolicy,
    Message,
    MIMEPart,
    Parser,
)
from poop.types.enum_ import Enum
from poop.types.file import File
from poop.types.float import Float
from poop.types.fraction import Fraction
from poop.types.hashlib_ import HASH, HASHXOF, blake2b, blake2s
from poop.types.html_parser import HTMLParser
from poop.types.http_client import HTTPConnection
from poop.types.http_cookiejar import (
    CookieJar,
    DefaultCookiePolicy,
    LWPCookieJar,
    MozillaCookieJar,
)
from poop.types.http_cookies import BaseCookie, Morsel
from poop.types.http_server import HTTPServer
from poop.types.http_status import HTTPMethod, HTTPStatus
from poop.types.int import Int
from poop.types.logging_ import (
    FileHandler,
    Filter,
    Handler,
    Logger,
    LogRecord,
    StreamHandler,
)
from poop.types.logging_ import Formatter as LogFormatter
from poop.types.logging_handlers import (
    BaseRotatingHandler,
    BufferingHandler,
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
from poop.types.memory_view import MemoryView
from poop.types.normal_dist import NormalDist
from poop.types.object import Object
from poop.types.ordered_dict import OrderedDict
from poop.types.path_ import Path, PurePath, StatResult
from poop.types.range import Range
from poop.types.re_ import Match, Pattern
from poop.types.slice import Slice
from poop.types.sqlite3_ import Blob, Connection, Cursor, Row
from poop.types.statistics_ import LinearRegression
from poop.types.struct_ import Struct
from poop.types.template import Template
from poop.types.text_wrapper import TextWrapper
from poop.types.time_ import ClockInfo, StructTime
from poop.types.unicodedata_ import UCD, Segment
from poop.types.urllib_ import DefragResult, ParseResultBytes, SplitResult
from poop.types.urllib_openers import RequestModule
from poop.types.urllib_request import HTTPResponse, Request, RobotFileParser
from poop.types.uuid_ import UUID
from poop.types.zoneinfo_ import ZoneInfo
from tests._support import native_http_response


class _Color(enum.Enum):
    RED = 1


_DB = sqlite3.connect(":memory:")
_DB.execute("CREATE TABLE t (data BLOB)")
_DB.execute("INSERT INTO t VALUES (x'01')")

_MATCH = re.search(r"(?P<x>a)", "a")
assert _MATCH is not None

# Each POOP type beside a native instance of what it mirrors.
_MIRRORS: list[tuple[type, object]] = [
    (Int, 5),
    (Float, 1.5),
    (Complex, 1 + 2j),
    (Boolean, True),
    (Fraction, fractions.Fraction(1, 2)),
    (Decimal, decimal.Decimal("1.5")),
    (Context, decimal.Context()),
    (Range, range(3)),
    (Slice, slice(1, 2)),
    (MemoryView, memoryview(b"ab")),
    (DictKeys, {}.keys()),
    (DictValues, {}.values()),
    (DictItems, {}.items()),
    (NormalDist, statistics.NormalDist()),
    (LinearRegression, statistics.linear_regression([1, 2], [1, 2])),
    (Pattern, re.compile("a")),
    (Match, _MATCH),
    (Template, string.Template("$a")),
    (TextWrapper, textwrap.TextWrapper()),
    (ParseResultBytes, urllib.parse.urlparse(b"https://u@x.org:8/a")),
    (SplitResult, urllib.parse.urlsplit("https://u@x.org:8/a")),
    (DefragResult, urllib.parse.urldefrag("https://x.org/a#b")),
    (Request, urllib.request.Request("http://x.org/a")),
    *(
        (getattr(RequestModule, name), getattr(urllib.request, name)())
        for name in urllib.request.__all__
        if name.endswith(("Handler", "Director", "Processor", "Mgr", "Realm", "Auth"))
    ),
    (CookieJar, http.cookiejar.CookieJar()),
    (LWPCookieJar, http.cookiejar.LWPCookieJar()),
    (MozillaCookieJar, http.cookiejar.MozillaCookieJar()),
    (DefaultCookiePolicy, http.cookiejar.DefaultCookiePolicy()),
    (HTTPResponse, native_http_response()),
    (HTMLParser, html.parser.HTMLParser()),
    (RobotFileParser, urllib.robotparser.RobotFileParser()),
    (HTTPConnection, http.client.HTTPConnection("127.0.0.1")),
    (BaseCookie, http.cookies.SimpleCookie("a=1")),
    (Morsel, http.cookies.SimpleCookie("a=1")["a"]),
    (
        HTTPServer,
        http.server.HTTPServer(
            ("127.0.0.1", 0), http.server.BaseHTTPRequestHandler, False
        ),
    ),
    (Enum, _Color.RED),
    (HTTPStatus, http.HTTPStatus.OK),
    (HTTPMethod, http.HTTPMethod.GET),
    (Date, datetime.date(2026, 12, 8)),
    (Time, datetime.time(1, 2)),
    (StructTime, time.gmtime(0)),
    (ClockInfo, time.get_clock_info("time")),
    (DateTime, datetime.datetime(2026, 12, 8, 1, 2)),
    (TimeDelta, datetime.timedelta(days=1)),
    (ZoneInfo, zoneinfo.ZoneInfo("UTC")),
    (Deque, collections.deque(maxlen=3)),
    (DefaultDict, collections.defaultdict(list)),
    (ChainMap, collections.ChainMap({})),
    (Counter, collections.Counter()),
    (OrderedDict, collections.OrderedDict()),
    (PurePath, pathlib.PurePath("a/b.txt")),
    (Path, pathlib.Path("a/b.txt")),
    (StatResult, pathlib.Path().stat()),
    (Connection, _DB),
    (Cursor, _DB.cursor()),
    (Row, sqlite3.Row(_DB.execute("SELECT 1 AS a"), (1,))),
    (Blob, _DB.blobopen("t", "data", 1)),
    (File, pathlib.Path(__file__).open(encoding="utf-8")),  # noqa: SIM115 — only its names are read
    (ArgumentParser, argparse.ArgumentParser()),
    (Action, argparse.ArgumentParser().add_argument("--x")),
    (ArgumentGroup, argparse.ArgumentParser().add_argument_group("g")),
    (Logger, logging.getLogger("poop.attributes")),
    (Handler, logging.Handler()),
    (StreamHandler, logging.StreamHandler()),
    (FileHandler, logging.FileHandler(__file__, delay=True)),
    (
        BaseRotatingHandler,
        logging.handlers.BaseRotatingHandler(__file__, "a", delay=True),
    ),
    (RotatingFileHandler, logging.handlers.RotatingFileHandler(__file__, delay=True)),
    (
        TimedRotatingFileHandler,
        logging.handlers.TimedRotatingFileHandler(__file__, delay=True),
    ),
    (WatchedFileHandler, logging.handlers.WatchedFileHandler(__file__, delay=True)),
    (SocketHandler, logging.handlers.SocketHandler("localhost", 9)),
    (SysLogHandler, logging.handlers.SysLogHandler(("127.0.0.1", 9))),
    (SMTPHandler, logging.handlers.SMTPHandler("localhost", "a", ["b"], "c")),
    (HTTPHandler, logging.handlers.HTTPHandler("localhost", "/")),
    (BufferingHandler, logging.handlers.BufferingHandler(1)),
    (MemoryHandler, logging.handlers.MemoryHandler(1)),
    (QueueHandler, logging.handlers.QueueHandler(queue.Queue())),
    (QueueListener, logging.handlers.QueueListener(queue.Queue())),
    (LogFormatter, logging.Formatter()),
    (Filter, logging.Filter()),
    (LogRecord, logging.makeLogRecord({})),
    (UUID, uuid.NAMESPACE_DNS),
    (HASH, hashlib.sha256()),
    (HASHXOF, hashlib.shake_128()),
    (blake2b, hashlib.blake2b()),
    (blake2s, hashlib.blake2s()),
    (Array, array.array("i")),
    (Dialect, csv.get_dialect("excel")),
    (excel, csv.excel()),
    (Sniffer, csv.Sniffer()),
    (Reader, csv.reader([])),
    (Writer, csv.writer(io.StringIO())),
    (DictReader, csv.DictReader([])),
    (DictWriter, csv.DictWriter(io.StringIO(), ["a"])),
    (Field, dataclasses.field()),
    (Element, ET.Element("a")),
    (Tree, ET.ElementTree(ET.Element("a"))),
    (Message, email.message.Message()),
    (MIMEPart, email.message.MIMEPart()),
    (EmailMessage, email.message.EmailMessage()),
    (EmailPolicy, email.policy.default),
    (Compat32, email.policy.compat32),
    (Parser, email.parser.Parser()),
    (BytesParser, email.parser.BytesParser()),
    (BaseCalendar, calendar.Calendar()),
    (TextCalendar, calendar.TextCalendar()),
    (HTMLCalendar, calendar.HTMLCalendar()),
    (UCD, unicodedata.ucd_3_2_0),
    (Segment, next(unicodedata.iter_graphemes("a"))),
    (SequenceMatcher, difflib.SequenceMatcher(None, "ab", "ac")),
    (Differ, difflib.Differ()),
    (HtmlDiff, difflib.HtmlDiff()),
    (DiffMatch, difflib.Match(1, 2, 3)),
    (Struct, struct.Struct(">I")),
]


def _public_names(cls: type) -> set[str]:
    """The names `cls` answers beyond what every object answers.

    `Object`'s own messages are the substitutes for builtins and keep their
    spelling on every receiver: `format` is the `format()` builtin, even on a
    `memoryview`, whose Python `format` is an attribute.
    """
    return {name for name in dir(cls) if not name.startswith("_")} - set(dir(Object))


@pytest.mark.parametrize(
    ("cls", "native"),
    _MIRRORS,
    # By the native's module too: `re.Match` and `difflib.Match` share a name.
    ids=[f"{type(native).__module__}.{cls.__name__}" for cls, native in _MIRRORS],
)
def test_a_python_attribute_is_not_a_message(cls: type, native: object) -> None:
    for name in sorted(_public_names(cls) & set(dir(native))):
        # A class Python reaches through the object (`conn.Error`) is the
        # mirror class itself, neither a field nor a method.
        if isinstance(getattr(native, name), type):
            continue
        native_is_attribute = not callable(getattr(native, name))
        entry = inspect.getattr_static(cls, name)
        is_message = isinstance(
            entry, (message, FunctionType, classmethod, staticmethod)
        )
        assert is_message is not native_is_attribute, (
            f"{cls.__name__}.{name}: Python's is "
            f"{'an attribute' if native_is_attribute else 'a method'}"
        )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("range(1, 7, 2).start.print()", "1"),
        ("range(1, 7, 2).stop.print()", "7"),
        ("range(1, 7, 2).step.print()", "2"),
        ("(1.5).real.print()", "1.5"),
        ("(5).denominator.print()", "1"),
        ("True.numerator.print()", "1"),
        ("complex(1, 2).imag.print()", "2.0"),
        ("slice(1, None).stop.print()", "None"),
        ('memoryview(b"ab").readonly.print()', "True"),
        ("Fraction(3, 4).numerator.print()", "3"),
        ("Statistics.NormalDist(100, 15).stdev.print()", "15.0"),
        ("Statistics.linear_regression([1, 2, 3], [2, 4, 6]).slope.print()", "2.0"),
        ('Re.compile("(a)(b)").groups.print()', "2"),
        ('Re.search("b", "abc").string.print()', "abc"),
        ('String.Template("$who").template.print()', "$who"),
        ("Textwrap.TextWrapper(width=30).width.print()", "30"),
        ('Csv.excel(delimiter=";").delimiter.print()', ";"),
        ('Csv.DictReader(["a,b"]).fieldnames.repr().print()', "['a', 'b']"),
    ],
)
def test_an_attribute_is_read_without_a_call(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(source)
    assert capsys.readouterr().out == f"{expected}\n"


def test_a_read_only_attribute_refuses_an_assignment() -> None:
    with pytest.raises(ExecutionError, match=r"range computes #start"):
        Interpreter().run_source("r = range(3)\nr.start = 1")


def test_calling_an_attribute_calls_its_value() -> None:
    with pytest.raises(
        ExecutionError, match="an int cannot be called — it is not a block"
    ):
        Interpreter().run_source("range(3).start()")
