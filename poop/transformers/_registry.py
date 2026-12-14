"""The transformer pipeline and the namespace its rewrites resolve against.

Lives here rather than in the package `__init__`: importing the submodules
`dict`, `list` and `object` binds those names in the *package* namespace, so
the package's annotations would have to reach the three builtins under aliases
(`_list[type[...]]`). A submodule's own namespace shadows nothing.
"""

from collections import Counter
from keyword import iskeyword
from types import FunctionType, MappingProxyType
from typing import TYPE_CHECKING

from poop.transformers._collection import spread as _spread
from poop.transformers.abc_ import NAMESPACE as _ABC_NAMESPACE
from poop.transformers.argparse_ import NAMESPACE as _ARGPARSE_NAMESPACE
from poop.transformers.array_ import NAMESPACE as _ARRAY_NAMESPACE
from poop.transformers.async_ import NAMESPACE as _ASYNC_NAMESPACE
from poop.transformers.async_with import NAMESPACE as _ASYNC_WITH_NAMESPACE
from poop.transformers.atexit_ import NAMESPACE as _ATEXIT_NAMESPACE
from poop.transformers.await_ import AwaitTransformer
from poop.transformers.base64_ import NAMESPACE as _BASE64_NAMESPACE
from poop.transformers.binascii_ import NAMESPACE as _BINASCII_NAMESPACE
from poop.transformers.bisect_ import NAMESPACE as _BISECT_NAMESPACE
from poop.transformers.block import BlockTransformer
from poop.transformers.boolean import BooleanTransformer
from poop.transformers.byte_array import ByteArrayTransformer
from poop.transformers.bytes import BytesTransformer
from poop.transformers.bz2_ import NAMESPACE as _BZ2_NAMESPACE
from poop.transformers.calendar_ import NAMESPACE as _CALENDAR_NAMESPACE
from poop.transformers.class_ import ClassTransformer
from poop.transformers.cmath_ import NAMESPACE as _CMATH_NAMESPACE
from poop.transformers.cmd_ import NAMESPACE as _CMD_NAMESPACE
from poop.transformers.codecs_ import NAMESPACE as _CODECS_NAMESPACE
from poop.transformers.collections_ import NAMESPACE as _COLLECTIONS_NAMESPACE
from poop.transformers.colorsys_ import NAMESPACE as _COLORSYS_NAMESPACE
from poop.transformers.complex import ComplexTransformer
from poop.transformers.concurrent_ import NAMESPACE as _CONCURRENT_NAMESPACE
from poop.transformers.configparser_ import NAMESPACE as _CONFIGPARSER_NAMESPACE
from poop.transformers.contextlib_ import NAMESPACE as _CONTEXTLIB_NAMESPACE
from poop.transformers.contextvars_ import NAMESPACE as _CONTEXTVARS_NAMESPACE
from poop.transformers.copy_ import NAMESPACE as _COPY_NAMESPACE
from poop.transformers.csv_ import NAMESPACE as _CSV_NAMESPACE
from poop.transformers.dataclasses_ import NAMESPACE as _DATACLASSES_NAMESPACE
from poop.transformers.datetime_ import NAMESPACE as _DATETIME_NAMESPACE
from poop.transformers.dbm_ import NAMESPACE as _DBM_NAMESPACE
from poop.transformers.decimal_ import NAMESPACE as _DECIMAL_NAMESPACE
from poop.transformers.del_ import DelTransformer
from poop.transformers.dict import DictTransformer
from poop.transformers.difflib_ import NAMESPACE as _DIFFLIB_NAMESPACE
from poop.transformers.elementtree_ import NAMESPACE as _ELEMENTTREE_NAMESPACE
from poop.transformers.ellipsis import EllipsisTransformer
from poop.transformers.email_ import NAMESPACE as _EMAIL_NAMESPACE
from poop.transformers.enum_ import NAMESPACE as _ENUM_NAMESPACE
from poop.transformers.enumerate import EnumerateTransformer
from poop.transformers.errno_ import NAMESPACE as _ERRNO_NAMESPACE
from poop.transformers.exception import ExceptionTransformer
from poop.transformers.filecmp_ import NAMESPACE as _FILECMP_NAMESPACE
from poop.transformers.float import FloatTransformer
from poop.transformers.fnmatch_ import NAMESPACE as _FNMATCH_NAMESPACE
from poop.transformers.fraction import NAMESPACE as _FRACTION_NAMESPACE
from poop.transformers.frozen_dict import FrozenDictTransformer
from poop.transformers.frozen_set import FrozenSetTransformer
from poop.transformers.fstring import FstringTransformer
from poop.transformers.ftplib_ import NAMESPACE as _FTPLIB_NAMESPACE
from poop.transformers.functools_ import NAMESPACE as _FUNCTOOLS_NAMESPACE
from poop.transformers.generic import GenericTransformer
from poop.transformers.getpass_ import NAMESPACE as _GETPASS_NAMESPACE
from poop.transformers.gettext_ import NAMESPACE as _GETTEXT_NAMESPACE
from poop.transformers.glob_ import NAMESPACE as _GLOB_NAMESPACE
from poop.transformers.graphlib_ import NAMESPACE as _GRAPHLIB_NAMESPACE
from poop.transformers.gzip_ import NAMESPACE as _GZIP_NAMESPACE
from poop.transformers.hashlib_ import NAMESPACE as _HASHLIB_NAMESPACE
from poop.transformers.heapq_ import NAMESPACE as _HEAPQ_NAMESPACE
from poop.transformers.hmac_ import NAMESPACE as _HMAC_NAMESPACE
from poop.transformers.html_ import NAMESPACE as _HTML_NAMESPACE
from poop.transformers.http_ import NAMESPACE as _HTTP_NAMESPACE
from poop.transformers.imaplib_ import NAMESPACE as _IMAPLIB_NAMESPACE
from poop.transformers.int import IntTransformer
from poop.transformers.io_ import NAMESPACE as _IO_NAMESPACE
from poop.transformers.ipaddress_ import NAMESPACE as _IPADDRESS_NAMESPACE
from poop.transformers.itertools_ import NAMESPACE as _ITERTOOLS_NAMESPACE
from poop.transformers.json_ import NAMESPACE as _JSON_NAMESPACE
from poop.transformers.keyword_ import NAMESPACE as _KEYWORD_NAMESPACE
from poop.transformers.linecache_ import NAMESPACE as _LINECACHE_NAMESPACE
from poop.transformers.list import ListTransformer
from poop.transformers.locale_ import NAMESPACE as _LOCALE_NAMESPACE
from poop.transformers.logging_ import NAMESPACE as _LOGGING_NAMESPACE
from poop.transformers.lzma_ import NAMESPACE as _LZMA_NAMESPACE
from poop.transformers.mailbox_ import NAMESPACE as _MAILBOX_NAMESPACE
from poop.transformers.math_ import NAMESPACE as _MATH_NAMESPACE
from poop.transformers.memory_view import MemoryViewTransformer
from poop.transformers.mimetypes_ import NAMESPACE as _MIMETYPES_NAMESPACE
from poop.transformers.mmap_ import NAMESPACE as _MMAP_NAMESPACE
from poop.transformers.multiprocessing_ import NAMESPACE as _MULTIPROCESSING_NAMESPACE
from poop.transformers.netrc_ import NAMESPACE as _NETRC_NAMESPACE
from poop.transformers.none import NoneTransformer
from poop.transformers.object import ObjectTransformer
from poop.transformers.operator_ import NAMESPACE as _OPERATOR_NAMESPACE
from poop.transformers.os_ import NAMESPACE as _OS_NAMESPACE
from poop.transformers.path_ import NAMESPACE as _PATH_NAMESPACE
from poop.transformers.pickle_ import NAMESPACE as _PICKLE_NAMESPACE
from poop.transformers.pickletools_ import NAMESPACE as _PICKLETOOLS_NAMESPACE
from poop.transformers.platform_ import NAMESPACE as _PLATFORM_NAMESPACE
from poop.transformers.plistlib_ import NAMESPACE as _PLISTLIB_NAMESPACE
from poop.transformers.poplib_ import NAMESPACE as _POPLIB_NAMESPACE
from poop.transformers.pprint_ import NAMESPACE as _PPRINT_NAMESPACE
from poop.transformers.queue_ import NAMESPACE as _QUEUE_NAMESPACE
from poop.transformers.quopri_ import NAMESPACE as _QUOPRI_NAMESPACE
from poop.transformers.random_ import NAMESPACE as _RANDOM_NAMESPACE
from poop.transformers.range import RangeTransformer
from poop.transformers.re_ import NAMESPACE as _RE_NAMESPACE
from poop.transformers.reprlib_ import NAMESPACE as _REPRLIB_NAMESPACE
from poop.transformers.return_ import ReturnTransformer
from poop.transformers.sched_ import NAMESPACE as _SCHED_NAMESPACE
from poop.transformers.secrets_ import NAMESPACE as _SECRETS_NAMESPACE
from poop.transformers.select_ import NAMESPACE as _SELECT_NAMESPACE
from poop.transformers.sentinel import SentinelTransformer
from poop.transformers.set import SetTransformer
from poop.transformers.shelve_ import NAMESPACE as _SHELVE_NAMESPACE
from poop.transformers.shlex_ import NAMESPACE as _SHLEX_NAMESPACE
from poop.transformers.shutil_ import NAMESPACE as _SHUTIL_NAMESPACE
from poop.transformers.signal_ import NAMESPACE as _SIGNAL_NAMESPACE
from poop.transformers.slice import SliceTransformer
from poop.transformers.smtplib_ import NAMESPACE as _SMTPLIB_NAMESPACE
from poop.transformers.socket_ import NAMESPACE as _SOCKET_NAMESPACE
from poop.transformers.socketserver_ import NAMESPACE as _SOCKETSERVER_NAMESPACE
from poop.transformers.sqlite3_ import NAMESPACE as _SQLITE3_NAMESPACE
from poop.transformers.ssl_ import NAMESPACE as _SSL_NAMESPACE
from poop.transformers.stat_ import NAMESPACE as _STAT_NAMESPACE
from poop.transformers.statistics_ import NAMESPACE as _STATISTICS_NAMESPACE
from poop.transformers.string import StrTransformer
from poop.transformers.string_ import NAMESPACE as _STRING_NAMESPACE
from poop.transformers.stringprep_ import NAMESPACE as _STRINGPREP_NAMESPACE
from poop.transformers.struct_ import NAMESPACE as _STRUCT_NAMESPACE
from poop.transformers.subprocess_ import NAMESPACE as _SUBPROCESS_NAMESPACE
from poop.transformers.sys_ import NAMESPACE as _SYS_NAMESPACE
from poop.transformers.tarfile_ import NAMESPACE as _TARFILE_NAMESPACE
from poop.transformers.tempfile_ import NAMESPACE as _TEMPFILE_NAMESPACE
from poop.transformers.textwrap_ import NAMESPACE as _TEXTWRAP_NAMESPACE
from poop.transformers.threading_ import NAMESPACE as _THREADING_NAMESPACE
from poop.transformers.timeit_ import NAMESPACE as _TIMEIT_NAMESPACE
from poop.transformers.tomllib_ import NAMESPACE as _TOMLLIB_NAMESPACE
from poop.transformers.traceback_ import NAMESPACE as _TRACEBACK_NAMESPACE
from poop.transformers.try_ import NAMESPACE as _TRY_NAMESPACE
from poop.transformers.tuple import TupleTransformer
from poop.transformers.typing_ import NAMESPACE as _TYPING_NAMESPACE
from poop.transformers.unary import UnaryTransformer
from poop.transformers.unicodedata_ import NAMESPACE as _UNICODEDATA_NAMESPACE
from poop.transformers.unittest_ import NAMESPACE as _UNITTEST_NAMESPACE
from poop.transformers.unpack import UnpackTransformer
from poop.transformers.urllib_ import NAMESPACE as _URLLIB_NAMESPACE
from poop.transformers.uuid_ import NAMESPACE as _UUID_NAMESPACE
from poop.transformers.varargs import VarargsTransformer
from poop.transformers.warnings_ import NAMESPACE as _WARNINGS_NAMESPACE
from poop.transformers.wave_ import NAMESPACE as _WAVE_NAMESPACE
from poop.transformers.weakref_ import NAMESPACE as _WEAKREF_NAMESPACE
from poop.transformers.webbrowser_ import NAMESPACE as _WEBBROWSER_NAMESPACE
from poop.transformers.with_ import NAMESPACE as _WITH_NAMESPACE
from poop.transformers.xmlrpc_ import NAMESPACE as _XMLRPC_NAMESPACE
from poop.transformers.yield_ import YieldTransformer
from poop.transformers.zip import ZipTransformer
from poop.transformers.zipfile_ import NAMESPACE as _ZIPFILE_NAMESPACE
from poop.transformers.zlib_ import NAMESPACE as _ZLIB_NAMESPACE
from poop.transformers.zoneinfo_ import NAMESPACE as _ZONEINFO_NAMESPACE
from poop.transformers.zstd_ import NAMESPACE as _ZSTD_NAMESPACE
from poop.types._cloak import cloak_callable

