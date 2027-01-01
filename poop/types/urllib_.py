"""`Urllib`, the injected class that mirrors Python's `urllib` package.

Built as `Math` is
(`doc/adr/0138-urllib-is-an-injected-class-and-urllib-parse-its-attribute.md`):
`urllib` is a package whose modules a Python program reads as attributes,
`urllib.parse.quote(s)`, so each mirrored module is a class held as an
attribute of `Urllib`, and its functions are messages of that class, under
their names and with their parameters. Python's `str` has none of them, so
none is a message of the text.

`urllib.parse`'s results are named tuples in Python. Here they are POOP named
tuples, whose fields are attributes (ADR 113), with `username`, `password`,
`hostname` and `port` as attributes too, since Python's are properties
(ADR 114), and `geturl`, `encode` and `decode` as messages.
"""

import urllib.parse
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import BUFFERS, Buffer, _faithful
from poop.types._sentinel import MISSING
from poop.types._taken import entered, entries_of, listed, walked
from poop.types._unequal import programs_own
from poop.types._unwrap import _is_absent
from poop.types.list import List
from poop.types.named_tuple import _NamedTuple, namedtuple
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.urllib_openers import RequestModule
from poop.types.urllib_request import ErrorModule, RobotParserModule

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.bytes import Bytes
    from poop.types.dict import Dict

# Gradual on purpose: typeshed's `urllib.parse` overloads every function on
# `str` against `bytes`, and which one a POOP value holds is known only when it
# runs.
_parse: Any = urllib.parse


# What `urllib.parse` reads as `bytes` beyond a `bytes`, by function: it asks
# some for a `decode`, some for an `isinstance`, and a cached one for a hash.
_BYTES_LIKE_TEXT: dict[str, tuple[type, ...]] = {
    "quote": (bytearray,),
    "quote_plus": (bytearray,),
    "quote_from_bytes": (bytearray,),
    "urlparse": (bytearray,),
    "urljoin": (bytearray,),
    "urldefrag": (bytearray,),
    "urlunparse": (bytearray,),
    "parse_qs": (bytearray, memoryview),
    "parse_qsl": (bytearray, memoryview),
    "safe": BUFFERS,
}


def _text(value: object, selector: str, role: str) -> str | bytes:
    """The raw `str` or `bytes` behind a URL or a piece of one, or POOP's refusal.

    Left to `urllib.parse`, an `int` would answer `'int' object has no
    attribute 'decode'`, naming a method the program never sent.
    """
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    kinds = _BYTES_LIKE_TEXT.get(
        role if role in {"safe", "separator"} else selector, ()
    )
    if isinstance(raw, kinds):
        return bytes(cast("Buffer", raw))
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a bytes, "
        f"got {article(type(value).__name__)}"
    )


def _a_str(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, got {article(type(value).__name__)}"
    )


def _pairs(value: object) -> object:
    """A query: a mapping, or a sequence of pairs, as Python's values."""
    if (entries := entered(value)) is not None:
        return entries
    pairs = listed(value)
    return to_python(value) if pairs is None else [to_python(pair) for pair in pairs]


def _written(value: object, *, doseq: bool) -> object:
    """A key or a value as `urlencode` writes it: `bytes`, or its `str`.

    With `doseq` a value that is no text and has a length is one per element.
    """
    native = to_python(value)
    if isinstance(native, bytes) or (doseq and isinstance(native, str)):
        return native
    if doseq and hasattr(native, "__len__"):
        return [_written(each, doseq=False) for each in cast("Any", value)]
    return str(value)


def _query(value: object, *, doseq: bool) -> object:
    """`_pairs`, each key and value as it will read in the query."""
    if programs_own(type(value), "items"):
        # Python sends `items` to whatever answers it, and walks the answer.
        value = List(*cast("Any", value).items())
    entries = entries_of(value)
    pairs = listed(value) if entries is None else entries.items()
    if pairs is None:
        return to_python(value)
    taken = []
    for pair in pairs:
        if not isinstance(pair, (tuple, Tuple, List)) or len(pair) != 2:
            return _pairs(value)
        key, held = pair
        taken.append((_written(key, doseq=False), _written(held, doseq=doseq)))
    return taken


def _option(value: object) -> object:
    """A keyword as `urllib.parse` reads it: absent is its own default."""
    return None if _is_absent(value) else to_python(value)


def _answer(fn: Callable[..., object], *args: object, **kwargs: object) -> object:
    # `urllib.parse`'s own refusals (`Cannot mix str and non-str arguments`,
    # `Port out of range 0-65535`, `bad query field: 'a'`) name nothing POOP
    # forbids, so only the class changes, to the mirror `except_` catches.
    try:
        native = fn(*args, **kwargs)
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    return _result(native)


