"""Every iterator answers `#iter` with itself.

Sweeping the family is the point, as `test_cloak.py` argues for the cloak: the
gap reached fifteen classes at once, because `iter` was the one message of the
`_IterableMixin` protocol defined per class rather than on a shared base. A
per-iterator assertion says nothing about the sixteenth, and `no_iter` names
`col.iter()` as the substitute for all of them.
"""

import importlib
import inspect
import io
import os
import pathlib
import pkgutil
import tempfile
from typing import Any, cast

import pytest

import poop.types
from poop.interpreter import Interpreter
from poop.types._iterator_base import _IteratorBase
from poop.types._os_bridge import Scandir, walked
from poop.types.array_ import Array
from poop.types.async_ import _AsCompleted
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.calendar_ import BaseCalendar
from poop.types.concurrent_futures import FuturesModule, ThreadPoolExecutor
from poop.types.csv_ import Csv
from poop.types.deque import Deque
from poop.types.dict import Dict
from poop.types.difflib_ import Difflib
from poop.types.elementtree_ import ElementIterator, ElementTree
from poop.types.email_ import MessageIterator
from poop.types.enumerate import Enumerate
from poop.types.file import File
from poop.types.fileinput_ import FileInput
from poop.types.filter import Filter
from poop.types.frozen_set import FrozenSet
from poop.types.generator import Generator
from poop.types.glob_ import GlobIterator
from poop.types.graphlib_ import TopologicalSorter
from poop.types.heapq_ import Heapq
from poop.types.int import Int
from poop.types.io_ import BytesIO, StringIO
from poop.types.ipaddress_ import AddressIterator
from poop.types.itertools_ import Itertools
from poop.types.json_ import Json
from poop.types.list import List
from poop.types.mailbox_ import MailboxIterator
from poop.types.map import Map
from poop.types.memory_view import MemoryView
from poop.types.multiprocessing_pool import IMapIterator
from poop.types.none import none
from poop.types.os_ import PipeFile
from poop.types.path_ import PathIterator
from poop.types.program_iterator import ProgramIterator
from poop.types.range import Range
from poop.types.re_ import Re
from poop.types.set import Set
from poop.types.sqlite3_ import Sqlite3
from poop.types.string import Str
from poop.types.struct_ import Struct
from poop.types.tempfile_ import SpooledFile
from poop.types.threading_ import ThreadingModule
from poop.types.tuple import Tuple
from poop.types.unicodedata_ import Unicodedata
from poop.types.urllib_openers import RequestModule
from poop.types.urllib_request import HTTPResponse
from poop.types.weakref_ import WeakSet
from poop.types.zip import Zip
from tests._support import native_http_response


def _iterator_classes() -> list[type]:
    """Every concrete `_IteratorBase` subclass, found by walking `poop.types`.

    `__module__` cannot select them — the cloak sets it to `builtins` — so the
    base class itself is the mark, exactly as `PoopMeta` is in `test_cloak.py`.

    Concrete means "cloaked under a CPython iterator name": the shared bases
    (`_DictItemIteratorBase`) are cloaked as `object` alongside the other
    mixins, and a base has no receiver to build.
    """
    found: dict[int, type] = {}
    for info in pkgutil.iter_modules(poop.types.__path__):
        module = importlib.import_module(f"poop.types.{info.name}")
        for _, cls in inspect.getmembers(module, inspect.isclass):
            concrete = cls.__name__ != "object"
            if issubclass(cls, _IteratorBase) and concrete:
                found[id(cls)] = cls
    return sorted(found.values(), key=lambda cls: (cls.__name__, id(cls)))


def _a_dict() -> Dict:
    d = Dict()
    d.at_put(Str("a"), Int(1))
    return d


# One live receiver per iterator, labelled by the spelling that reaches it, so
# the sweep walks real iterators rather than ones built straight from a list —
# a reverse view iterator is only reachable through the view that answers it.
# Several spellings share a class, exactly as they do in CPython (`set` and
# `frozenset` both answer a `set_iterator`), so the label is the receiver.
def _resolved_future() -> Any:
    future = FuturesModule.Future()
    future.set_result(Int(1))
    return future


def _mapped() -> Any:
    pool = ThreadPoolExecutor(Int(1))
    mapped = pool.map(lambda x: x, List(Int(1)))
    pool.shutdown()
    return mapped


