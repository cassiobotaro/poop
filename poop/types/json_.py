"""`Json`, the injected class that mirrors Python's `json` module.

The third stdlib module a program reaches
(`doc/adr/0100-json-is-an-injected-class-mirroring-the-json-module.md`),
built as `Math` and `Random` are: its functions are messages of the class,
under `json`'s names and with `json`'s parameters. `JSONEncoder` and
`JSONDecoder` are classes a program builds or subclasses, and `cls=` hands
`dumps`, `loads`, `dump` and `load` one of its own
(`doc/adr/0246-json-writes-files-and-takes-a-program-s-coder.md`).
"""

import json
import json.decoder
from typing import TYPE_CHECKING, Any, ClassVar, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._bridge import to_poop
from poop.types._conversion import whole_of
from poop.types._error_fields import built
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._taken import walked
from poop.types._unequal import programs_own
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import Boolean
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.dict import Dict
from poop.types.exceptions import PoopExcMeta, module_mirror, poop_class_of
from poop.types.float import Float
from poop.types.frozen_dict import FrozenDict
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import NoneClass, none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    import re
    from collections.abc import Callable

    type Absent = NoneClass | None
    type Flag = Boolean | bool


# `json.JSONDecodeError` is a `ValueError`, so its mirror is built under
# `ValueError`'s, as `Statistics.StatisticsError` is: `except_(ValueError, …)`
# catches it, as `except ValueError` does. It is reached as
# `Json.JSONDecodeError`, never as a bare name, so it stays out of `MIRRORS`.
# It keeps `json`'s constructor, `(msg, doc, pos)`, as Python's does, with the
# three unwrapped: `json` counts lines in `doc` up to `pos`.
def _decode_error(msg: object, doc: object, pos: object) -> json.JSONDecodeError:
    return json.JSONDecodeError(
        a_text(msg, "JSONDecodeError", "msg", ""),
        a_text(doc, "JSONDecodeError", "doc", ""),
        an_int(pos, "JSONDecodeError", "pos"),
    )


JSONDecodeError = module_mirror(
    json.JSONDecodeError,
    "ValueError",
    built(
        json.JSONDecodeError,
        "msg",
        "doc",
        "pos",
        "lineno",
        "colno",
        build=_decode_error,
    ),
)


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _encodable(value: object, inside: set[int] | None) -> object:
    """`value` as the natives `json` encodes, or the POOP object it is.

    POOP's wrappers do not subclass the natives, so `json` would hand every
    one of them to `default`. Anything with no JSON form is left as it is, and
    `json` hands it to `default` as the POOP object the program holds.

    `inside` is the ids of the containers being walked: a list that holds
    itself is refused in `json`'s sentence. `None` is `check_circular=False`,
    and a cycle is walked until the stack gives out, as `json` walks it.
    """
    match value:
        case NoneClass():
            return None
        case Boolean():
            return bool(value)
        case Int() | Float() | Str():
            return value._value
        case List() | Tuple() | Dict() | FrozenDict():
            if inside is None:
                return _contents(value, inside)
            if id(value) in inside:
                raise mirrors.ValueError("Circular reference detected")
            inside.add(id(value))
            try:
                return _contents(value, inside)
            finally:
                inside.discard(id(value))
        case _:
            return value


def _contents(
    value: List | Tuple | Dict | FrozenDict, inside: set[int] | None
) -> object:
    """A container's elements as natives, in the container's own shape."""
    if isinstance(value, (Dict, FrozenDict)):
        # Python asks a subclass for its `items`, and iterates a list's.
        pairs = value.items() if programs_own(type(value), "items") else None
        entries = value._data.items() if pairs is None else map(tuple, pairs)
        return {_encodable(k, inside): _encodable(v, inside) for k, v in entries}
    own = programs_own(type(value), "__iter__")
    items = [_encodable(item, inside) for item in (value if own else value._items)]
    return items if isinstance(value, List) else tuple(items)


def _unencodable(value: object) -> Never:
    # `json`'s own sentence, which names the type of what it met: here that is
    # the POOP object, so the name is POOP's (`set`, `range`, `Point`).
    raise mirrors.TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(f"#{selector}'s {role} must be a bool, got {_kind(value)}")