def _components(value: object, selector: str) -> tuple[object, ...]:
    if isinstance(value, _ResultMixin):
        return value._native()
    if (parts := walked(value)) is not None:
        return tuple(map(to_python, parts))
    raise mirrors.TypeError(
        f"#{selector} expects a tuple or a list of a URL's parts, "
        f"got {article(type(value).__name__)}"
    )


class _ResultMixin:
    """What every result of `urllib.parse` answers beyond its fields."""

    __slots__ = ()
    _native_type: type
    # Whether the URL was split with `missing_as_none`, which `geturl` and
    # `urlunsplit` read. Unset on one a program built, as in Python.
    _keep_empty: bool

    def _native(self) -> Any:  # noqa: ANN401 — one of six named tuples
        native: Any = self._native_type(
            *(to_python(i) for i in cast("_NamedTuple", self)._items)
        )
        if hasattr(self, "_keep_empty"):
            native._keep_empty = self._keep_empty
        return native


class _NetlocMixin(_ResultMixin):
    """The attributes Python computes from a parsed or split URL's `netloc`."""

    __slots__ = ()

    @property
    def username(self) -> object:
        return to_poop(self._native().username)

    @property
    def password(self) -> object:
        return to_poop(self._native().password)

    @property
    def hostname(self) -> object:
        return to_poop(self._native().hostname)

    @property
    def port(self) -> object:
        try:
            return to_poop(self._native().port)
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrored_value_error(exc) from None


def _encoding(value: object, selector: str, default: str) -> str:
    return default if _is_absent(value) else _a_str(value, selector, "encoding")


def _encoder(cls_name: str) -> Callable[..., object]:
    def encode(
        self: _ResultMixin, encoding: object = None, errors: object = None
    ) -> object:
        return _answer(
            self._native().encode,
            _encoding(encoding, "encode", "ascii"),
            _encoding(errors, "encode", "strict"),
        )

    encode.__qualname__ = f"{cls_name}.encode"
    return encode


def _decoder(cls_name: str) -> Callable[..., object]:
    def decode(
        self: _ResultMixin, encoding: object = None, errors: object = None
    ) -> object:
        return _answer(
            self._native().decode,
            _encoding(encoding, "decode", "ascii"),
            _encoding(errors, "decode", "strict"),
        )

    decode.__qualname__ = f"{cls_name}.decode"
    return decode


def _geturl(cls_name: str) -> Callable[..., object]:
    # Built per class, so that a wrong call names the result's class, as
    # CPython names it, and never the mixin.
    def geturl(self: _ResultMixin) -> object:
        return to_poop(self._native().geturl())

    geturl.__qualname__ = f"{cls_name}.geturl"
    return geturl


def _replacer(cls_name: str) -> Callable[..., object]:
    base: Any = vars(_NamedTuple)["replace"]

    def replace(self: _ResultMixin, /, **changes: Object) -> object:
        made: Any = base.__get__(self, type(self))(**changes)
        if hasattr(self, "_keep_empty"):
            made._keep_empty = self._keep_empty
        return made

    replace.__qualname__ = f"{cls_name}.replace"
    return replace


def _result_class(name: str, fields: str, mixin: type, native: type) -> type:
    base = namedtuple(Str(name), Str(fields))
    # A `str` result encodes to its `bytes` twin and a `bytes` one decodes
    # back, as in Python.
    selector = "decode" if name.endswith("Bytes") else "encode"
    coder = _decoder(name) if selector == "decode" else _encoder(name)
    return type(base)(
        name,
        (mixin, base),
        {
            "__slots__": ("_keep_empty",),
            "_native_type": native,
            selector: coder,
            "geturl": _geturl(name),
            "replace": _replacer(name),
        },
        name=name,
    )


DefragResult = _result_class(
    "DefragResult", "url fragment", _ResultMixin, urllib.parse.DefragResult
)
ParseResult = _result_class(
    "ParseResult",
    "scheme netloc path params query fragment",
    _NetlocMixin,
    urllib.parse.ParseResult,
)
SplitResult = _result_class(
    "SplitResult",
    "scheme netloc path query fragment",
    _NetlocMixin,
    urllib.parse.SplitResult,
)
DefragResultBytes = _result_class(
    "DefragResultBytes", "url fragment", _ResultMixin, urllib.parse.DefragResultBytes
)
ParseResultBytes = _result_class(
    "ParseResultBytes",
    "scheme netloc path params query fragment",
    _NetlocMixin,
    urllib.parse.ParseResultBytes,
)
SplitResultBytes = _result_class(
    "SplitResultBytes",
    "scheme netloc path query fragment",
    _NetlocMixin,
    urllib.parse.SplitResultBytes,
)

