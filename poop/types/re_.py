"""`Re`, the injected class that mirrors Python's `re` module.

The third stdlib module a program reaches
(`doc/adr/0099-re-is-an-injected-class-mirroring-the-re-module.md`), built as
`Math` and `Random` are: its flags are attributes, as `re.IGNORECASE` is, and
its functions are messages of the class, under `re`'s names and with `re`'s
parameters. What they answer is POOP's: a `Pattern` and a `Match` that answer
the methods Python's `re.Pattern` and `re.Match` have, and `none` where `re`
answers `None`.
"""

import re
import sys
from functools import partial
from typing import TYPE_CHECKING, Never, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import _to_poop, to_poop
from poop.types._error_fields import built, copied
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raw import BUFFERS, Buffer, _faithful
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent
from poop.types._wrappers import Wrappers
from poop.types.boolean import to_boolean
from poop.types.dict import Dict
from poop.types.exceptions import PoopExcMeta, module_mirror
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import MappingProxy
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.bytes import Bytes
    from poop.types.none import NoneClass

# `Match` defines a message named `re`, which shadows the module inside its
# class body; these names reach the natives from anywhere.
type _NativePattern = re.Pattern[str] | re.Pattern[bytes]
type _NativeMatch = re.Match[str] | re.Match[bytes]


# `re.PatternError`, reached as `Re.PatternError` and `Re.error` only: kept out
# of the builtin table, which every program's namespace is built from.
PatternError = module_mirror(
    re.PatternError,
    "Exception",
    built(re.PatternError, "msg", "pattern", "pos", "lineno", "colno"),
)