if TYPE_CHECKING:
    from collections.abc import Mapping

    from poop.transformers.base import BaseTransformer, Transformer

# Declaration order is load-bearing: every transformer runs on the tree
# the previous ones already rewrote (e.g. FrozenDictTransformer relies on
# DictTransformer having run). This single tuple drives both the pipeline
# order and the binding merge below, so a new transformer can never be
# wired into one and forgotten in the other.
_TRANSFORMER_CLASSES: tuple[type[BaseTransformer], ...] = (
    # First: the rewrite reads the call the program wrote, before any other
    # transformer has rewritten it, and the rest still descend into the
    # `Await` it leaves.
    AwaitTransformer,
    # Before every literal transformer: an f-string's parts are `str`
    # constants, which `StrTransformer` would wrap, and a unary operand is
    # still the literal the program wrote.
    FstringTransformer,
    UnaryTransformer,
    BooleanTransformer,
    NoneTransformer,
    EllipsisTransformer,
    ComplexTransformer,
    BytesTransformer,
    ByteArrayTransformer,
    MemoryViewTransformer,
    IntTransformer,
    FloatTransformer,
    StrTransformer,
    EnumerateTransformer,
    ZipTransformer,
    RangeTransformer,
    ListTransformer,
    TupleTransformer,
    DictTransformer,
    # After DictTransformer: its `frozendict(a, **b)` fold reuses the dict
    # merge helpers, and every `{...}` literal is already the dict's.
    FrozenDictTransformer,
    SetTransformer,
    FrozenSetTransformer,
    SentinelTransformer,
    ExceptionTransformer,
    ClassTransformer,
    ObjectTransformer,
    ReturnTransformer,
    DelTransformer,
    BlockTransformer,
    YieldTransformer,
    VarargsTransformer,
    UnpackTransformer,
    SliceTransformer,
    # Last: it wraps a subscript every earlier rewrite has already seen.
    GenericTransformer,
)