_RESULTS: dict[type, type] = {
    urllib.parse.DefragResult: DefragResult,
    urllib.parse.ParseResult: ParseResult,
    urllib.parse.SplitResult: SplitResult,
    urllib.parse.DefragResultBytes: DefragResultBytes,
    urllib.parse.ParseResultBytes: ParseResultBytes,
    urllib.parse.SplitResultBytes: SplitResultBytes,
}


def _result(native: object) -> object:
    cls = _RESULTS.get(type(native))
    if cls is None:
        return to_poop(native)
    made: Any = cls(*(to_poop(item) for item in cast("tuple[object, ...]", native)))
    if hasattr(native, "_keep_empty"):
        made._keep_empty = native._keep_empty
    return made


def _empties(value: object, name: str) -> dict[str, object]:
    """`missing_as_none` or `keep_empty`, when a program gives it."""
    return {} if value is MISSING else {name: bool(to_python(value))}


def _quote_via(value: object) -> Callable[..., object]:
    if _is_absent(value):
        return urllib.parse.quote_plus
    if not callable(value):
        raise mirrors.TypeError(
            "#urlencode's quote_via must be a block, "
            f"got {article(type(value).__name__)}"
        )
    block = value

    def via(string: object, safe: object, encoding: object, errors: object) -> object:
        answer = block(
            to_poop(string), to_poop(safe), to_poop(encoding), to_poop(errors)
        )
        return to_python(answer)

    return via


