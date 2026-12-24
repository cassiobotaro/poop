"""`Unicodedata`, the injected class that mirrors Python's `unicodedata` module.

Built as `Math` and `Textwrap` are
(`doc/adr/0118-unicodedata-is-an-injected-class-mirroring-the-unicodedata-module.md`):
its functions are messages of the class, under `unicodedata`'s names and with
`unicodedata`'s parameters, and `unidata_version`, `ucd_3_2_0` and `UCD` are
attributes. Python's `str` has no `normalize` or `category`, so none of them
is a message of the text.

`UCD` is the database object `ucd_3_2_0` is, answering the database's
functions for Unicode 3.2.0. `iter_graphemes` answers an iterator of
`Segment`s, whose `start` and `end` are attributes and whose `str` is the
cluster's text, as in Python.
"""

import unicodedata
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import an_int, text_like
from poop.types._iterator_base import _IteratorBase
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types.boolean import to_boolean
from poop.types.float import Float
from poop.types.int import Int
from poop.types.meta import PoopMeta, class_side
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean

    # The module and `unicodedata.UCD` answer the same functions.
    type Database = Any


def _char(value: object, selector: str) -> str:
    """The one character behind `value`, or POOP's refusal.

    CPython answers `category(): argument must be a unicode character, not a
    string of length 2`, a sentence spelt as a call.
    """
    raw = text_like(value, selector, "a str of one character", (str,))
    if len(raw) == 1:
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a str of one character, got a str of length {len(raw)}"
    )


def _text(value: object, selector: str) -> str:
    return text_like(value, selector, "a str", (str,))


def _answer[R](fn: Callable[..., R], *args: object) -> R:
    """`fn`'s answer, with `unicodedata`'s refusal raised as its mirror.

    `unicodedata`'s sentences name the value, never a call (`no such name`,
    `invalid normalization form`, `undefined character name 'X'`), so they
    pass through unchanged (ADR 38); only the class becomes the one
    `except_` catches.
    """
    try:
        return fn(*args)
    except KeyError as exc:
        reraise_programs_own(exc)
        raise mirrors.KeyError(exc.args[0]) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _with_default(
    fn: Callable[..., object], selector: str, char: object, default: object
) -> object:
    """`fn`'s answer for `char`, or `default` where `unicodedata` has none.

    Python raises `ValueError` when the character has no such value and no
    default was given, and answers the default untouched when one was, `None`
    included.
    """
    raw = _char(char, selector)
    if default is MISSING:
        return _answer(fn, raw)
    found = fn(raw, MISSING)
    return default if found is MISSING else found


def _number(found: object) -> object:
    # A default the program gave comes back as it was given, a POOP value.
    if isinstance(found, int):
        return Int(found)
    if isinstance(found, float):
        return Float(found)
    return found


def _form(value: object, selector: str) -> str:
    return text_like(value, selector, "a normalization form as a str", (str,))


# One body per database function: the module and a `UCD` answer the same
# ones, against a different version of the database.


def _bidirectional(db: Database, char: object) -> Str:
    return Str(db.bidirectional(_char(char, "bidirectional")))


def _category(db: Database, char: object) -> Str:
    return Str(db.category(_char(char, "category")))


def _combining(db: Database, char: object) -> Int:
    return Int(db.combining(_char(char, "combining")))


def _decimal(db: Database, char: object, default: object) -> object:
    return _number(_with_default(db.decimal, "decimal", char, default))


def _decomposition(db: Database, char: object) -> Str:
    return Str(db.decomposition(_char(char, "decomposition")))


def _digit(db: Database, char: object, default: object) -> object:
    return _number(_with_default(db.digit, "digit", char, default))


def _east_asian_width(db: Database, char: object) -> Str:
    return Str(db.east_asian_width(_char(char, "east_asian_width")))


def _is_normalized(db: Database, form: object, unistr: object) -> Boolean:
    return to_boolean(
        _answer(
            db.is_normalized,
            _form(form, "is_normalized"),
            _text(unistr, "is_normalized"),
        )
    )


def _lookup(db: Database, name: object) -> Str:
    return Str(_answer(db.lookup, _text(name, "lookup")))


def _mirrored(db: Database, char: object) -> Int:
    return Int(db.mirrored(_char(char, "mirrored")))


