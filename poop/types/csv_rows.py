"""The readers and writers `Csv` answers and builds.

`reader` and `writer` are functions in Python, answering a `reader` and a
`writer`; `DictReader` and `DictWriter` are classes. All four are reached
through `Csv` (`doc/adr/0115-csv-is-an-injected-class-mirroring-the-csv-module.md`).
A reader reads any iterable of `str` lines, a `File` or a `list` alike, and is
an iterator, so it answers every collection message. A writer writes to any
object that answers `write`, sending it each line as a `str`.
"""

import csv
from typing import TYPE_CHECKING, Any, cast, final

from poop.types import mirrors
from poop.types._argument import a_text
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import begun, crossing, past, read
from poop.types._iterator_base import _IteratorBase
from poop.types._live import LentWalk, lent, live
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._shown import shown
from poop.types._steps import Steps
from poop.types._taken import entries_of
from poop.types._unwrap import _is_absent
from poop.types.csv_dialect import Dialect, Error, answer, native_dialect, settings
from poop.types.dict import Dict
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import NoneClass, none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator


def _kind(value: object) -> str:
    return article(type(value).__name__)


def lines(source: object, selector: str) -> Iterator[str]:
    """The `str` lines behind a POOP iterable, each guarded as it is read."""
    try:
        items = iter(source)  # ty: ignore[no-matching-overload]
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(
            f"#{selector} reads a collection of str lines, got {_kind(source)}"
        ) from None

    def read(line: object) -> str:
        raw = _faithful(line)
        if isinstance(raw, str):
            return raw
        if isinstance(raw, bytes | bytearray):
            raise Error(
                f"#{selector} reads lines of str, got {_kind(line)} — "
                "open the file in text mode"
            )
        raise Error(f"#{selector} reads lines of str, got {_kind(line)}")

    return map(read, items)


class _Sink:
    """A Python file over a POOP object that answers `write`.

    `csv` writes each line through it as a `str`; the target receives a `Str`.
    """

    __slots__ = ("_write",)

    def __init__(self, target: object, selector: str) -> None:
        try:
            write = target.write  # ty: ignore[missing-attribute]
        except AttributeError:
            write = None
        if not callable(write):
            raise mirrors.TypeError(
                f"#{selector} writes to an object that answers write, "
                f"got {_kind(target)}"
            )
        self._write: Callable[[Str], object] = write

    def write(self, line: str) -> object:
        return self._write(Str(line))


def _fields(row: object, selector: str) -> list[object]:
    try:
        items = iter(row)  # ty: ignore[no-matching-overload]
    except TypeError as exc:
        reraise_programs_own(exc)
        raise Error(f"#{selector} expects a row of fields, got {_kind(row)}") from None
    return [shown(field, keep_text=True) for field in items]


def _rows(native: Iterator[Any]) -> Iterator[Any]:
    return Steps(lambda: to_poop(answer(next, native)))


def _optional(value: object) -> object:
    return to_poop(value) if value is not None else none


@final
class Reader(_IteratorBase[List], name="reader"):
    """What `Csv.reader` answers: each row a `list` of `str`, as read."""

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:  # noqa: ANN401 — `_csv.reader` has no public type
        self._native = native
        super().__init__(_rows(native))

    @property
    def line_num(self) -> Int:
        return Int(self._native.line_num)

    @property
    def dialect(self) -> Dialect:
        return Dialect._of(self._native.dialect)


@final
class Writer(Object, name="writer"):
    """What `Csv.writer` answers: `writerow` and `writerows`."""

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:  # noqa: ANN401 — `_csv.writer` has no public type
        self._native = native

    def writerow(self, row: object) -> object:
        return _optional(answer(self._native.writerow, _fields(row, "writerow")))

    def writerows(self, rows: object) -> NoneClass:
        for row in lines_of(rows, "writerows"):
            answer(self._native.writerow, _fields(row, "writerow"))
        return none

    @property
    def dialect(self) -> Dialect:
        return Dialect._of(self._native.dialect)

    def __str__(self) -> str:
        return "<writer>"


def lines_of(rows: object, selector: str) -> Iterable[object]:
    try:
        return iter(rows)  # ty: ignore[no-matching-overload]
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(
            f"#{selector} expects a collection of rows, got {_kind(rows)}"
        ) from None


def _names(value: object, selector: str) -> Any:  # noqa: ANN401 — as Python keeps them
    if _is_absent(value):
        return None
    if isinstance(_faithful(value), str):
        raise mirrors.TypeError(f"#{selector}'s fieldnames must be a list, got a str")
    walked = lines_of(value, selector)
    if isinstance(value, (List, Tuple)):
        return lent(value)
    # Python's reads an iterator once, and keeps any other collection.
    if walked is value:
        return [to_python(name) for name in walked]
    return LentWalk(cast("Iterable[object]", value))