DEFAULT_TRANSFORMERS: tuple[Transformer, ...] = tuple(
    cls() for cls in _TRANSFORMER_CLASSES
)

# Bindings sourced from class-based transformers (PascalCase types
# rewritten into POOP equivalents at parse time) and from
# namespace-only modules (`Try`, `With`, `Async`, `AsyncWith`, `Math`,
# `Random`, `Statistics`, `Json`, `Re`, `Decimal`, `Textwrap`, `String`,
# `Fraction`, `Heapq`, `Itertools`, `Bisect`, `Tomllib`, `Gzip`, `Csv`, `Zlib`, `Glob`, `Fnmatch`, `Path`, `Secrets`, `ElementTree`, the six enum
# names, the five datetime types, the six collections names, the five
# dataclasses names, `Base64`, `Hashlib`, `Uuid`, `ZoneInfo`, `Gzip`, `Tomllib`,
# `Operator`, `Functools`, `ElementTree`, `Email`, `Logging`, `Sqlite3`, `Html`,
# `Shlex`, `Graphlib`, `Pprint`, `HTTPStatus`, `HTTPMethod`, `Colorsys`, `Calendar`,
# `Unicodedata`, `Difflib`, `Urllib`, `Http`, `Cmath`, `Copy`, `Binascii`, `Mimetypes`, `Bz2`, `Lzma`, `Tempfile`, `Shutil`, `Zipfile`, `Tarfile`, `Configparser`, `Contextlib`, `Io`, `Filecmp`, `Quopri`, `Reprlib`, `Plistlib`, `Dbm`, `Locale`, `Gettext`, `Codecs`, `Pickle`, `Shelve`, `Poplib`, `Smtplib`, `Imaplib`, `Ftplib`, `Socketserver`, `Xmlrpc`, `Stat`, `Getpass`, `Contextvars`, `Hmac`, `Netrc` , `Zstd`, `Errno`, `Keyword`, `Ipaddress`, `Sched`, `Mailbox`, `Wave`, `Platform`, `Traceback`, `Ssl`, `Warnings`, `Timeit`, `Subprocess`, `Os`, `Unittest`, `Cmd`, `Stringprep`, `Pickletools`, `Linecache`, `Queue`, `Atexit`, `Webbrowser`, `Mmap`, `Threading`, `Signal`, `Multiprocessing`, `Sys`, `Socket`, `Select`, `Concurrent`, `Weakref`, `Abc` and `Typing`, the one hundred and thirty-eight names user code can spell,
# injected with no AST rewrite). The build below walks both kinds in declaration
# order and refuses duplicate keys so a new transformer can't
# silently overwrite a binding from an earlier one.
# One binding shared by four literal forms rather than declared on whichever
# transformer happens to run first: `[*x]`, `(*x,)`, `{*x}` and `{**x}` all
# resolve their spread through it, and `_merge_bindings` refuses duplicates, so
# it could not live in more than one `BINDINGS` anyway.
_spread_namespace: dict[str, object] = {"_poop_spread": _spread}