def _name(db: Database, char: object, default: object) -> object:
    found = _with_default(db.name, "name", char, default)
    return Str(found) if isinstance(found, str) else found


def _normalize(db: Database, form: object, unistr: object) -> Str:
    return Str(
        _answer(db.normalize, _form(form, "normalize"), _text(unistr, "normalize"))
    )


def _numeric(db: Database, char: object, default: object) -> object:
    return _number(_with_default(db.numeric, "numeric", char, default))


@final
class Segment(Object, name="Segment"):
    """One grapheme cluster `iter_graphemes` answers.

    `start` and `end` are read-only attributes, as Python's are, and the
    segment prints as the cluster's text, as `str(segment)` does in Python.
    """

    __slots__ = ("_native",)

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Segment has no constructor — Unicodedata.iter_graphemes answers them"
        )

    @classmethod
    def _of(cls, native: object) -> Segment:
        made = object.__new__(cls)
        made._native = native
        return made

    @property
    def start(self) -> Int:
        return Int(self._native.start)

    @property
    def end(self) -> Int:
        return Int(self._native.end)

    def __str__(self) -> str:
        return str(self._native)

    def __repr__(self) -> str:
        return repr(self._native)


@final
class GraphemeBreakIterator(
    _IteratorBase[Segment], name="GraphemeBreakIterator", iterating="the text"
):
    """What `iter_graphemes` answers: its segments, one at a time.

    Named after CPython's own class, as `Itertools`' iterators are.
    """

    __slots__ = ()