def _block(value: object, selector: str, role: str) -> Callable[..., object] | None:
    if _is_absent(value):
        return None
    if callable(value):
        return value
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a block, got {_kind(value)} — "
        f"write .{selector}(…, {role}=lambda item: …)"
    )


def _indent(value: object, selector: str = "dumps") -> int | str | None:
    if _is_absent(value):
        return None
    if isinstance(value, Str):
        return value._value
    width = whole_of(value)
    if width is not MISSING:
        return width
    raise mirrors.TypeError(
        f"#{selector}'s indent must be none, an int or a str, got {_kind(value)}"
    )


def _separators(value: object, selector: str = "dumps") -> tuple[str, str] | None:
    if _is_absent(value):
        return None
    pair = list(walked(value) or ())
    if len(pair) == 2:
        item, key = pair
        if isinstance(item, Str) and isinstance(key, Str):
            return item._value, key._value
    raise mirrors.TypeError(
        f"#{selector}'s separators must be a pair of str, got {_kind(value)}"
    )


def _separator(value: object, role: str) -> str:
    if isinstance(value, Str):
        return value._value
    raise mirrors.TypeError(f"a JSONEncoder's {role} must be a str, got {_kind(value)}")


def _text(value: object) -> str | bytes:
    if isinstance(value, (Str, Bytes)):
        return value._value
    if isinstance(value, ByteArray):
        return bytes(value._value)
    raise mirrors.TypeError(
        f"#loads expects a str, a bytes or a bytearray, got {_kind(value)}"
    )


def _decoded(value: object) -> str:
    """The text `loads` decodes, bytes read in the encoding `json` detects."""
    text = _text(value)
    if isinstance(text, str):
        return text
    return _answer(text.decode, json.detect_encoding(text), "surrogatepass")


def _a_str(value: object, selector: str) -> str:
    if isinstance(value, Str):
        return value._value
    raise mirrors.TypeError(
        f"#{selector} expects a str, got {_kind(value)} — "
        "#loads also takes bytes and a bytearray"
    )