_RECEIVERS: list[tuple[str, object]] = [
    ("list", List(Int(1)).iter()),
    ("collection", WeakSet().iter()),
    ("tuple", Tuple(Int(1)).iter()),
    ("str", Str("a").iter()),
    ("bytes", Bytes(b"a").iter()),
    ("bytearray", ByteArray(bytearray(b"a")).iter()),
    ("set", Set(Int(1)).iter()),
    ("frozenset", FrozenSet(Int(1)).iter()),
    ("range", Range(Int(0), Int(1)).iter()),
    ("memoryview", MemoryView(memoryview(b"a")).iter()),
    ("dict", _a_dict().iter()),
    ("dict.keys", _a_dict().keys().iter()),
    ("dict.values", _a_dict().values().iter()),
    ("dict.items", _a_dict().items().iter()),
    ("dict.reversed", _a_dict().reversed()),
    ("dict.keys.reversed", _a_dict().keys().reversed()),
    ("dict.values.reversed", _a_dict().values().reversed()),
    ("dict.items.reversed", _a_dict().items().reversed()),
    ("enumerate", Enumerate(List(Int(1)))),
    ("zip", Zip(List(Int(1)))),
    ("map", Map(List(Int(1)), lambda x: x)),
    ("filter", Filter(List(Int(1)), lambda x: x)),
    ("generator", Generator._of(value for value in (Int(1),))),
    ("Re.finditer", Re.finditer(Str("a"), Str("a"))),
    ("Heapq.merge", Heapq.merge(List(Int(1)))),
    ("Json.JSONEncoder.iterencode", Json.JSONEncoder().iterencode(List(Int(1)))),
    ("Calendar.iterweekdays", BaseCalendar().iterweekdays()),
    ("Unicodedata.iter_graphemes", Unicodedata.iter_graphemes(Str("ab"))),
    *(
        (f"Difflib.{name}", iterator)
        for name, iterator in {
            "ndiff": Difflib.ndiff(List(Str("a")), List(Str("b"))),
            "restore": Difflib.restore(List(Str("  a")), Int(1)),
            "unified_diff": Difflib.unified_diff(List(Str("a")), List(Str("b"))),
            "context_diff": Difflib.context_diff(List(Str("a")), List(Str("b"))),
            "diff_bytes": Difflib.diff_bytes(
                Difflib.unified_diff, List(Bytes(b"a")), List(Bytes(b"b"))
            ),
            "compare": Difflib.Differ().compare(List(Str("a")), List(Str("b"))),
            "get_grouped_opcodes": Difflib.SequenceMatcher(
                none, Str("ab"), Str("ac")
            ).get_grouped_opcodes(),
        }.items()
    ),
    *(
        (f"Calendar.{name}", getattr(BaseCalendar(), name)(Int(2026), Int(2)))
        for name in (
            "itermonthdays",
            "itermonthdays2",
            "itermonthdays3",
            "itermonthdays4",
        )
    ),
    ("TopologicalSorter.static_order", TopologicalSorter().static_order()),
    ("Struct.iter_unpack", Struct.iter_unpack(Str("<B"), Bytes(b"\x01"))),
    ("array", Array(Str("i"), List(Int(1))).iter()),
    ("Threading.serialize_iterator", ThreadingModule.serialize_iterator(List(Int(1)))),
    (
        "Threading.concurrent_tee",
        ThreadingModule.concurrent_tee(List(Int(1))).at(Int(0)),
    ),
    *(
        (f"Itertools.{name}", iterator)
        for name, iterator in {
            "accumulate": Itertools.accumulate(List(Int(1))),
            "batched": Itertools.batched(List(Int(1)), Int(1)),
            "chain": Itertools.chain(List(Int(1))),
            "combinations": Itertools.combinations(List(Int(1)), Int(1)),
            "combinations_with_replacement": (
                Itertools.combinations_with_replacement(List(Int(1)), Int(1))
            ),
            "compress": Itertools.compress(List(Int(1)), List(Int(1))),
            "count": Itertools.count(),
            "cycle": Itertools.cycle(List(Int(1))),
            "dropwhile": Itertools.dropwhile(lambda x: x, List(Int(1))),
            "filterfalse": Itertools.filterfalse(lambda x: x, List(Int(1))),
            "groupby": Itertools.groupby(List(Int(1))),
            "grouper": Itertools.groupby(List(Int(1))).next().at(Int(1)),
            "islice": Itertools.islice(List(Int(1)), Int(1)),
            "pairwise": Itertools.pairwise(List(Int(1))),
            "permutations": Itertools.permutations(List(Int(1))),
            "product": Itertools.product(List(Int(1))),
            "repeat": Itertools.repeat(Int(1)),
            "starmap": Itertools.starmap(lambda x: x, List(List(Int(1)))),
            "takewhile": Itertools.takewhile(lambda x: x, List(Int(1))),
            "tee": Itertools.tee(List(Int(1))).at(Int(0)),
            "zip_longest": Itertools.zip_longest(List(Int(1))),
        }.items()
    ),
    # A file opened on memory: what `Path.open` answers, with no disk.
    ("Path.open", File._of(io.StringIO("a\n"), binary=False)),
    ("Io.StringIO", StringIO(Str("a\n"))),
    ("Io.BytesIO", BytesIO(Bytes(b"a\n"))),
    ("Fileinput.FileInput", FileInput(List())),
    # What `Os.popen` answers, over a file in memory so no command runs.
    (
        "Tempfile.SpooledTemporaryFile",
        SpooledFile._of(cast("Any", tempfile.SpooledTemporaryFile()), binary=True),  # noqa: SIM115 — closed as it is collected
    ),
    ("Os.popen", PipeFile._of(io.StringIO("a\n"), binary=False)),
    ("Pool.imap", IMapIterator(iter([Int(1), Int(2)]))),
    ("Os.scandir", Scandir._of(os.scandir(pathlib.Path(__file__).parent))),
    ("Os.walk", walked("walk", Str(str(pathlib.Path(__file__).parent)))),
    ("Path.iterdir", PathIterator(iter(()))),
    ("Glob.iglob", GlobIterator(iter(()))),
    # What `iter` answers for an iterator a program wrote (ADR 287).
    ("a program's iterator", ProgramIterator(iter([Int(1)]))),
    ("Ipaddress hosts", AddressIterator(iter(()))),
    ("Message.walk", MessageIterator(iter(()))),
    ("Mailbox.mbox.iterkeys", MailboxIterator(iter(()))),
    ("Element.iter", ElementIterator(iter(()))),
    (
        "ElementTree.iterparse",
        ElementTree.iterparse(File._of(io.StringIO("<a/>"), binary=False)),
    ),
    ("deque", Deque(List(Int(1))).iter()),
    ("Csv.reader", Csv.reader(List(Str("a,b")))),
    ("Csv.DictReader", Csv.DictReader(List(Str("a"), Str("1")))),
    # Empty: a real one needs a running event loop.
    ("as_completed", _AsCompleted._of(iter(()))),
    # Over futures already resolved, so nothing waits.
    (
        "Concurrent.futures.as_completed",
        FuturesModule.as_completed(List(_resolved_future())),
    ),
    ("Executor.map", _mapped()),
    ("Sqlite3 cursor", Sqlite3.connect(Str(":memory:")).execute(Str("SELECT 1"))),
    ("Sqlite3 iterdump", Sqlite3.connect(Str(":memory:")).iterdump()),
    # A response read off memory, and one from a `data:` URL, which needs no
    # network.
    ("urlopen http", HTTPResponse._of(native_http_response())),
    ("urlopen data", RequestModule.urlopen(Str("data:,a"))),
]


@pytest.mark.parametrize(
    "iterator",
    [iterator for _, iterator in _RECEIVERS],
    ids=[label for label, _ in _RECEIVERS],
)
def test_an_iterator_answers_iter_with_itself(iterator: Any) -> None:
    assert iterator.iter() is iterator


def test_the_sweep_covers_every_iterator_class() -> None:
    """The receiver list above is not allowed to fall behind the modules.

    An iterator added without a receiver here would be swept by nothing, which
    is how the gap this file closes stayed invisible: `Map` and `Zip` answered
    `iter`, so every test anyone wrote happened to pass.
    """
    covered = {type(iterator) for _, iterator in _RECEIVERS}
    assert set(_iterator_classes()) <= covered


def test_a_class_walked_by_index_stays_ended(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Steps(Object):
    def __init__(self):
        self.last = 1
    def __getitem__(self, i):
        (i >= self.last).if_true(lambda: IndexError.raise_("end"))
        return i
steps = Steps()
walk = steps.iter()
(walk.next(), walk.next("over")).print()
steps.last = 5
walk.next("still over").print()
"""
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "0 over\nstill over\n"
