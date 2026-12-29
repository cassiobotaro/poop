"""`Difflib`, the injected class that mirrors Python's `difflib` module.

Built as `Math` and `Textwrap` are
(`doc/adr/0119-difflib-is-an-injected-class-mirroring-the-difflib-module.md`):
its functions are messages of the class, under `difflib`'s names and with
`difflib`'s parameters, and its classes, `SequenceMatcher`, `Differ`,
`HtmlDiff` and `Match`, are attributes. Python's `str` and `list` have no
`diff`, so none of them is a message of the text or the lines.

A junk filter is a block, called with a POOP `str` (or element) and read for
its truth. Each function Python answers as a generator answers a one-shot
iterator named after the message, as `Heapq.merge` does.
"""

import difflib
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import (
    a_block,
    a_real_or_exact,
    an_int,
    bytes_like,
    text_like,
)
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import begun, crossing, past
from poop.types._iterator_base import _IteratorBase
from poop.types._live import Crossing, kept, lent, live
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._taken import listed, positions, walked
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.boolean import to_boolean
from poop.types.float import Float
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.re_ import Pattern
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    import re
    from collections.abc import Callable, Iterable, Sequence

    from poop.types.boolean import Boolean
    from poop.types.bytes import Bytes
    from poop.types.none import NoneClass

    type Number = Int | int
    type Junk = Callable[..., object] | NoneClass | None


# --- arguments ---


def _lines(value: object, selector: str, role: str) -> list[str]:
    """The native `str`s behind a POOP `list` or `tuple` of lines."""
    if (given := listed(value)) is not None:
        return [
            text_like(line, selector, f"{role} as a list of strs", (str,))
            for line in given
        ]
    raise mirrors.TypeError(
        f"#{selector} expects {role} as a list of strs, "
        f"got {article(type(value).__name__)}"
    )


def _byte_lines(value: object, selector: str, role: str) -> list[bytes]:
    if (given := listed(value)) is not None:
        return [bytes(bytes_like(line, selector)) for line in given]
    raise mirrors.TypeError(
        f"#{selector} expects {role} as a list of bytes, "
        f"got {article(type(value).__name__)}"
    )


def _sequence(value: object, selector: str) -> str | Sequence[Object]:
    """What a `SequenceMatcher` compares: a `str`, or a `list` or `tuple`.

    A `str` is compared character by character, as in Python; a `list` or
    `tuple` element by element, through the POOP elements' own `==` and hash.
    """
    if isinstance(value, Str):
        return value._value
    if (given := positions(value)) is not None:
        return given
    raise mirrors.TypeError(
        f"#{selector} expects a str, a list or a tuple, "
        f"got {article(type(value).__name__)}"
    )


def _elements(value: Object, *, text: bool) -> object:
    """`value` as `difflib` compares it: `text` when each side is a `str`.

    Against a `list`, a `str`'s characters are POOP's, as the `list`'s elements
    are, since a native `"a"` does not equal one.
    """
    native = _sequence(value, "SequenceMatcher")
    if isinstance(native, str) and not text:
        return [Str(each) for each in native]
    return native


def _text(value: object, selector: str, role: str, default: str) -> str:
    if _is_absent(value):
        return default
    return text_like(value, selector, f"{role} as a str", (str,))


def _bytes_arg(value: object, selector: str, default: bytes) -> bytes:
    return default if _is_absent(value) else bytes(bytes_like(value, selector))


def _filter(value: object, selector: str, *, poop: bool) -> Callable[[object], bool]:
    """A block as the junk filter `difflib` calls with a native element.

    `poop` is whether the element reaching it is already a POOP value, as a
    `list`'s elements are; a `str`'s characters and lines are native.
    """
    block = a_block(value, selector, param="x")

    def junk(element: object) -> bool:
        return bool(to_python(block(element if poop else to_poop(element))))

    return junk


type _NativeJunk = Callable[[Any], bool] | None