_BINDING_SOURCES: list[dict[str, object]] = [
    *(cls.BINDINGS for cls in _TRANSFORMER_CLASSES),
    _TRY_NAMESPACE,
    _WITH_NAMESPACE,
    _ASYNC_NAMESPACE,
    _ASYNC_WITH_NAMESPACE,
    _MATH_NAMESPACE,
    _RANDOM_NAMESPACE,
    _STATISTICS_NAMESPACE,
    _JSON_NAMESPACE,
    _RE_NAMESPACE,
    _DECIMAL_NAMESPACE,
    _TEXTWRAP_NAMESPACE,
    _STRING_NAMESPACE,
    _FRACTION_NAMESPACE,
    _ENUM_NAMESPACE,
    _HEAPQ_NAMESPACE,
    _ITERTOOLS_NAMESPACE,
    _BISECT_NAMESPACE,
    _DATETIME_NAMESPACE,
    _SECRETS_NAMESPACE,
    _PATH_NAMESPACE,
    _COLLECTIONS_NAMESPACE,
    _FNMATCH_NAMESPACE,
    _GLOB_NAMESPACE,
    _ZLIB_NAMESPACE,
    _CSV_NAMESPACE,
    _DATACLASSES_NAMESPACE,
    _OPERATOR_NAMESPACE,
    _BASE64_NAMESPACE,
    _HASHLIB_NAMESPACE,
    _UUID_NAMESPACE,
    _ZONEINFO_NAMESPACE,
    _GZIP_NAMESPACE,
    _TOMLLIB_NAMESPACE,
    _FUNCTOOLS_NAMESPACE,
    _ELEMENTTREE_NAMESPACE,
    _EMAIL_NAMESPACE,
    _LOGGING_NAMESPACE,
    _SQLITE3_NAMESPACE,
    _HTML_NAMESPACE,
    _SHLEX_NAMESPACE,
    _GRAPHLIB_NAMESPACE,
    _PPRINT_NAMESPACE,
    _HTTP_NAMESPACE,
    _COLORSYS_NAMESPACE,
    _CALENDAR_NAMESPACE,
    _UNICODEDATA_NAMESPACE,
    _DIFFLIB_NAMESPACE,
    _URLLIB_NAMESPACE,
    _ARGPARSE_NAMESPACE,
    _STRUCT_NAMESPACE,
    _ARRAY_NAMESPACE,
    _CMATH_NAMESPACE,
    _COPY_NAMESPACE,
    _BINASCII_NAMESPACE,
    _MIMETYPES_NAMESPACE,
    _BZ2_NAMESPACE,
    _LZMA_NAMESPACE,
    _TEMPFILE_NAMESPACE,
    _SHUTIL_NAMESPACE,
    _ZIPFILE_NAMESPACE,
    _TARFILE_NAMESPACE,
    _CONFIGPARSER_NAMESPACE,
    _CONTEXTLIB_NAMESPACE,
    _IO_NAMESPACE,
    _FILECMP_NAMESPACE,
    _QUOPRI_NAMESPACE,
    _REPRLIB_NAMESPACE,
    _PLISTLIB_NAMESPACE,
    _DBM_NAMESPACE,
    _LOCALE_NAMESPACE,
    _GETTEXT_NAMESPACE,
    _CODECS_NAMESPACE,
    _PICKLE_NAMESPACE,
    _SHELVE_NAMESPACE,
    _POPLIB_NAMESPACE,
    _SMTPLIB_NAMESPACE,
    _IMAPLIB_NAMESPACE,
    _FTPLIB_NAMESPACE,
    _SOCKETSERVER_NAMESPACE,
    _XMLRPC_NAMESPACE,
    _MAILBOX_NAMESPACE,
    _STAT_NAMESPACE,
    _GETPASS_NAMESPACE,
    _CONTEXTVARS_NAMESPACE,
    _HMAC_NAMESPACE,
    _NETRC_NAMESPACE,
    _ZSTD_NAMESPACE,
    _ERRNO_NAMESPACE,
    _KEYWORD_NAMESPACE,
    _IPADDRESS_NAMESPACE,
    _SCHED_NAMESPACE,
    _WAVE_NAMESPACE,
    _PLATFORM_NAMESPACE,
    _TRACEBACK_NAMESPACE,
    _SSL_NAMESPACE,
    _WARNINGS_NAMESPACE,
    _TIMEIT_NAMESPACE,
    _SUBPROCESS_NAMESPACE,
    _OS_NAMESPACE,
    _UNITTEST_NAMESPACE,
    _CMD_NAMESPACE,
    _STRINGPREP_NAMESPACE,
    _PICKLETOOLS_NAMESPACE,
    _LINECACHE_NAMESPACE,
    _QUEUE_NAMESPACE,
    _ATEXIT_NAMESPACE,
    _WEBBROWSER_NAMESPACE,
    _MMAP_NAMESPACE,
    _THREADING_NAMESPACE,
    _SIGNAL_NAMESPACE,
    _MULTIPROCESSING_NAMESPACE,
    _SYS_NAMESPACE,
    _SOCKET_NAMESPACE,
    _SELECT_NAMESPACE,
    _CONCURRENT_NAMESPACE,
    _WEAKREF_NAMESPACE,
    _ABC_NAMESPACE,
    _TYPING_NAMESPACE,
    _spread_namespace,
]