# What Python's own code asks a reader and a writer of dictionaries for.
_READER_HOOKS = {"fieldnames": read("fieldnames", lent), "line_num": read("line_num")}
_WRITER_HOOKS = {"writerow": crossing("writerow")}


@final
class DictReader(_IteratorBase[Dict], name="DictReader"):
    """Each row a `dict` keyed by the header: `Csv.DictReader(lines)`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(
        self,
        f: object,
        fieldnames: object = None,
        restkey: object = None,
        restval: object = None,
        dialect: object = None,
        **fmtparams: object,
    ) -> None:
        answer(
            begun(self, csv.DictReader, _READER_HOOKS),
            lines(f, "DictReader"),
            _names(fieldnames, "DictReader"),
            lent(restkey),
            lent(restval),
            native_dialect(dialect, "DictReader") or "excel",
            **settings("DictReader", fmtparams),
        )
        super().__init__(_rows(self._native))

    @property
    def fieldnames(self) -> List | NoneClass:
        names = answer(lambda: past(self._native).fieldnames)
        return none if names is None else live(names)

    @fieldnames.setter
    def fieldnames(self, value: object) -> None:
        self._native.fieldnames = _names(value, "DictReader")

    @property
    def restkey(self) -> object:
        return _optional(self._native.restkey)

    @restkey.setter
    def restkey(self, value: object) -> None:
        self._native.restkey = lent(value)

    @property
    def restval(self) -> object:
        return _optional(self._native.restval)

    @restval.setter
    def restval(self, value: object) -> None:
        self._native.restval = lent(value)

    @property
    def line_num(self) -> Int:
        return Int(self._native.line_num)

    @property
    def dialect(self) -> Dialect:
        return Dialect._of(self._native.reader.dialect)


@final
class DictWriter(Object, name="DictWriter"):
    """Writes `dict`s as rows: `Csv.DictWriter(f, ["name", "age"])`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(
        self,
        f: object,
        fieldnames: object,
        restval: object = None,
        extrasaction: object = None,
        dialect: object = None,
        **fmtparams: object,
    ) -> None:
        names = _names(fieldnames, "DictWriter")
        if names is None:
            raise mirrors.TypeError("#DictWriter's fieldnames must be a list, got None")
        answer(
            begun(self, csv.DictWriter, _WRITER_HOOKS),
            _Sink(f, "DictWriter"),
            names,
            "" if _is_absent(restval) else shown(restval, keep_text=True),
            "raise" if _is_absent(extrasaction) else to_python(extrasaction),
            native_dialect(dialect, "DictWriter") or "excel",
            **settings("DictWriter", fmtparams),
        )

    def writeheader(self) -> object:
        return _optional(answer(past(self._native).writeheader))

    def writerow(self, rowdict: object) -> object:
        return _optional(answer(past(self._native).writerow, _record(rowdict)))

    def writerows(self, rowdicts: object) -> NoneClass:
        for row in lines_of(rowdicts, "writerows"):
            # Python's writes each row itself: only `writeheader` asks for
            # `writerow`.
            answer(past(self._native).writerow, _record(row))
        return none

    @property
    def fieldnames(self) -> List:
        return live(self._native.fieldnames)

    @fieldnames.setter
    def fieldnames(self, value: object) -> None:
        names = _names(value, "DictWriter")
        if names is None:
            raise mirrors.TypeError("#DictWriter's fieldnames must be a list, got None")
        self._native.fieldnames = names

    @property
    def restval(self) -> object:
        return _optional(self._native.restval)

    @restval.setter
    def restval(self, value: object) -> None:
        self._native.restval = shown(value, keep_text=True)

    @property
    def extrasaction(self) -> Str:
        return Str(self._native.extrasaction)

    @extrasaction.setter
    def extrasaction(self, value: object) -> None:
        # Python checks the action only when the writer is made; a later one
        # is checked here, so `writerow` cannot meet a third action.
        action = a_text(value, "DictWriter", "extrasaction", "")
        if action.lower() not in {"raise", "ignore"}:
            raise mirrors.ValueError(
                f"extrasaction ({action}) must be 'raise' or 'ignore'"
            )
        self._native.extrasaction = action.lower()

    def __str__(self) -> str:
        return f"<{type(self).__name__} fieldnames={self._native.fieldnames!r}>"


def _record(value: object) -> dict[object, object]:
    entries = entries_of(value)
    if entries is not None:
        return {to_python(k): shown(v, keep_text=True) for k, v in entries.items()}
    raise mirrors.TypeError(f"#writerow expects a dict, got {_kind(value)}")