def _junk(value: object, selector: str, default: _NativeJunk = None) -> _NativeJunk:
    """The native junk filter for an optional block argument.

    Absent means `difflib`'s own default; `None` written out means no filter,
    as in Python.
    """
    if value is MISSING:
        return default
    if _is_absent(value):
        return None
    return _filter(value, selector, poop=False)


# --- answers ---


class _DiffIterator(_IteratorBase[Object], name="object"):
    """Base of the iterators `Difflib` answers.

    Python answers a generator, a word POOP does not use (`no_yield`), so each
    is named after the message that made it.
    """

    __slots__ = ()

    def __init_subclass__(cls, *, name: str | None = None, **kwargs: object) -> None:
        super().__init_subclass__(name=name, iterating="the lines", **kwargs)

    def __init__(self, natives: Iterable[object]) -> None:
        super().__init__(cast("Object", to_poop(native)) for native in natives)


@final
class Ndiff(_DiffIterator, name="ndiff"):
    __slots__ = ()


@final
class Restore(_DiffIterator, name="restore"):
    __slots__ = ()


@final
class UnifiedDiff(_DiffIterator, name="unified_diff"):
    __slots__ = ()


@final
class ContextDiff(_DiffIterator, name="context_diff"):
    __slots__ = ()


@final
class DiffBytes(_DiffIterator, name="diff_bytes"):
    __slots__ = ()


@final
class Compare(_DiffIterator, name="compare"):
    __slots__ = ()


@final
class GroupedOpcodes(
    _IteratorBase[List], name="get_grouped_opcodes", iterating="the matcher"
):
    __slots__ = ()


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    # `difflib`'s value refusals name the argument, never a call (`n must be
    # > 0: 0`, `cutoff must be in [0.0, 1.0]: 2`), so they pass through
    # (ADR 38); only the class becomes the one `except_` catches.
    try:
        return fn(*args, **kwargs)
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


@final
class Match(Tuple, name="Match"):
    """`difflib.Match`: a named `(a, b, size)` triple.

    A named tuple in Python, so a `tuple` here too — `i, j, k = match` takes
    it apart — and its fields are read-only attributes, as in Python.
    """

    __slots__ = ()

    def __init__(self, a: Object, b: Object, size: Object) -> None:
        super().__init__(a, b, size)

    @classmethod
    def _of(cls, native: tuple[int, int, int]) -> Match:
        return cls(Int(native[0]), Int(native[1]), Int(native[2]))

    @property
    def a(self) -> Object:
        return self._items[0]

    @property
    def b(self) -> Object:
        return self._items[1]

    @property
    def size(self) -> Object:
        return self._items[2]

    def __str__(self) -> str:
        return f"{type(self).__name__}(a={self.a!r}, b={self.b!r}, size={self.size!r})"

    def __repr__(self) -> str:
        return str(self)


def _opcodes(natives: Iterable[tuple[str, int, int, int, int]]) -> List:
    return List(
        *(
            Tuple(Str(tag), Int(i1), Int(i2), Int(j1), Int(j2))
            for tag, i1, i2, j1, j2 in natives
        )
    )


def _native_block(block: object) -> difflib.Match:
    a, b, size = cast("tuple[int, int, int]", to_python(block))
    return difflib.Match(a, b, size)


def _native_blocks(blocks: Any) -> list[difflib.Match]:  # noqa: ANN401 — what the program answered
    return [_native_block(block) for block in blocks]


# What a matcher asks itself for: `ratio` the matching blocks, those the longest
# match, and the grouped opcodes the opcodes. The sequences it is made with go
# through `set_seqs`, which the mirror sends.
_MATCHER_HOOKS = {
    "find_longest_match": crossing("find_longest_match", sent=_native_block),
    "get_matching_blocks": crossing("get_matching_blocks", sent=_native_blocks),
    "get_opcodes": crossing("get_opcodes"),
}


# `b2j` of a sequence that is no text, whose keys are the program's own elements.
_ELEMENTS = Crossing(live, lent, key=lambda element: element)