@final
class UCD(Object, name="UCD"):
    """`unicodedata.UCD`: a Unicode database of a fixed version.

    Python makes none but `ucd_3_2_0`, and refuses to construct one, so POOP
    refuses too. Its functions are `unicodedata`'s, against that version,
    and `unidata_version` is a read-only attribute.
    """

    __slots__ = ("_native",)

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "UCD has no constructor — Unicodedata.ucd_3_2_0 is the one there is"
        )

    @classmethod
    def _of(cls, native: object) -> UCD:
        made = object.__new__(cls)
        made._native = native
        return made

    @property
    def unidata_version(self) -> Str:
        return Str(self._native.unidata_version)

    def bidirectional(self, chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return _bidirectional(self._native, chr)

    def category(self, chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return _category(self._native, chr)

    def combining(self, chr: Str, /) -> Int:  # noqa: A002 — unicodedata's name
        return _combining(self._native, chr)

    def decimal(self, chr: Str, default: object = MISSING, /) -> object:  # noqa: A002 — unicodedata's name
        return _decimal(self._native, chr, default)

    def decomposition(self, chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return _decomposition(self._native, chr)

    def digit(self, chr: Str, default: object = MISSING, /) -> object:  # noqa: A002 — unicodedata's name
        return _digit(self._native, chr, default)

    def east_asian_width(self, chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return _east_asian_width(self._native, chr)

    def is_normalized(self, form: Str, unistr: Str, /) -> Boolean:
        return _is_normalized(self._native, form, unistr)

    def lookup(self, name: Str, /) -> Str:
        return _lookup(self._native, name)

    def mirrored(self, chr: Str, /) -> Int:  # noqa: A002 — unicodedata's name
        return _mirrored(self._native, chr)

    def name(self, chr: Str, default: object = MISSING, /) -> object:  # noqa: A002 — unicodedata's name
        return _name(self._native, chr, default)

    def normalize(self, form: Str, unistr: Str, /) -> Str:
        return _normalize(self._native, form, unistr)

    def numeric(self, chr: Str, default: object = MISSING, /) -> object:  # noqa: A002 — unicodedata's name
        return _numeric(self._native, chr, default)


class _UnicodedataMeta(PoopMeta):
    """The class side of `Unicodedata`, where `name` answers two messages.

    Every POOP class answers `name()` with its own name, through a class-side
    descriptor that wins over anything the class defines, and `unicodedata`
    has a function called `name`. Sent with no argument, `Unicodedata.name()`
    answers `Unicodedata`, as every class does; sent a character, it is
    `unicodedata.name`, as in Python, which takes at least one argument.
    """

    @class_side
    def name(cls, *args: object) -> object:  # noqa: N805  # ty: ignore[incompatible-attribute-override] — see the docstring
        if not args:
            return Str(cls.__name__)
        if len(args) > 2:
            raise mirrors.TypeError(
                f"#name takes a character and a default, got {len(args)} arguments"
            )
        return _name(unicodedata, args[0], args[1] if len(args) > 1 else MISSING)


@final
class Unicodedata(Object, metaclass=_UnicodedataMeta, name="Unicodedata"):
    """Python's `unicodedata`, as a class: `Unicodedata.name("é")`.

    Every public name of Python 3.15's `unicodedata`, which has no `__all__`.
    `tests/test_types/test_unicodedata.py` holds the class to them, so a
    function a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    UCD = UCD
    unidata_version = Str(unicodedata.unidata_version)
    ucd_3_2_0 = UCD._of(unicodedata.ucd_3_2_0)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Unicodedata has no instances — send its functions to the class, "
            'as in Unicodedata.name("é")'
        )

    @staticmethod
    def bidirectional(chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return _bidirectional(unicodedata, chr)

    @staticmethod
    def block(chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return Str(unicodedata.block(_char(chr, "block")))

    @staticmethod
    def category(chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return _category(unicodedata, chr)

    @staticmethod
    def combining(chr: Str, /) -> Int:  # noqa: A002 — unicodedata's name
        return _combining(unicodedata, chr)

    @staticmethod
    def decimal(chr: Str, default: object = MISSING, /) -> object:  # noqa: A002 — unicodedata's name
        return _decimal(unicodedata, chr, default)

    @staticmethod
    def decomposition(chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return _decomposition(unicodedata, chr)

    @staticmethod
    def digit(chr: Str, default: object = MISSING, /) -> object:  # noqa: A002 — unicodedata's name
        return _digit(unicodedata, chr, default)

    @staticmethod
    def east_asian_width(chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return _east_asian_width(unicodedata, chr)

    @staticmethod
    def extended_pictographic(chr: Str, /) -> Boolean:  # noqa: A002 — unicodedata's name
        return to_boolean(
            unicodedata.extended_pictographic(_char(chr, "extended_pictographic"))
        )

    @staticmethod
    def grapheme_cluster_break(chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return Str(
            unicodedata.grapheme_cluster_break(_char(chr, "grapheme_cluster_break"))
        )

    @staticmethod
    def indic_conjunct_break(chr: Str, /) -> Str:  # noqa: A002 — unicodedata's name
        return Str(unicodedata.indic_conjunct_break(_char(chr, "indic_conjunct_break")))

    @staticmethod
    def is_normalized(form: Str, unistr: Str, /) -> Boolean:
        return _is_normalized(unicodedata, form, unistr)

    @staticmethod
    def isxidcontinue(chr: Str, /) -> Boolean:  # noqa: A002 — unicodedata's name
        return to_boolean(unicodedata.isxidcontinue(_char(chr, "isxidcontinue")))

    @staticmethod
    def isxidstart(chr: Str, /) -> Boolean:  # noqa: A002 — unicodedata's name
        return to_boolean(unicodedata.isxidstart(_char(chr, "isxidstart")))

    @staticmethod
    def iter_graphemes(
        unistr: Str, start: Int | int = 0, end: Int | int | None = None, /
    ) -> GraphemeBreakIterator:
        text = _text(unistr, "iter_graphemes")
        first = an_int(start, "iter_graphemes", "start")
        last = an_int(end, "iter_graphemes", "end", len(text))
        return GraphemeBreakIterator(
            Segment._of(segment)
            for segment in unicodedata.iter_graphemes(text, first, last)
        )

    @staticmethod
    def lookup(name: Str, /) -> Str:
        return _lookup(unicodedata, name)

    @staticmethod
    def mirrored(chr: Str, /) -> Int:  # noqa: A002 — unicodedata's name
        return _mirrored(unicodedata, chr)

    @staticmethod
    def normalize(form: Str, unistr: Str, /) -> Str:
        return _normalize(unicodedata, form, unistr)

    @staticmethod
    def numeric(chr: Str, default: object = MISSING, /) -> object:  # noqa: A002 — unicodedata's name
        return _numeric(unicodedata, chr, default)