@final
class Parse(Object, name="Urllib.parse"):
    """Python's `urllib.parse`, as a class: `Urllib.parse.quote("a b")`.

    Every name in Python 3.15's `urllib.parse.__all__`.
    `tests/test_types/test_urllib.py` holds the class to it, so a function a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Urllib.parse has no instances — send its functions to it, "
            'as in Urllib.parse.quote("a b")'
        )

    DefragResult = DefragResult
    ParseResult = ParseResult
    SplitResult = SplitResult
    DefragResultBytes = DefragResultBytes
    ParseResultBytes = ParseResultBytes
    SplitResultBytes = SplitResultBytes

    @staticmethod
    def urlparse(
        url: Str | Bytes,
        scheme: object = None,
        allow_fragments: object = True,
        *,
        missing_as_none: object = MISSING,
    ) -> object:
        return _answer(
            _parse.urlparse,
            _text(url, "urlparse", "url"),
            None if _is_absent(scheme) else _text(scheme, "urlparse", "scheme"),
            bool(to_python(allow_fragments)),
            **_empties(missing_as_none, "missing_as_none"),
        )

    @staticmethod
    def urlsplit(
        url: Str | Bytes,
        scheme: object = None,
        allow_fragments: object = True,
        *,
        missing_as_none: object = MISSING,
    ) -> object:
        return _answer(
            _parse.urlsplit,
            _text(url, "urlsplit", "url"),
            None if _is_absent(scheme) else _text(scheme, "urlsplit", "scheme"),
            bool(to_python(allow_fragments)),
            **_empties(missing_as_none, "missing_as_none"),
        )

    @staticmethod
    def urlunparse(components: Object, *, keep_empty: object = MISSING) -> object:
        return _answer(
            _parse.urlunparse,
            _components(components, "urlunparse"),
            **_empties(keep_empty, "keep_empty"),
        )

    @staticmethod
    def urlunsplit(components: Object, *, keep_empty: object = MISSING) -> object:
        return _answer(
            _parse.urlunsplit,
            _components(components, "urlunsplit"),
            **_empties(keep_empty, "keep_empty"),
        )

    @staticmethod
    def urljoin(
        base: Str | Bytes, url: Str | Bytes, allow_fragments: object = True
    ) -> object:
        return _answer(
            _parse.urljoin,
            _text(base, "urljoin", "base"),
            _text(url, "urljoin", "url"),
            bool(to_python(allow_fragments)),
        )

    @staticmethod
    def urldefrag(url: Str | Bytes, *, missing_as_none: object = MISSING) -> object:
        return _answer(
            _parse.urldefrag,
            _text(url, "urldefrag", "url"),
            **_empties(missing_as_none, "missing_as_none"),
        )

    @staticmethod
    def urlencode(  # noqa: PLR0913, PLR0917 — Python's own six parameters
        query: Object,
        doseq: object = False,
        safe: object = "",
        encoding: object = None,
        errors: object = None,
        quote_via: object = None,
    ) -> Str:
        return cast(
            "Str",
            _answer(
                _parse.urlencode,
                _query(query, doseq=bool(to_python(doseq))),
                bool(to_python(doseq)),
                _text(safe, "urlencode", "safe"),
                _option(encoding),
                _option(errors),
                _quote_via(quote_via),
            ),
        )

    @staticmethod
    def parse_qs(  # noqa: PLR0913, PLR0917 — Python's own seven parameters
        qs: Str,
        keep_blank_values: object = False,
        strict_parsing: object = False,
        encoding: object = "utf-8",
        errors: object = "replace",
        max_num_fields: object = None,
        separator: object = "&",
    ) -> Dict:
        return cast(
            "Dict",
            _answer(
                _parse.parse_qs,
                _text(qs, "parse_qs", "qs"),
                bool(to_python(keep_blank_values)),
                bool(to_python(strict_parsing)),
                _a_str(encoding, "parse_qs", "encoding"),
                _a_str(errors, "parse_qs", "errors"),
                _option(max_num_fields),
                _text(separator, "parse_qs", "separator"),
            ),
        )

    @staticmethod
    def parse_qsl(  # noqa: PLR0913, PLR0917 — Python's own seven parameters
        qs: Str,
        keep_blank_values: object = False,
        strict_parsing: object = False,
        encoding: object = "utf-8",
        errors: object = "replace",
        max_num_fields: object = None,
        separator: object = "&",
    ) -> List:
        return cast(
            "List",
            _answer(
                _parse.parse_qsl,
                _text(qs, "parse_qsl", "qs"),
                bool(to_python(keep_blank_values)),
                bool(to_python(strict_parsing)),
                _a_str(encoding, "parse_qsl", "encoding"),
                _a_str(errors, "parse_qsl", "errors"),
                _option(max_num_fields),
                _text(separator, "parse_qsl", "separator"),
            ),
        )

    @staticmethod
    def quote(
        string: Str, safe: object = "/", encoding: object = None, errors: object = None
    ) -> Str:
        return cast(
            "Str",
            _answer(
                _parse.quote,
                _text(string, "quote", "string"),
                _text(safe, "quote", "safe"),
                _option(encoding),
                _option(errors),
            ),
        )

    @staticmethod
    def quote_plus(
        string: Str, safe: object = "", encoding: object = None, errors: object = None
    ) -> Str:
        return cast(
            "Str",
            _answer(
                _parse.quote_plus,
                _text(string, "quote_plus", "string"),
                _text(safe, "quote_plus", "safe"),
                _option(encoding),
                _option(errors),
            ),
        )

    @staticmethod
    def quote_from_bytes(bs: Bytes, safe: object = "/") -> Str:
        raw = _faithful(bs)
        if not isinstance(raw, bytes | bytearray):
            raise mirrors.TypeError(
                f"#quote_from_bytes's bs must be a bytes, got {article(type(bs).__name__)}"
            )
        return cast(
            "Str",
            _answer(
                _parse.quote_from_bytes, raw, _text(safe, "quote_from_bytes", "safe")
            ),
        )

    @staticmethod
    def unquote(
        string: Str, encoding: object = "utf-8", errors: object = "replace"
    ) -> object:
        return _answer(
            _parse.unquote,
            _text(string, "unquote", "string"),
            _option(encoding),
            _option(errors),
        )

    @staticmethod
    def unquote_plus(
        string: Str, encoding: object = "utf-8", errors: object = "replace"
    ) -> Str:
        return cast(
            "Str",
            _answer(
                _parse.unquote_plus,
                _a_str(string, "unquote_plus", "string"),
                _option(encoding),
                _option(errors),
            ),
        )

    @staticmethod
    def unquote_to_bytes(string: Str) -> Bytes:
        return cast(
            "Bytes",
            _answer(
                _parse.unquote_to_bytes, _text(string, "unquote_to_bytes", "string")
            ),
        )


@final
class Urllib(Object, name="Urllib"):
    """Python's `urllib` package, as a class: its modules are attributes.

    `Urllib.parse` is `urllib.parse`; `request`, `error` and `robotparser`
    reach the network (ADR 139).
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Urllib has no instances — send its modules' functions to them, "
            'as in Urllib.parse.quote("a b")'
        )

    parse = Parse
    request = RequestModule
    error = ErrorModule
    robotparser = RobotParserModule