@final
class SequenceMatcher(Object, name="SequenceMatcher"):
    """`difflib.SequenceMatcher`: compares two sequences of hashable elements.

    Its data attributes are read-only attributes. Python lets a program
    assign them, but an assignment there skips the caches `set_seqs` resets,
    so the matcher answers for sequences it no longer holds; `set_seqs`,
    `set_seq1` and `set_seq2` are how a program changes them.
    """

    __slots__ = ("__weakref__", "_a", "_b", "_isjunk", "_native")

    # typeshed leaves out the data attributes `difflib` documents (`b2j`,
    # `bjunk`, `bpopular`, …), which are what the properties below read.
    _native: Any

    def __init__(
        self,
        isjunk: Junk = None,
        a: Object | None = None,
        b: Object | None = None,
        autojunk: Boolean | bool | None = None,
    ) -> None:
        self._isjunk: object = none if _is_absent(isjunk) else isjunk
        self._a: Object = Str("") if a is None else a
        self._b: Object = Str("") if b is None else b
        _sequence(self._a, "SequenceMatcher")
        _sequence(self._b, "SequenceMatcher")
        begun(self, difflib.SequenceMatcher, _MATCHER_HOOKS)(
            None if _is_absent(isjunk) else self._filter(isjunk, "SequenceMatcher"),
            autojunk=_unwrap_bool(autojunk, True),
        )
        self.set_seqs(self._a, self._b)

    def _filter(self, isjunk: object, selector: str) -> Callable[[object], bool]:
        return _filter(isjunk, selector, poop=not self._text)

    # --- Python's data attributes, read-only ---

    @property
    def a(self) -> Object:
        return self._a

    @property
    def b(self) -> Object:
        return self._b

    @property
    def isjunk(self) -> object:
        return self._isjunk

    @property
    def autojunk(self) -> Boolean:
        return to_boolean(self._native.autojunk)

    @property
    def b2j(self) -> object:
        return live(self._native.b2j, None if self._text else _ELEMENTS)

    @property
    def bjunk(self) -> object:
        return kept(self._native, "bjunk")

    @property
    def bpopular(self) -> object:
        return kept(self._native, "bpopular")

    @property
    def fullbcount(self) -> object:
        # `None` until `quick_ratio` counts `b`, as in Python.
        return to_poop(self._native.fullbcount)

    @property
    def matching_blocks(self) -> object:
        cached = self._native.matching_blocks
        if cached is None:
            return none
        return List(*(Match._of(block) for block in cached))

    @property
    def opcodes(self) -> object:
        cached = self._native.opcodes
        return none if cached is None else _opcodes(cached)

    # --- messages ---

    def set_seqs(self, a: Object, b: Object) -> NoneClass:
        self.set_seq1(a)
        self.set_seq2(b)
        return none

    def set_seq1(self, a: Object) -> NoneClass:
        _sequence(a, "set_seq1")
        was_text = self._text
        self._a = a
        self._native.set_seq1(self._compared(a))
        if self._text != was_text and isinstance(self._b, Str):
            self._look_for(self._b)
        return none

    def set_seq2(self, b: Object) -> NoneClass:
        _sequence(b, "set_seq2")
        was_text = self._text
        self._b = b
        self._look_for(b)
        if self._text != was_text and isinstance(self._a, Str):
            self._native.set_seq1(self._compared(self._a))
        return none

    @property
    def _text(self) -> bool:
        return isinstance(self._a, Str) and isinstance(self._b, Str)

    def _compared(self, value: Object) -> object:
        return _elements(value, text=self._text)

    def _look_for(self, b: Object) -> None:
        if not _is_absent(self._isjunk):
            self._native.isjunk = self._filter(self._isjunk, "set_seq2")
        self._native.set_seq2(self._compared(b))

    def find_longest_match(
        self,
        alo: Number = 0,
        ahi: Number | NoneClass | None = None,
        blo: Number = 0,
        bhi: Number | NoneClass | None = None,
    ) -> Match:
        return Match._of(
            past(self._native).find_longest_match(
                an_int(alo, "find_longest_match", "alo"),
                an_int(ahi, "find_longest_match", "ahi", None),
                an_int(blo, "find_longest_match", "blo"),
                an_int(bhi, "find_longest_match", "bhi", None),
            )
        )

    def get_matching_blocks(self) -> List:
        return List(
            *(Match._of(block) for block in past(self._native).get_matching_blocks())
        )

    def get_opcodes(self) -> List:
        return _opcodes(past(self._native).get_opcodes())

    def get_grouped_opcodes(self, n: Number = 3) -> GroupedOpcodes:
        groups = past(self._native).get_grouped_opcodes(
            an_int(n, "get_grouped_opcodes", "n")
        )
        return GroupedOpcodes(_opcodes(group) for group in groups)

    def ratio(self) -> Float:
        return Float(past(self._native).ratio())

    def quick_ratio(self) -> Float:
        return Float(past(self._native).quick_ratio())

    def real_quick_ratio(self) -> Float:
        return Float(past(self._native).real_quick_ratio())


