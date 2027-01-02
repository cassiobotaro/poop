"""Every name a program finds in scope, and the module that answers it.

This module holds these imports and nothing else: `_registry` reads the names
off it, so a name is injected by being imported here, spelt as a program spells
it. Each import is lazy, and `DEFAULT_NAMESPACE` holds it unresolved, so a
mirrored module, and the standard library's module under it, is loaded for the
program that names it and for no other
(`doc/adr/0325-a-mirrored-module-is-loaded-by-the-program-that-names-it.md`).
"""

# Read off the module by `_registry`, and `deque` and `defaultdict` spelt as
# Python spells them.
# ruff: noqa: F401, N813

lazy from poop.transformers.sqlite3_ import Sqlite3
lazy from poop.types.abc_ import Abc
lazy from poop.types.argparse_ import Argparse
lazy from poop.types.array_ import Array
lazy from poop.types.async_ import Async
lazy from poop.types.async_with import AsyncWith
lazy from poop.types.atexit_ import Atexit
lazy from poop.types.base64_ import Base64
lazy from poop.types.binascii_ import Binascii
lazy from poop.types.bisect_ import Bisect
lazy from poop.types.bz2_ import Bz2
lazy from poop.types.calendar_ import Calendar
lazy from poop.types.chain_map import ChainMap
lazy from poop.types.cmath_ import Cmath
lazy from poop.types.cmd_ import CmdModule as Cmd
lazy from poop.types.codecs_ import Codecs
lazy from poop.types.colorsys_ import Colorsys
lazy from poop.types.concurrent_futures import Concurrent
lazy from poop.types.configparser_ import Configparser
lazy from poop.types.contextlib_ import Contextlib
lazy from poop.types.contextvars_ import Contextvars
lazy from poop.types.copy_ import Copy
lazy from poop.types.counter import Counter
lazy from poop.types.csv_ import Csv
lazy from poop.types.dataclasses_ import KW_ONLY, Dataclasses, InitVar, dataclass, field
lazy from poop.types.datetime_ import Date, DateTime, Time, TimeDelta, TimeZone
lazy from poop.types.dbm_ import Dbm
lazy from poop.types.decimal_ import Decimal
lazy from poop.types.default_dict import DefaultDict as defaultdict
lazy from poop.types.deque import Deque as deque
lazy from poop.types.difflib_ import Difflib
lazy from poop.types.elementtree_ import ElementTree
lazy from poop.types.email_ import Email
lazy from poop.types.enum_ import Enum, Flag, IntEnum, IntFlag, StrEnum, auto
lazy from poop.types.errno_ import Errno
lazy from poop.types.filecmp_ import Filecmp
lazy from poop.types.fileinput_ import Fileinput
lazy from poop.types.fnmatch_ import Fnmatch
lazy from poop.types.fraction import Fraction
lazy from poop.types.ftplib_ import Ftplib
lazy from poop.types.functools_ import Functools
lazy from poop.types.getpass_ import Getpass
lazy from poop.types.gettext_ import Gettext
lazy from poop.types.glob_ import Glob
lazy from poop.types.graphlib_ import Graphlib
lazy from poop.types.grp_ import Grp
lazy from poop.types.gzip_ import Gzip
lazy from poop.types.hashlib_ import Hashlib
lazy from poop.types.heapq_ import Heapq
lazy from poop.types.hmac_ import Hmac
lazy from poop.types.html_ import Html
lazy from poop.types.http_ import Http
lazy from poop.types.http_status import HTTPMethod, HTTPStatus
lazy from poop.types.imaplib_ import Imaplib
lazy from poop.types.io_ import Io
lazy from poop.types.ipaddress_ import Ipaddress
lazy from poop.types.itertools_ import Itertools
lazy from poop.types.json_ import Json
lazy from poop.types.keyword_ import Keyword
lazy from poop.types.linecache_ import Linecache
lazy from poop.types.locale_ import Locale
lazy from poop.types.logging_ import Logging
lazy from poop.types.lzma_ import Lzma
lazy from poop.types.mailbox_ import Mailbox
lazy from poop.types.math_ import Math
lazy from poop.types.mimetypes_ import Mimetypes
lazy from poop.types.mmap_ import Mmap
lazy from poop.types.multiprocessing_ import MultiprocessingModule as Multiprocessing
lazy from poop.types.named_tuple import namedtuple
lazy from poop.types.netrc_ import Netrc
lazy from poop.types.operator_ import Operator
lazy from poop.types.ordered_dict import OrderedDict
lazy from poop.types.os_ import Os
lazy from poop.types.path_ import Path
lazy from poop.types.pickle_ import Pickle
lazy from poop.types.pickletools_ import Pickletools
lazy from poop.types.platform_ import Platform
lazy from poop.types.plistlib_ import Plistlib
lazy from poop.types.poplib_ import Poplib
lazy from poop.types.pprint_ import Pprint
lazy from poop.types.pwd_ import Pwd
lazy from poop.types.queue_ import QueueModule as Queue
lazy from poop.types.quopri_ import Quopri
lazy from poop.types.random_ import Random
lazy from poop.types.re_ import Re
lazy from poop.types.reprlib_ import Reprlib
lazy from poop.types.sched_ import Sched
lazy from poop.types.secrets_ import Secrets
lazy from poop.types.select_ import Select
lazy from poop.types.selectors_ import Selectors
lazy from poop.types.shelve_ import Shelve
lazy from poop.types.shlex_ import Shlex
lazy from poop.types.shutil_ import Shutil
lazy from poop.types.signal_ import SignalModule as Signal
lazy from poop.types.simple_namespace import SimpleNamespace
lazy from poop.types.smtplib_ import Smtplib
lazy from poop.types.socket_ import Socket
lazy from poop.types.socketserver_ import Socketserver
lazy from poop.types.ssl_ import Ssl
lazy from poop.types.stat_ import Stat
lazy from poop.types.statistics_ import Statistics
lazy from poop.types.string_ import String
lazy from poop.types.stringprep_ import Stringprep
lazy from poop.types.struct_ import Struct
lazy from poop.types.subprocess_ import Subprocess
lazy from poop.types.sys_ import Sys
lazy from poop.types.tarfile_ import Tarfile
lazy from poop.types.tempfile_ import Tempfile
lazy from poop.types.termios_ import Termios
lazy from poop.types.textwrap_ import Textwrap
lazy from poop.types.threading_ import ThreadingModule as Threading
lazy from poop.types.timeit_ import Timeit
lazy from poop.types.tomllib_ import Tomllib
lazy from poop.types.traceback_ import Traceback
lazy from poop.types.try_ import Try
lazy from poop.types.tty_ import Tty
lazy from poop.types.typing_ import Typing
lazy from poop.types.unicodedata_ import Unicodedata
lazy from poop.types.unittest_ import Unittest
lazy from poop.types.urllib_ import Urllib
lazy from poop.types.uuid_ import Uuid
lazy from poop.types.warnings_ import Warnings
lazy from poop.types.wave_ import Wave
lazy from poop.types.weakref_ import Weakref
lazy from poop.types.webbrowser_ import Webbrowser
lazy from poop.types.with_ import With
lazy from poop.types.xmlrpc_ import Xmlrpc
lazy from poop.types.zipfile_ import Zipfile
lazy from poop.types.zlib_ import Zlib
lazy from poop.types.zoneinfo_ import ZoneInfo
lazy from poop.types.zstd_ import Zstd
