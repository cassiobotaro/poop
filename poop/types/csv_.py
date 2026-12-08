"""`Csv`, the injected class that mirrors Python's `csv` module.

Built as `Math` and `Textwrap` are
(`doc/adr/0116-csv-is-an-injected-class-mirroring-the-csv-module.md`): its
constants are attributes, as `csv.QUOTE_ALL` is, its functions are messages
of the class, under `csv`'s names and with `csv`'s parameters, and its
classes are attributes. Python's `str` and `list` have no `csv` method, so
none of them is a message of the data.
"""

import csv
from typing import Never, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._unwrap import _is_absent
from poop.types.csv_dialect import (
    Dialect,
    Error,
    Sniffer,
    answer,
    excel,
    excel_tab,
    native_dialect,
    settings,
    unix_dialect,
)
from poop.types.csv_rows import DictReader, DictWriter, Reader, Writer, _Sink, lines
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import NoneClass, none
from poop.types.object import Object
from poop.types.string import Str


@final
class Csv(Object, name="Csv"):
    """Python's `csv`, as a class: `Csv.reader(lines)`, `Csv.QUOTE_ALL`.

    Every name in Python 3.15's `csv.__all__`. `tests/test_types/test_csv.py`
    holds the class to it, so a name a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    QUOTE_MINIMAL = Int(csv.QUOTE_MINIMAL)
    QUOTE_ALL = Int(csv.QUOTE_ALL)
    QUOTE_NONNUMERIC = Int(csv.QUOTE_NONNUMERIC)
    QUOTE_NONE = Int(csv.QUOTE_NONE)
    QUOTE_STRINGS = Int(csv.QUOTE_STRINGS)
    QUOTE_NOTNULL = Int(csv.QUOTE_NOTNULL)

    Error = Error
    Dialect = Dialect
    excel = excel
    excel_tab = excel_tab
    unix_dialect = unix_dialect
    Sniffer = Sniffer
    DictReader = DictReader
    DictWriter = DictWriter

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Csv has no instances — send its functions to the class, "
            'as in Csv.reader(["a,b", "1,2"])'
        )

    @staticmethod
    def reader(csvfile: object, dialect: object = None, **fmtparams: object) -> Reader:
        return Reader(
            answer(
                csv.reader,
                lines(csvfile, "reader"),
                native_dialect(dialect, "reader"),
                **settings("reader", fmtparams),
            )
        )

    @staticmethod
    def writer(csvfile: object, dialect: object = None, **fmtparams: object) -> Writer:
        return Writer(
            answer(
                csv.writer,
                _Sink(csvfile, "writer"),
                native_dialect(dialect, "writer"),
                **settings("writer", fmtparams),
            )
        )

    @staticmethod
    def register_dialect(
        name: Str, dialect: object = None, **fmtparams: object
    ) -> NoneClass:
        key = a_text(name, "register_dialect", "name", "")
        natives = settings("register_dialect", fmtparams)
        if _is_absent(dialect):
            answer(csv.register_dialect, key, **natives)
        else:
            answer(
                csv.register_dialect,
                key,
                native_dialect(dialect, "register_dialect"),
                **natives,
            )
        return none

    @staticmethod
    def unregister_dialect(name: Str) -> NoneClass:
        answer(csv.unregister_dialect, a_text(name, "unregister_dialect", "name", ""))
        return none

    @staticmethod
    def get_dialect(name: Str) -> Dialect:
        key = a_text(name, "get_dialect", "name", "")
        return Dialect._of(answer(csv.get_dialect, key))

    @staticmethod
    def list_dialects() -> List:
        return List(*(Str(name) for name in csv.list_dialects()))

    @staticmethod
    def field_size_limit(new_limit: Int | None = None) -> Int:
        if _is_absent(new_limit):
            return Int(csv.field_size_limit())
        limit = an_int(new_limit, "field_size_limit", "new_limit")
        return Int(answer(csv.field_size_limit, limit))