_NATIVE_ERRORS: tuple[tuple[type[Exception], type[Exception]], ...] = (
    (OverflowError, mirrors.OverflowError),
    (IndexError, mirrors.IndexError),
    (TypeError, mirrors.TypeError),
    (ValueError, mirrors.ValueError),
)


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with a refusal of `re`'s raised as its mirror.

    `re`'s sentences name no construct POOP forbids — `missing ), unterminated
    subpattern at position 0`, `no such group`, `cannot use a string pattern
    on a bytes-like object` — so they pass through unchanged (ADR 38). A POOP
    exception passes through untouched: `sub` runs a program's block, and
    what that block raises is the program's.
    """
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise
        if isinstance(exc, re.PatternError):
            raise copied(PatternError, exc) from None
        for native, mirror in _NATIVE_ERRORS:
            if isinstance(exc, native):
                raise mirror(str(exc)) from None
        raise


def _poop(value: object) -> Object:
    # `to_poop` answers `object` for a value it was not told the type of; a
    # value `re` answers is always one it wraps.
    return cast("Object", to_poop(value))


def _text(value: str | bytes) -> Str | Bytes:
    return cast("Str | Bytes", to_poop(value))


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _pattern(value: object, selector: str) -> str | bytes | _NativePattern:
    if isinstance(value, Pattern):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s pattern must be a str, a bytes or a Pattern, got {_kind(value)}"
    )


def _string(value: object, selector: str) -> str | Buffer:
    raw = _faithful(value)
    if isinstance(raw, (str, *BUFFERS)):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s string must be a str or a bytes-like object, got {_kind(value)}"
    )


def _template(value: object, selector: str, role: str) -> str | bytes:
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    if isinstance(raw, BUFFERS):
        return bytes(raw)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a bytes, got {_kind(value)}"
    )


def _group(value: object, selector: str) -> int | str:
    if isinstance(value, Str):
        return value._value
    raw = _faithful(value)
    if hasattr(raw, "__index__") and not isinstance(raw, str):
        return an_int(value, selector, "group")
    raise mirrors.TypeError(
        f"#{selector}'s group must be an int or a str, got {_kind(value)}"
    )


def _flags(value: object, selector: str) -> int:
    return an_int(value, selector, "flags", 0)


def _replacement(
    value: object, selector: str, searched: object
) -> str | bytes | Callable[[_NativeMatch], str | bytes]:
    """`repl` as `re` takes it: a template, or a function of a native match.

    A block is handed the `Match` and answers the text put in its place.
    CPython refuses an answer that is not text with `expected str instance,
    int found`, a sentence naming neither the message nor the block.
    """
    if not callable(value):
        return _template(value, selector, "repl")
    block = value

    def replace(native: _NativeMatch) -> str | bytes:
        answer = block(Match._of(native, searched))
        raw = _faithful(answer)
        if isinstance(raw, str | bytes):
            return raw
        if _is_absent(answer):
            # Python puts nothing in its place, which `d.get(...)` relies on.
            return native[0][:0]
        raise mirrors.TypeError(
            f"#{selector}'s block must answer a str, got {_kind(answer)}"
        )

    return replace


def _found(native: _NativeMatch | None, searched: object) -> Match | NoneClass:
    return none if native is None else Match._of(native, searched)


def _texts(values: list[object]) -> List:
    return List(*(_poop(v) for v in values))


def _span_bounds(pos: object, endpos: object, selector: str) -> tuple[int, int]:
    return (
        an_int(pos, selector, "pos", 0),
        an_int(endpos, selector, "endpos", sys.maxsize),
    )


@final
class MatchIterator(_IteratorBase["Match"], name="callable_iterator"):
    """What `finditer` answers: the matches, one at a time, as `re` finds them."""

    __slots__ = ()


_PATTERNS: Wrappers[Pattern] = Wrappers()


@final
class Pattern(Object, name="Pattern"):
    """Python's `re.Pattern`: what `Re.compile` answers.

    Its attributes are read-only attributes, as in Python: `p.pattern`,
    `p.flags`, `p.groups`, `p.groupindex`.
    """

    __slots__ = ("__weakref__", "_native")

    _native: _NativePattern

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError("Pattern has no constructor — Re.compile answers one")

    @classmethod
    def _of(cls, native: _NativePattern) -> Pattern:
        def build() -> Pattern:
            pattern = object.__new__(cls)
            pattern._native = native
            return pattern

        return _PATTERNS.of(native, build)

    @property
    def pattern(self) -> Str | Bytes:
        return _text(self._native.pattern)

    @property
    def flags(self) -> Int:
        return Int(self._native.flags)

    @property
    def groups(self) -> Int:
        return Int(self._native.groups)

    @property
    def groupindex(self) -> MappingProxy:
        return MappingProxy(
            Dict._wrapping({Str(k): Int(v) for k, v in self._native.groupindex.items()})
        )

    def search(
        self, string: Str, pos: Int | int = 0, endpos: Int | int = sys.maxsize
    ) -> Match | NoneClass:
        start, stop = _span_bounds(pos, endpos, "search")
        native = _answer(self._native.search, _string(string, "search"), start, stop)
        return _found(native, string)

    def match(
        self, string: Str, pos: Int | int = 0, endpos: Int | int = sys.maxsize
    ) -> Match | NoneClass:
        start, stop = _span_bounds(pos, endpos, "match")
        native = _answer(self._native.match, _string(string, "match"), start, stop)
        return _found(native, string)

    def prefixmatch(
        self, string: Str, pos: Int | int = 0, endpos: Int | int = sys.maxsize
    ) -> Match | NoneClass:
        start, stop = _span_bounds(pos, endpos, "prefixmatch")
        native = _answer(
            self._native.prefixmatch, _string(string, "prefixmatch"), start, stop
        )
        return _found(native, string)

    def fullmatch(
        self, string: Str, pos: Int | int = 0, endpos: Int | int = sys.maxsize
    ) -> Match | NoneClass:
        start, stop = _span_bounds(pos, endpos, "fullmatch")
        native = _answer(
            self._native.fullmatch, _string(string, "fullmatch"), start, stop
        )
        return _found(native, string)

    def split(self, string: Str, maxsplit: Int | int = 0) -> List:
        return _texts(
            _answer(
                self._native.split,
                _string(string, "split"),
                an_int(maxsplit, "split", "maxsplit", 0),
            )
        )

    def findall(
        self, string: Str, pos: Int | int = 0, endpos: Int | int = sys.maxsize
    ) -> List:
        start, stop = _span_bounds(pos, endpos, "findall")
        return _texts(
            _answer(self._native.findall, _string(string, "findall"), start, stop)
        )

    def finditer(
        self, string: Str, pos: Int | int = 0, endpos: Int | int = sys.maxsize
    ) -> MatchIterator:
        start, stop = _span_bounds(pos, endpos, "finditer")
        natives = _answer(
            self._native.finditer, _string(string, "finditer"), start, stop
        )
        return MatchIterator(map(partial(Match._of, searched=string), natives))

    def sub(self, repl: object, string: Str, count: Int | int = 0) -> Str | Bytes:
        return _text(
            _answer(
                self._native.sub,
                _replacement(repl, "sub", string),
                _string(string, "sub"),
                an_int(count, "sub", "count", 0),
            )
        )

    def subn(self, repl: object, string: Str, count: Int | int = 0) -> Tuple:
        return to_poop(
            _answer(
                self._native.subn,
                _replacement(repl, "subn", string),
                _string(string, "subn"),
                an_int(count, "subn", "count", 0),
            )
        )

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, Pattern):
            return unequal(other)
        return to_boolean(self._native == other._native)

    def __hash__(self) -> int:
        return hash(self._native)

    def __str__(self) -> str:
        return repr(self._native)


# `String.Template`'s refusal of a pattern holds it in its `args`.
_to_poop.register(re.Pattern, Pattern._of)


@final
class Match(Object, name="Match"):
    """Python's `re.Match`: what a search answers when it finds something.

    Its attributes are read-only attributes, as in Python (`m.pos`,
    `m.string`, `m.re`), and
    `m[g]` is `m.at(g)`, as indexing is on every POOP value.
    """

    __slots__ = ("_native", "_searched")

    _native: _NativeMatch
    _searched: object

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError("Match has no constructor — Re.search answers one")

    @classmethod
    def _of(cls, native: _NativeMatch, searched: object) -> Match:
        # `searched` is the value the program handed in, so `string()`
        # answers that very value, as Python's `m.string` does.
        match = object.__new__(cls)
        match._native = native
        match._searched = searched
        return match

    def group(self, *groups: Int | Str) -> object:
        wanted = [_group(g, "group") for g in groups]
        return to_poop(_answer(self._native.group, *wanted))

    def at(self, group: Int | Str) -> object:
        return to_poop(_answer(self._native.__getitem__, _group(group, "at")))

    def groups(self, default: object = None) -> Tuple:
        fill = cast("Object", none if _is_absent(default) else default)
        return Tuple(*(fill if g is None else _poop(g) for g in self._native.groups()))

    def groupdict(self, default: object = None) -> Dict:
        fill = cast("Object", none if _is_absent(default) else default)
        return Dict._wrapping(
            {
                Str(k): fill if v is None else _poop(v)
                for k, v in self._native.groupdict().items()
            }
        )

    def start(self, group: Int | Str | int = 0) -> Int:
        return Int(_answer(self._native.start, _group(group, "start")))

    def end(self, group: Int | Str | int = 0) -> Int:
        return Int(_answer(self._native.end, _group(group, "end")))

    def span(self, group: Int | Str | int = 0) -> Tuple:
        start, end = _answer(self._native.span, _group(group, "span"))
        return Tuple(Int(start), Int(end))

    def expand(self, template: Str) -> Str | Bytes:
        return _text(
            _answer(self._native.expand, _template(template, "expand", "template"))
        )

    @property
    def pos(self) -> Int:
        return Int(self._native.pos)

    @property
    def endpos(self) -> Int:
        return Int(self._native.endpos)

    @property
    def lastindex(self) -> Int | NoneClass:
        index = self._native.lastindex
        return none if index is None else Int(index)

    @property
    def lastgroup(self) -> Str | NoneClass:
        name = self._native.lastgroup
        return none if name is None else Str(name)

    @property
    def re(self) -> Pattern:
        return Pattern._of(self._native.re)

    @property
    def string(self) -> object:
        return self._searched

    def __str__(self) -> str:
        return repr(self._native)


@final
class Re(Object, name="Re"):
    """Python's `re`, as a class: `Re.IGNORECASE`, `Re.search("a+", "baa")`.

    Every documented name of Python 3.15's `re` but `RegexFlag`, whose flags
    are plain `int`s here, and the undocumented `Scanner`.
    `tests/test_types/test_re.py` holds the class to `dir(re)`, so a function
    a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    A = ASCII = Int(re.ASCII.value)
    DEBUG = Int(re.DEBUG.value)
    S = DOTALL = Int(re.DOTALL.value)
    I = IGNORECASE = Int(re.IGNORECASE.value)  # noqa: E741 — re's own name
    L = LOCALE = Int(re.LOCALE.value)
    M = MULTILINE = Int(re.MULTILINE.value)
    NOFLAG = Int(re.NOFLAG.value)
    U = UNICODE = Int(re.UNICODE.value)
    X = VERBOSE = Int(re.VERBOSE.value)

    Pattern = Pattern
    Match = Match
    PatternError = error = PatternError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Re has no instances — send its functions to the class, "
            'as in Re.search("a+", "baa")'
        )

    @staticmethod
    def compile(pattern: Str, flags: Int | int = 0) -> Pattern:
        return Pattern._of(
            _answer(re.compile, _pattern(pattern, "compile"), _flags(flags, "compile"))
        )

    @staticmethod
    def search(pattern: Str, string: Str, flags: Int | int = 0) -> Match | NoneClass:
        native = _answer(
            re.search,
            _pattern(pattern, "search"),
            _string(string, "search"),
            _flags(flags, "search"),
        )
        return _found(native, string)

    @staticmethod
    def match(pattern: Str, string: Str, flags: Int | int = 0) -> Match | NoneClass:
        native = _answer(
            re.match,
            _pattern(pattern, "match"),
            _string(string, "match"),
            _flags(flags, "match"),
        )
        return _found(native, string)

    @staticmethod
    def prefixmatch(
        pattern: Str, string: Str, flags: Int | int = 0
    ) -> Match | NoneClass:
        native = _answer(
            re.prefixmatch,
            _pattern(pattern, "prefixmatch"),
            _string(string, "prefixmatch"),
            _flags(flags, "prefixmatch"),
        )
        return _found(native, string)

    @staticmethod
    def fullmatch(pattern: Str, string: Str, flags: Int | int = 0) -> Match | NoneClass:
        native = _answer(
            re.fullmatch,
            _pattern(pattern, "fullmatch"),
            _string(string, "fullmatch"),
            _flags(flags, "fullmatch"),
        )
        return _found(native, string)

    @staticmethod
    def split(
        pattern: Str, string: Str, *, maxsplit: Int | int = 0, flags: Int | int = 0
    ) -> List:
        return _texts(
            _answer(
                re.split,
                _pattern(pattern, "split"),
                _string(string, "split"),
                maxsplit=an_int(maxsplit, "split", "maxsplit", 0),
                flags=_flags(flags, "split"),
            )
        )

    @staticmethod
    def findall(pattern: Str, string: Str, flags: Int | int = 0) -> List:
        return _texts(
            _answer(
                re.findall,
                _pattern(pattern, "findall"),
                _string(string, "findall"),
                _flags(flags, "findall"),
            )
        )

    @staticmethod
    def finditer(pattern: Str, string: Str, flags: Int | int = 0) -> MatchIterator:
        natives = _answer(
            re.finditer,
            _pattern(pattern, "finditer"),
            _string(string, "finditer"),
            _flags(flags, "finditer"),
        )
        return MatchIterator(map(partial(Match._of, searched=string), natives))

    @staticmethod
    def sub(
        pattern: Str,
        repl: object,
        string: Str,
        *,
        count: Int | int = 0,
        flags: Int | int = 0,
    ) -> Str | Bytes:
        return _text(
            _answer(
                re.sub,
                _pattern(pattern, "sub"),
                _replacement(repl, "sub", string),
                _string(string, "sub"),
                count=an_int(count, "sub", "count", 0),
                flags=_flags(flags, "sub"),
            )
        )

    @staticmethod
    def subn(
        pattern: Str,
        repl: object,
        string: Str,
        *,
        count: Int | int = 0,
        flags: Int | int = 0,
    ) -> Tuple:
        return to_poop(
            _answer(
                re.subn,
                _pattern(pattern, "subn"),
                _replacement(repl, "subn", string),
                _string(string, "subn"),
                count=an_int(count, "subn", "count", 0),
                flags=_flags(flags, "subn"),
            )
        )

    @staticmethod
    def escape(pattern: Str) -> Str | Bytes:
        return _text(re.escape(_template(pattern, "escape", "pattern")))

    @staticmethod
    def purge() -> NoneClass:
        re.purge()
        return none