@final
class Differ(Object, name="Differ"):
    """`difflib.Differ`: a human-readable delta between two lists of lines.

    `linejunk` and `charjunk` are attributes, read and assigned as in Python.
    """

    __slots__ = ("__weakref__", "_charjunk", "_linejunk")

    def __init__(self, linejunk: Junk = None, charjunk: Junk = None) -> None:
        self._linejunk: object = none
        self._charjunk: object = none
        self.linejunk = linejunk
        self.charjunk = charjunk

    @property
    def linejunk(self) -> object:
        return self._linejunk

    @linejunk.setter
    def linejunk(self, value: object) -> None:
        if not _is_absent(value):
            a_block(value, "linejunk", param="line")
        self._linejunk = none if _is_absent(value) else value

    @property
    def charjunk(self) -> object:
        return self._charjunk

    @charjunk.setter
    def charjunk(self, value: object) -> None:
        if not _is_absent(value):
            a_block(value, "charjunk", param="ch")
        self._charjunk = none if _is_absent(value) else value

    def compare(self, a: List, b: List) -> Compare:
        native = difflib.Differ(
            _junk(self._linejunk, "compare"), _junk(self._charjunk, "compare")
        )
        return Compare(
            native.compare(_lines(a, "compare", "a"), _lines(b, "compare", "b"))
        )


# A page holds the table `make_table` answers.
_HTML_HOOKS = {"make_table": crossing("make_table")}


