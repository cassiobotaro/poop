"""`Json`, the injected class that mirrors Python's `json` module.

The third stdlib module a program reaches
(`doc/adr/0100-json-is-an-injected-class-mirroring-the-json-module.md`),
built as `Math` and `Random` are: its functions are messages of the class,
under `json`'s names and with `json`'s parameters. `dump` and `load` are left
out, since they need a file and POOP has no file I/O.
"""

import json
from typing import TYPE_CHECKING, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._bridge import to_poop
from poop.types._cloak import cloak
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.dict import Dict
from poop.types.exceptions import NATIVE_TO_POOP, PoopExcMeta, poop_class_of
from poop.types.float import Float
from poop.types.frozen_dict import FrozenDict
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import NoneClass
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.exceptions import Mirror

    type Absent = NoneClass | None
    type Flag = Boolean | bool


# `json.JSONDecodeError` is a `ValueError`, so its mirror is built under
# `ValueError`'s, as `Statistics.StatisticsError` is: `except_(ValueError, …)`
# catches it, as `except ValueError` does. It is reached as
# `Json.JSONDecodeError`, never as a bare name, so it stays out of `MIRRORS`.
# It keeps `json`'s constructor, `(msg, doc, pos)`, as Python's does, with the
# three unwrapped: `json` counts lines in `doc` up to `pos`.
def _decode_error_init(
    self: json.JSONDecodeError, msg: Str, doc: Str, pos: Int
) -> None:
    json.JSONDecodeError.__init__(
        self,
        a_text(msg, "JSONDecodeError", "msg", ""),
        a_text(doc, "JSONDecodeError", "doc", ""),
        an_int(pos, "JSONDecodeError", "pos"),
    )


JSONDecodeError = cast(
    "type[Mirror]",
    PoopExcMeta(
        "JSONDecodeError",
        (mirrors.ValueError, json.JSONDecodeError),
        {
            "_native": json.JSONDecodeError,
            "__module__": "builtins",
            "__init__": _decode_error_init,
            "__slots__": (),
        },
    ),
)
# Built by hand, as the builtin mirrors are, so the cloak that names the
# class's own `__init__` after it is applied here.
_decode_error_init.__name__ = "__init__"
cloak(JSONDecodeError, "JSONDecodeError")
NATIVE_TO_POOP[json.JSONDecodeError] = JSONDecodeError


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
        return {
            _encodable(k, inside): _encodable(v, inside) for k, v in value._data.items()
        }
    items = [_encodable(item, inside) for item in value._items]
    return items if isinstance(value, List) else tuple(items)


def _unencodable(value: object) -> Never:
    # `json`'s own sentence, which names the type of what it met: here that is
    # the POOP object, so the name is POOP's (`set`, `range`, `Point`).
    raise mirrors.TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


def _flag(value: object, selector: str, role: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, Boolean):
        return bool(value)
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


def _indent(value: object) -> int | str | None:
    if _is_absent(value):
        return None
    if isinstance(value, (Int, Str)):
        return value._value
    raise mirrors.TypeError(
        f"#dumps's indent must be none, an int or a str, got {_kind(value)}"
    )


def _separators(value: object) -> tuple[str, str] | None:
    if _is_absent(value):
        return None
    if isinstance(value, (List, Tuple)) and len(value._items) == 2:
        item, key = value._items
        if isinstance(item, Str) and isinstance(key, Str):
            return item._value, key._value
    raise mirrors.TypeError(
        f"#dumps's separators must be a pair of str, got {_kind(value)}"
    )


def _text(value: object) -> str | bytes:
    if isinstance(value, (Str, Bytes)):
        return value._value
    if isinstance(value, ByteArray):
        return bytes(value._value)
    raise mirrors.TypeError(
        f"#loads expects a str, a bytes or a bytearray, got {_kind(value)}"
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
        # and its mirror matches it as it is (ADR 297).
        if isinstance(type(exc), PoopExcMeta) or isinstance(exc, UnicodeError):
            raise
        raise poop_class_of(exc)(str(exc)) from None


@final
class Json(Object, name="Json"):
    """Python's `json`, as a class: `Json.dumps([1, 2])`, `Json.loads("[1]")`.

    `dumps` and `loads`, with every keyword parameter of theirs but `cls` and
    `**kw`, which exist to pass a `JSONEncoder` or `JSONDecoder` subclass.
    `JSONDecodeError` is an attribute, as in Python. `dump` and `load` read
    and write a file, which POOP has none of; `JSONEncoder` and `JSONDecoder`
    are classes a program instantiates or subclasses, and `Json` has no
    instances. `tests/test_types/test_json.py` holds the class to
    `json.__all__`.
    """

    __slots__ = ()

    JSONDecodeError = JSONDecodeError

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
        indent: Int | Str | Absent = None,
        separators: List | Tuple | Absent = None,
        default: object = None,
        sort_keys: Flag = False,
    ) -> Str:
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
    def loads(  # noqa: PLR0913 — json.loads's own parameters
        s: Str | Bytes | ByteArray,
        *,
        object_hook: object = None,
        parse_float: object = None,
        parse_int: object = None,
        parse_constant: object = None,
        object_pairs_hook: object = None,
        array_hook: object = None,
    ) -> object:
        hooks = {
            "object_hook": object_hook,
            "parse_float": parse_float,
            "parse_int": parse_int,
            "parse_constant": parse_constant,
            "object_pairs_hook": object_pairs_hook,
            "array_hook": array_hook,
        }
        given = {
            role: wrapped
            for role, value in hooks.items()
            if (wrapped := _hook(_block(value, "loads", role))) is not None
        }
        return to_poop(_answer(json.loads, _text(s), **given))