# Helper-name suffixes that say how a binding is reached, not what it is:
# `_poop_dict_from_pairs` and `_poop_dict_merge` are both `dict`.
_HELPER_SUFFIXES = ("_from_kwargs", "_from_pairs", "_from", "_literal", "_merge")


def _spelling(key: str) -> str:
    """The POOP-visible name behind a mangled `_poop_*` binding key.

    Derived rather than tabulated: a table is a second list to keep in step
    with `BINDINGS`, and the whole point of this module's build is that a new
    transformer cannot be wired into one place and forgotten in another.
    `iskeyword` restores the trailing underscore POOP spells its keyword
    substitutes with (`raise_`), so a binding named after a keyword would read
    as the message a program writes.
    """
    stem = key.removeprefix("_poop_")
    for suffix in _HELPER_SUFFIXES:
        stem = stem.removesuffix(suffix)
    return f"{stem}_" if iskeyword(stem) else stem


def _merge_bindings(sources: list[dict[str, object]]) -> dict[str, object]:
    """Fold binding sources into one namespace, refusing duplicate keys.

    A later source silently overwriting an earlier binding is the failure this
    guards: it surfaces the collision at import time instead of letting a new
    transformer shadow an existing name.

    Every function binding is also cloaked on the way through. The key stays
    mangled — `no_poop_prefix` reserves it — but CPython builds a wrong-arity
    message from the callee's `__qualname__`, which would name `_poop_range()`,
    a spelling the interpreter refuses if the reader types it back, or, for a
    factory-built collection helper, `make_iterable_from.<locals>._from()`.
    Class bindings need nothing here; `cloak` already covers them at their
    definition.
    """
    counts = Counter(*src for src in sources)
    if dup := sorted(key for key, n in counts.items() if n > 1):
        raise RuntimeError(
            f"poop.transformers: duplicate bindings across sources: {dup}"
        )
    namespace: dict[str, object] = {**src for src in sources}
    for key, value in namespace.items():
        if isinstance(value, FunctionType):
            cloak_callable(value, _spelling(key))
    return namespace


DEFAULT_NAMESPACE: Mapping[str, object] = MappingProxyType(
    _merge_bindings(_BINDING_SOURCES)
)

# The names the rewriters claim in every position, Store included: rebinding
# one retargets the interpreter's internals, so `no_builtin_shadow` reserves
# them. Derived from the rewriters, as `DEFAULT_NAMESPACE` is from the
# bindings, so a new rewriter cannot ship without its reservation.
RESERVED_NAMES: frozenset[str] = frozenset(
    *getattr(cls.rewriter, "names", ()) for cls in _TRANSFORMER_CLASSES
)
