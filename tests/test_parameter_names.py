"""A message's parameters have Python's names, so a keyword call carries over."""

import abc
import contextlib
import ftplib
import inspect
import mailbox
import stringprep
from typing import Any

import pytest

from poop.types._bridge import to_python
from poop.types.abc_ import Abc
from poop.types.contextlib_ import Contextlib
from poop.types.ftplib_ import Ftplib
from poop.types.mailbox_ import Mailbox
from poop.types.stringprep_ import Stringprep
from tests._twins import in_poop, in_python

_PAIRS: list[tuple[Any, Any]] = [
    (Abc.abstractmethod, abc.abstractmethod),
    (Contextlib.asynccontextmanager, contextlib.asynccontextmanager),
    (Contextlib.contextmanager, contextlib.contextmanager),
    (vars(Ftplib.FTP)["cwd"], ftplib.FTP.cwd),
    (vars(Ftplib.FTP)["mkd"], ftplib.FTP.mkd),
    (vars(Mailbox.Maildir)["__init__"], mailbox.Maildir.__init__),
    (Stringprep.map_table_b2, stringprep.map_table_b2),
    (Stringprep.map_table_b3, stringprep.map_table_b3),
]


@pytest.mark.parametrize(
    ("poop", "python"), _PAIRS, ids=[python.__qualname__ for _, python in _PAIRS]
)
def test_a_message_names_its_parameters_as_python_does(poop: Any, python: Any) -> None:
    fn = getattr(poop, "__func__", getattr(poop, "_fn", poop))
    assert list(inspect.signature(fn).parameters) == list(
        inspect.signature(python).parameters
    )


_KEYWORD_CALLS = [
    "Statistics.mean(data=[1, 2])",
    "Statistics.fmean(data=[1, 2], weights=[1, 3])",
    "Statistics.geometric_mean(data=[2, 8])",
    "Statistics.harmonic_mean(data=[1, 2])",
    "Statistics.median(data=[1, 2, 4])",
    "Statistics.median_low(data=[1, 2])",
    "Statistics.median_high(data=[1, 2])",
    "Statistics.median_grouped(data=[1, 2, 2])",
    "Statistics.mode(data=[1, 2, 2])",
    "Statistics.multimode(data=[1, 2])",
    "Statistics.pstdev(data=[1, 2])",
    "Statistics.pvariance(data=[1, 2], mu=1.5)",
    "Statistics.stdev(data=[1, 2])",
    "Statistics.variance(data=[1, 2])",
    "Statistics.quantiles(data=[1, 2, 3], n=2)",
    "Statistics.kde(data=[1, 2], h=1)(0)",
    "Statistics.kde_random(data=[1, 2], h=1, seed=1)()",
    "Math.isclose(a=1, b=2)",
    "Cmath.isclose(a=1j, b=1j)",
    "Copy.copy(x=[1])",
    "Copy.deepcopy(x=[1], memo={})",
    "Typing.cast(typ=int, val='a')",
    "Bz2.BZ2Decompressor().decompress(data=Bz2.compress(b'a'))",
    "Lzma.LZMADecompressor().decompress(data=Lzma.compress(b'a'))",
    "Zstd.ZstdDecompressor().decompress(data=Zstd.compress(b'a'))",
    "Zstd.ZstdCompressor().compress(data=b'a')",
    "Weakref.WeakSet(data=[])",
    "Calendar.HTMLCalendar().formatmonthpage(2026, 5, 0)",
    "Calendar.HTMLCalendar().formatmonthpage(2026, 5, 3, 'x.css', 'ascii')",
]


@pytest.mark.parametrize("call", _KEYWORD_CALLS)
def test_a_call_that_names_its_arguments_answers_as_in_python(call: str) -> None:
    source = f"answer = {call}"
    ours, theirs = in_poop(source)["answer"], in_python(source)["answer"]
    if "WeakSet" in call:
        ours, theirs = list(ours), list(theirs)
    assert to_python(ours) == theirs