def _hook(
    block: Callable[..., object] | None,
) -> Callable[[object], object] | None:
    """`block`, called with a POOP value where `json` calls it with a native.

    Its answer is kept as it is: `to_poop` on the decoded whole leaves a POOP
    value unchanged, so what the block answered is what the program finds.
    """
    if block is None:
        return None
    return lambda native: block(to_poop(native))


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with `json`'s refusals raised as their mirrors.

    `json`'s sentences name the text or the value at fault and no construct
    POOP forbids, so they pass through unchanged (ADR 38). A malformed text
    is raised as `Json.JSONDecodeError`, a `ValueError` as it is in Python.
    """
    try:
        return fn(*args, **kwargs)
    except json.JSONDecodeError as exc:
        reraise_programs_own(exc)
        raise JSONDecodeError(exc.msg, exc.doc, exc.pos) from None
    except (ValueError, TypeError, RecursionError) as exc:
        # A mirror's `isinstance` answers for the native it mirrors, so only
        # the exception's own class tells a block's refusal, already the
        # program's, from one of `json`'s.
        # A `UnicodeDecodeError` from bytes that are no text is CPython's own,
        # and its mirror matches it as it is (ADR 214).
        if isinstance(type(exc), PoopExcMeta) or isinstance(exc, UnicodeError):
            raise
        raise poop_class_of(exc)(str(exc)) from None


class _Chunks(_IteratorBase[Str], name="iterencode"):
    """The pieces of text `JSONEncoder.iterencode` answers.

    Python answers a generator, a word POOP does not use (`no_yield`), so the
    iterator is named after the message that made it, as `Difflib`'s are.
    """

    __slots__ = ()

    def __init__(self, natives: Any) -> None:  # noqa: ANN401 — json's generator
        super().__init__(Str(native) for native in natives)


class JSONEncoder(Object, name="JSONEncoder"):
    """Python's `json.JSONEncoder`: `Json.JSONEncoder(indent=2).encode(x)`.

    A program subclasses it and answers `default` for the values JSON has no
    form for, as in Python, then hands the class to `Json.dumps(x, cls=…)`.
    The settings are attributes of the instance, as Python sets them, and are
    read each time it encodes.
    """

    __slots__ = (
        "__weakref__",
        "_default",
        "_item_separator",
        "_key_separator",
        "allow_nan",
        "check_circular",
        "ensure_ascii",
        "indent",
        "skipkeys",
        "sort_keys",
    )

    _kept_on_the_object: ClassVar[frozenset[str]] = frozenset(
        {"item_separator", "key_separator"}
    )

    _default: Callable[..., object] | None
    _item_separator: object
    _key_separator: object

    def __init__(  # noqa: PLR0913 — json.JSONEncoder's own parameters
        self,
        *,
        skipkeys: object = False,
        ensure_ascii: object = True,
        check_circular: object = True,
        allow_nan: object = True,
        sort_keys: object = False,
        indent: object = None,
        separators: object = None,
        default: object = None,
    ) -> None:
        self.skipkeys = to_poop(skipkeys)
        self.ensure_ascii = to_poop(ensure_ascii)
        self.check_circular = to_poop(check_circular)
        self.allow_nan = to_poop(allow_nan)
        self.sort_keys = to_poop(sort_keys)
        self.indent = to_poop(indent)
        pair = _separators(separators, "JSONEncoder")
        if pair is not None:
            self.item_separator, self.key_separator = Str(pair[0]), Str(pair[1])
        elif not _is_absent(indent):
            self.item_separator = Str(",")
        # Python sets a `default` given here on the instance, over the class's
        # method; `iterencode` asks it first, as Python's lookup would.
        self._default = _block(default, "JSONEncoder", "default")

    @property
    def item_separator(self) -> object:
        return getattr(self, "_item_separator", Str(json.JSONEncoder.item_separator))

    @item_separator.setter
    def item_separator(self, value: object) -> None:
        self._item_separator = value

    @property
    def key_separator(self) -> object:
        return getattr(self, "_key_separator", Str(json.JSONEncoder.key_separator))

    @key_separator.setter
    def key_separator(self, value: object) -> None:
        self._key_separator = value

    def default(self, o: object) -> object:
        _unencodable(o)

    def encode(self, o: object) -> Str:
        # Text is encoded on its own, not through `iterencode`, as Python does.
        chunks = self._chunks(o) if isinstance(o, Str) else self.iterencode(o)
        return Str("".join(_separator(chunk, "iterencode's piece") for chunk in chunks))

    def iterencode(self, o: object, _one_shot: object = False) -> _Chunks:
        return self._chunks(o)

    def _chunks(self, o: object) -> _Chunks:
        circular = _flag(self.check_circular, "JSONEncoder", "check_circular")

        answer = getattr(self, "_default", None) or self.default

        def fallback(value: object) -> object:
            return _encodable(answer(value), set() if circular else None)

        native = json.JSONEncoder(
            skipkeys=_flag(self.skipkeys, "JSONEncoder", "skipkeys"),
            ensure_ascii=_flag(self.ensure_ascii, "JSONEncoder", "ensure_ascii"),
            check_circular=circular,
            allow_nan=_flag(self.allow_nan, "JSONEncoder", "allow_nan"),
            sort_keys=_flag(self.sort_keys, "JSONEncoder", "sort_keys"),
            indent=_indent(self.indent, "JSONEncoder"),
            separators=(
                _separator(self.item_separator, "item_separator"),
                _separator(self.key_separator, "key_separator"),
            ),
            default=fallback,
        )
        encodable = _encodable(o, set() if circular else None)
        # Encoded whole here, so a refusal is raised by `iterencode` itself, as
        # Python's one-shot encoding raises it, and not by the first `next`.
        return _Chunks(_answer(lambda: list(native.iterencode(encodable))))

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


_WHITESPACE = json.decoder.WHITESPACE  # ty: ignore[missing-attribute]

# `JSONDecoder`'s hooks, in `json`'s order, as attributes of the instance.
_HOOKS = (
    "object_hook",
    "parse_float",
    "parse_int",
    "parse_constant",
    "object_pairs_hook",
    "array_hook",
)


class JSONDecoder(Object, name="JSONDecoder"):
    """Python's `json.JSONDecoder`: `Json.JSONDecoder().decode("[1]")`.

    A program subclasses it, as in Python, and hands the class to
    `Json.loads(s, cls=…)`. The hooks are attributes of the instance, read
    each time it decodes.
    """

    __slots__ = ("__weakref__", *_HOOKS, "strict")

    def __init__(  # noqa: PLR0913 — json.JSONDecoder's own parameters
        self,
        *,
        object_hook: object = None,
        parse_float: object = None,
        parse_int: object = None,
        parse_constant: object = None,
        strict: object = True,
        object_pairs_hook: object = None,
        array_hook: object = None,
    ) -> None:
        given = {
            "object_hook": object_hook,
            "parse_float": parse_float,
            "parse_int": parse_int,
            "parse_constant": parse_constant,
            "object_pairs_hook": object_pairs_hook,
            "array_hook": array_hook,
        }
        for role, value in given.items():
            _block(value, "JSONDecoder", role)
            setattr(self, role, to_poop(value))
        self.strict = to_poop(strict)

    def _native(self) -> json.JSONDecoder:
        hooks = {
            role: wrapped
            for role in _HOOKS
            if (wrapped := _hook(_block(getattr(self, role), "JSONDecoder", role)))
            is not None
        }
        return json.JSONDecoder(
            strict=_flag(self.strict, "JSONDecoder", "strict"), **hooks
        )

    def decode(self, s: object) -> object:
        text = _a_str(s, "decode")
        # `[ \t\n\r]*` matches everywhere, if only the empty string.
        start = cast("re.Match[str]", _WHITESPACE.match(text, 0))
        answer = self.raw_decode(s, start.end())
        if not isinstance(answer, Tuple) or len(answer._items) != 2:
            raise mirrors.TypeError(
                f"#raw_decode must answer a pair, got {_kind(answer)}"
            )
        value, end = answer._items
        at = an_int(end, "raw_decode", "the end")
        at = cast("re.Match[str]", _WHITESPACE.match(text, at)).end()
        if at != len(text):
            raise JSONDecodeError("Extra data", text, at)
        return value

    def raw_decode(self, s: object, idx: object = 0) -> Tuple:
        native = self._native()
        value, end = _answer(
            native.raw_decode, _a_str(s, "raw_decode"), an_int(idx, "raw_decode", "idx")
        )
        return Tuple(to_poop(value), Int(end))

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


def _encoder_options(  # noqa: PLR0913, PLR0917 — json.dumps's own parameters
    skipkeys: object,
    ensure_ascii: object,
    check_circular: object,
    allow_nan: object,
    indent: object,
    separators: object,
    default: object,
    sort_keys: object,
) -> dict[str, object]:
    return {
        "skipkeys": skipkeys,
        "ensure_ascii": ensure_ascii,
        "check_circular": check_circular,
        "allow_nan": allow_nan,
        "indent": indent,
        "separators": separators,
        "default": default,
        "sort_keys": sort_keys,
    }


def _made(cls: object, options: dict[str, object]) -> object:
    """`cls(**options)`, with the options as POOP values, as a program reads them."""
    maker: Any = cls
    return maker(**{name: to_poop(value) for name, value in options.items()})


@final
class Json(Object, name="Json"):
    """Python's `json`, as a class: `Json.dumps([1, 2])`, `Json.loads("[1]")`.

    Every name in `json.__all__`, with every parameter of theirs.
    `JSONEncoder`, `JSONDecoder` and `JSONDecodeError` are attributes, as in
    Python; `dump` writes to and `load` reads from any object that answers
    `write` or `read`, as Python's do. `tests/test_types/test_json.py` holds
    the class to `json.__all__`.
    """

    __slots__ = ()

    JSONDecodeError = JSONDecodeError
    JSONEncoder = JSONEncoder
    JSONDecoder = JSONDecoder

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Json has no instances — send its functions to the class, "
            "as in Json.dumps([1, 2])"
        )

    @staticmethod
    def dumps(  # noqa: PLR0913 — json.dumps's own parameters
        obj: object,
        *,
        skipkeys: Flag = False,
        ensure_ascii: Flag = True,
        check_circular: Flag = True,
        allow_nan: Flag = True,
        cls: object = None,
        indent: Int | Str | Absent = None,
        separators: List | Tuple | Absent = None,
        default: object = None,
        sort_keys: Flag = False,
        **kw: object,
    ) -> object:
        if not _is_absent(cls) or kw:
            options = _encoder_options(
                skipkeys,
                ensure_ascii,
                check_circular,
                allow_nan,
                indent,
                separators,
                default,
                sort_keys,
            )
            encoder: Any = _made(JSONEncoder if _is_absent(cls) else cls, options | kw)
            return encoder.encode(obj)
        block = _block(default, "dumps", "default")
        circular = _flag(check_circular, "dumps", "check_circular")

        def fallback(value: object) -> object:
            if block is None:
                _unencodable(value)
            return _encodable(block(value), set() if circular else None)

        return Str(
            _answer(
                json.dumps,
                _encodable(obj, set() if circular else None),
                skipkeys=_flag(skipkeys, "dumps", "skipkeys"),
                ensure_ascii=_flag(ensure_ascii, "dumps", "ensure_ascii"),
                check_circular=circular,
                allow_nan=_flag(allow_nan, "dumps", "allow_nan"),
                indent=_indent(indent),
                separators=_separators(separators),
                default=fallback,
                sort_keys=_flag(sort_keys, "dumps", "sort_keys"),
            )
        )

    @staticmethod
    def dump(  # noqa: PLR0913 — json.dump's own parameters
        obj: object,
        fp: object,
        *,
        skipkeys: Flag = False,
        ensure_ascii: Flag = True,
        check_circular: Flag = True,
        allow_nan: Flag = True,
        cls: object = None,
        indent: Int | Str | Absent = None,
        separators: List | Tuple | Absent = None,
        default: object = None,
        sort_keys: Flag = False,
        **kw: object,
    ) -> NoneClass:
        """Each piece the encoder answers, sent to `fp` as `write`, as in Python."""
        options = _encoder_options(
            skipkeys,
            ensure_ascii,
            check_circular,
            allow_nan,
            indent,
            separators,
            default,
            sort_keys,
        )
        encoder: Any = _made(JSONEncoder if _is_absent(cls) else cls, options | kw)
        writer: Any = fp
        for chunk in encoder.iterencode(obj):
            writer.write(chunk)
        return none

    @staticmethod
    def loads(  # noqa: PLR0913 — json.loads's own parameters
        s: Str | Bytes | ByteArray,
        *,
        cls: object = None,
        object_hook: object = None,
        parse_float: object = None,
        parse_int: object = None,
        parse_constant: object = None,
        object_pairs_hook: object = None,
        array_hook: object = None,
        **kw: object,
    ) -> object:
        hooks = {
            "object_hook": object_hook,
            "parse_float": parse_float,
            "parse_int": parse_int,
            "parse_constant": parse_constant,
            "object_pairs_hook": object_pairs_hook,
            "array_hook": array_hook,
        }
        if not _is_absent(cls) or kw:
            text = _decoded(s)
            given = {role: hook for role, hook in hooks.items() if not _is_absent(hook)}
            decoder: Any = _made(JSONDecoder if _is_absent(cls) else cls, given | kw)
            return decoder.decode(Str(text))
        given = {
            role: wrapped
            for role, value in hooks.items()
            if (wrapped := _hook(_block(value, "loads", role))) is not None
        }
        return to_poop(_answer(json.loads, _text(s), **given))

    @staticmethod
    def load(  # noqa: PLR0913 — json.load's own parameters
        fp: object,
        *,
        cls: object = None,
        object_hook: object = None,
        parse_float: object = None,
        parse_int: object = None,
        parse_constant: object = None,
        object_pairs_hook: object = None,
        array_hook: object = None,
        **kw: object,
    ) -> object:
        """`fp`'s `read`, decoded as `loads` decodes it, as in Python."""
        reader: Any = fp
        return Json.loads(
            reader.read(),
            cls=cls,
            object_hook=object_hook,
            parse_float=parse_float,
            parse_int=parse_int,
            parse_constant=parse_constant,
            object_pairs_hook=object_pairs_hook,
            array_hook=array_hook,
            **kw,
        )