@final
class HtmlDiff(Object, name="HtmlDiff"):
    """`difflib.HtmlDiff`: a side-by-side comparison as an HTML table or page.

    Python keeps its settings private, so it has no attributes here either.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(
        self,
        tabsize: Number = 8,
        wrapcolumn: Number | NoneClass | None = None,
        linejunk: Junk = None,
        charjunk: object = MISSING,
    ) -> None:
        begun(self, difflib.HtmlDiff, _HTML_HOOKS)(
            an_int(tabsize, "HtmlDiff", "tabsize"),
            an_int(wrapcolumn, "HtmlDiff", "wrapcolumn", None),
            _junk(MISSING if linejunk is None else linejunk, "HtmlDiff"),
            _junk(charjunk, "HtmlDiff", difflib.IS_CHARACTER_JUNK),
        )

    def make_file(  # noqa: PLR0913, PLR0917 — difflib's signature
        self,
        fromlines: List,
        tolines: List,
        fromdesc: Str | None = None,
        todesc: Str | None = None,
        context: Boolean | bool | None = None,
        numlines: Number = 5,
        *,
        charset: Str | None = None,
    ) -> Str:
        return Str(
            past(self._native).make_file(
                *_table_args(
                    "make_file", fromlines, tolines, fromdesc, todesc, context, numlines
                ),
                charset=_text(charset, "make_file", "charset", "utf-8"),
            )
        )

    def make_table(  # noqa: PLR0913, PLR0917 — difflib's signature
        self,
        fromlines: List,
        tolines: List,
        fromdesc: Str | None = None,
        todesc: Str | None = None,
        context: Boolean | bool | None = None,
        numlines: Number = 5,
    ) -> Str:
        return Str(
            past(self._native).make_table(
                *_table_args(
                    "make_table",
                    fromlines,
                    tolines,
                    fromdesc,
                    todesc,
                    context,
                    numlines,
                )
            )
        )


def _table_args(  # noqa: PLR0913, PLR0917 — difflib's signature
    selector: str,
    fromlines: object,
    tolines: object,
    fromdesc: object,
    todesc: object,
    context: object,
    numlines: object,
) -> tuple[list[str], list[str], str, str, bool, int]:
    return (
        _lines(fromlines, selector, "fromlines"),
        _lines(tolines, selector, "tolines"),
        _text(fromdesc, selector, "fromdesc", ""),
        _text(todesc, selector, "todesc", ""),
        _unwrap_bool(context, False),
        an_int(numlines, selector, "numlines"),
    )


def _header(selector: str, values: dict[str, object]) -> dict[str, str]:
    return {role: _text(value, selector, role, "") for role, value in values.items()}


@final
class Difflib(Object, name="Difflib"):
    """Python's `difflib`, as a class: `Difflib.get_close_matches("appel", words)`.

    Every name in Python 3.15's `difflib.__all__`.
    `tests/test_types/test_difflib.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    SequenceMatcher = SequenceMatcher
    Differ = Differ
    HtmlDiff = HtmlDiff
    Match = Match

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Difflib has no instances — send its functions to the class, "
            'as in Difflib.get_close_matches("appel", ["apple", "ape"])'
        )

    @staticmethod
    def get_close_matches(
        word: Object, possibilities: List, n: Number = 3, cutoff: object = 0.6
    ) -> List:
        sought = list(_items(possibilities, "get_close_matches"))
        for each in (word, *sought):
            _sequence(each, "get_close_matches")
        text = all(isinstance(each, Str) for each in (word, *sought))
        compared = [_elements(each, text=text) for each in sought]
        found = _answer(
            difflib.get_close_matches,
            _elements(word, text=text),
            compared,
            an_int(n, "get_close_matches", "n"),
            a_real_or_exact(cutoff, "get_close_matches"),
        )
        # The program's own value back, whatever it was compared as.
        named = {id(each): own for each, own in zip(compared, sought, strict=True)}
        return List(*(named[id(match)] for match in found))

    @staticmethod
    def ndiff(
        a: List, b: List, linejunk: Junk = None, charjunk: object = MISSING
    ) -> Ndiff:
        return Ndiff(
            difflib.ndiff(
                _lines(a, "ndiff", "a"),
                _lines(b, "ndiff", "b"),
                _junk(MISSING if linejunk is None else linejunk, "ndiff"),
                _junk(charjunk, "ndiff", difflib.IS_CHARACTER_JUNK),
            )
        )

    @staticmethod
    def restore(delta: List, which: Number) -> Restore:
        # Walked at once, so a `which` other than 1 or 2 is refused where the
        # message is sent rather than on the first `next`.
        lines = _answer(
            lambda: list(
                difflib.restore(
                    [
                        text_like(line, "restore", "delta as a list of strs", (str,))
                        for line in _items(delta, "restore")
                    ],
                    an_int(which, "restore", "which"),
                )
            )
        )
        return Restore(lines)

    @staticmethod
    def IS_CHARACTER_JUNK(ch: Str, ws: Str | None = None) -> Boolean:
        return to_boolean(
            difflib.IS_CHARACTER_JUNK(
                text_like(ch, "IS_CHARACTER_JUNK", "a str", (str,)),
                _text(ws, "IS_CHARACTER_JUNK", "ws", " \t"),
            )
        )

    @staticmethod
    def IS_LINE_JUNK(line: Str, pat: Pattern | None = None) -> Boolean:
        text = text_like(line, "IS_LINE_JUNK", "a str", (str,))
        if _is_absent(pat):
            return to_boolean(difflib.IS_LINE_JUNK(text))
        native = pat._native if isinstance(pat, Pattern) else None
        if native is None or not isinstance(native.pattern, str):
            raise mirrors.TypeError(
                "#IS_LINE_JUNK's pat must be a compiled str Pattern, "
                f"got {article(type(pat).__name__)}"
            )
        return to_boolean(
            difflib.IS_LINE_JUNK(text, cast("re.Pattern[str]", native).match)
        )

    @staticmethod
    def context_diff(  # noqa: PLR0913, PLR0917 — difflib's signature
        a: List,
        b: List,
        fromfile: Str | None = None,
        tofile: Str | None = None,
        fromfiledate: Str | None = None,
        tofiledate: Str | None = None,
        n: Number = 3,
        lineterm: Str | None = None,
    ) -> ContextDiff:
        header = _header(
            "context_diff",
            {
                "fromfile": fromfile,
                "tofile": tofile,
                "fromfiledate": fromfiledate,
                "tofiledate": tofiledate,
            },
        )
        return ContextDiff(
            difflib.context_diff(
                _lines(a, "context_diff", "a"),
                _lines(b, "context_diff", "b"),
                **header,
                n=an_int(n, "context_diff", "n"),
                lineterm=_text(lineterm, "context_diff", "lineterm", "\n"),
            )
        )

    @staticmethod
    def unified_diff(  # noqa: PLR0913, PLR0917 — difflib's signature
        a: List,
        b: List,
        fromfile: Str | None = None,
        tofile: Str | None = None,
        fromfiledate: Str | None = None,
        tofiledate: Str | None = None,
        n: Number = 3,
        lineterm: Str | None = None,
        *,
        color: Boolean | bool | None = None,
    ) -> UnifiedDiff:
        header = _header(
            "unified_diff",
            {
                "fromfile": fromfile,
                "tofile": tofile,
                "fromfiledate": fromfiledate,
                "tofiledate": tofiledate,
            },
        )
        return UnifiedDiff(
            difflib.unified_diff(
                _lines(a, "unified_diff", "a"),
                _lines(b, "unified_diff", "b"),
                **header,
                n=an_int(n, "unified_diff", "n"),
                lineterm=_text(lineterm, "unified_diff", "lineterm", "\n"),
                color=_unwrap_bool(color, False),
            )
        )

    @staticmethod
    def diff_bytes(  # noqa: PLR0913, PLR0917 — difflib's signature
        dfunc: object,
        a: List,
        b: List,
        fromfile: Bytes | None = None,
        tofile: Bytes | None = None,
        fromfiledate: Bytes | None = None,
        tofiledate: Bytes | None = None,
        n: Number = 3,
        lineterm: Bytes | None = None,
    ) -> DiffBytes:
        return DiffBytes(
            difflib.diff_bytes(
                _dfunc(dfunc),
                _byte_lines(a, "diff_bytes", "a"),
                _byte_lines(b, "diff_bytes", "b"),
                _bytes_arg(fromfile, "diff_bytes", b""),
                _bytes_arg(tofile, "diff_bytes", b""),
                _bytes_arg(fromfiledate, "diff_bytes", b""),
                _bytes_arg(tofiledate, "diff_bytes", b""),
                an_int(n, "diff_bytes", "n"),
                _bytes_arg(lineterm, "diff_bytes", b"\n"),
            )
        )


def _items(value: object, selector: str) -> Iterable[Object]:
    if (given := walked(value)) is not None:
        return given
    raise mirrors.TypeError(
        f"#{selector} expects a list, got {article(type(value).__name__)}"
    )


_DFUNCS: dict[object, Any] = {
    vars(Difflib)["unified_diff"].__func__: difflib.unified_diff,
    vars(Difflib)["context_diff"].__func__: difflib.context_diff,
}


def _dfunc(value: object) -> Any:  # noqa: ANN401 — difflib's own diff function
    """`difflib`'s function behind `Difflib.unified_diff` or `context_diff`.

    `diff_bytes` decodes the bytes, hands them to the function and encodes
    what it answers, so the function must be one of `difflib`'s two, which
    take native `str`s.
    """
    native = _DFUNCS.get(getattr(value, "_fn", value))
    if native is None:
        raise mirrors.TypeError(
            "#diff_bytes's dfunc must be Difflib.unified_diff or "
            f"Difflib.context_diff, got {article(type(value).__name__)}"
        )
    return native
