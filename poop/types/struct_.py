"""`Struct`, the type of Python's `struct.Struct`, carrying the `struct` module.

Built as `Decimal` is
(`doc/adr/0129-struct-is-the-struct-type-and-carries-the-struct-module.md`):
one injected name is the type and the module. `Struct(">I")` builds a compiled
format, whose `pack`, `unpack`, `pack_into`, `unpack_from` and `iter_unpack`
take the values and buffers; the class answers the module's functions under the
same names, with the format first, as `struct.pack(">I", 1)` does.

The two sides share five names, so the module's functions live on a metaclass
of their own, `_StructModule`, as `enum`'s class-side messages live on
`EnumType`: a `class_side` there is what `Struct.pack` reads, and the method in
the class body is what `Struct(">I").pack` reads.

Bytes in and out are POOP's `bytes`; a buffer is any of POOP's byte-likes, and
a buffer written into is a `bytearray` or a writable `memoryview`.
"""

import struct
from typing import TYPE_CHECKING, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import BUFFERS, Buffer, _faithful
from poop.types._value_first import _ValueFirst
from poop.types.boolean import Boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.meta import PoopMeta, class_side
from poop.types.none import none
from poop.types.object import Object
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types.none import NoneClass
    from poop.types.string import Str


# `struct.error`, reached as `Struct.error` only: kept out of the builtin table,
# as `Re.PatternError` is.
StructError = module_mirror(struct.error, "Exception")


def _answer[R](fn: Callable[..., R], *args: object) -> R:
    """`fn`'s answer, with a refusal of `struct`'s raised as its mirror.

    `struct`'s sentences name no construct POOP forbids — `bad char in struct
    format`, `unpack requires a buffer of 4 bytes`, `'i' format requires
    -2147483648 <= number <= 2147483647` — so they pass through unchanged
    (ADR 38); only the class becomes the one `except_` catches. A float too
    large for its code is CPython's `OverflowError`, raised as its mirror.
    """
    try:
        return fn(*args)
    except Exception as exc:
        reraise_programs_own(exc)
        if isinstance(exc, struct.error):
            raise StructError(str(exc)) from None
        if isinstance(exc, OverflowError):
            raise mirrors.OverflowError(str(exc)) from None
        raise


def _format(value: object, selector: str) -> str | bytes:
    # CPython: `Struct() argument 1 must be a str or bytes object, not int`,
    # a call POOP spells as a message.
    raw = _faithful(value)
    if isinstance(raw, (str, bytes)):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a format as a str or a bytes, "
        f"got {article(type(value).__name__)}"
    )


def _buffer(value: object, selector: str) -> Buffer:
    # CPython: `a bytes-like object is required, not 'str'`, with no message
    # and no argument named.
    raw = _faithful(value)
    if isinstance(raw, BUFFERS):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a buffer of bytes, got {article(type(value).__name__)}"
    )


def _writable(value: object, selector: str) -> Buffer:
    # CPython: `pack_into() argument 2 must be read-write bytes-like object,
    # not bytes`, a call and a position where POOP has a message.
    raw = _faithful(value)
    if isinstance(raw, BUFFERS) and not memoryview(raw).readonly:
        return raw
    raise mirrors.TypeError(
        f"#{selector} writes into a bytearray or a writable memoryview, "
        f"got {article(type(value).__name__)}"
    )


def _offset(value: object, selector: str) -> int:
    if isinstance(value, Boolean):
        raise mirrors.TypeError(f"#{selector}'s offset must be an int, got a bool")
    return an_int(value, selector, "offset")


def _natives(values: tuple[object, ...]) -> list[object]:
    return [to_python(value) for value in values]


def _unpacked(native: tuple[object, ...]) -> Tuple:
    return Tuple(*(cast("Object", to_poop(value)) for value in native))


@final
class UnpackIterator(_IteratorBase[Tuple], name="unpack_iterator"):
    """What `iter_unpack` answers: one `tuple` per record, as `struct` reads them."""

    __slots__ = ()


class _StructModule(PoopMeta):
    """The class side of `Struct`: the functions of Python's `struct` module.

    Each takes the format first, as `struct.pack(">I", 1)` does, and answers
    what the same message of a compiled `Struct` answers.
    """

    @class_side
    def calcsize(cls, format: Str) -> Int:  # noqa: A002, N805 — struct's own names
        return Int(_answer(struct.calcsize, _format(format, "calcsize")))

    @class_side
    def pack(cls, format: Str, /, *v: Object) -> Bytes:  # noqa: A002, N805 — struct's own names
        return Bytes(_answer(struct.pack, _format(format, "pack"), *_natives(v)))

    @class_side
    def pack_into(
        cls,  # noqa: N805 — a metaclass's receiver is a class
        format: Str,  # noqa: A002 — struct's own name
        buffer: Object,
        offset: Int,
        /,
        *v: Object,
    ) -> NoneClass:
        _answer(
            struct.pack_into,
            _format(format, "pack_into"),
            _writable(buffer, "pack_into"),
            _offset(offset, "pack_into"),
            *_natives(v),
        )
        return none

    @class_side
    def unpack(cls, format: Str, buffer: Object, /) -> Tuple:  # noqa: A002, N805 — struct's own names
        return _unpacked(
            _answer(struct.unpack, _format(format, "unpack"), _buffer(buffer, "unpack"))
        )

    @class_side
    def unpack_from(
        cls,  # noqa: N805 — a metaclass's receiver is a class
        format: Str,  # noqa: A002 — struct's own name
        /,
        buffer: Object,
        offset: Int | int = 0,
    ) -> Tuple:
        return _unpacked(
            _answer(
                struct.unpack_from,
                _format(format, "unpack_from"),
                _buffer(buffer, "unpack_from"),
                _offset(offset, "unpack_from"),
            )
        )

    @class_side
    def iter_unpack(cls, format: Str, buffer: Object, /) -> UnpackIterator:  # noqa: A002, N805 — struct's own names
        native = _answer(
            struct.iter_unpack,
            _format(format, "iter_unpack"),
            _buffer(buffer, "iter_unpack"),
        )
        return _records(native)


def _records(native: Iterator[tuple[object, ...]]) -> UnpackIterator:
    return UnpackIterator(map(_unpacked, native))


@final
class Struct(_ValueFirst, Object, metaclass=_StructModule, name="Struct"):
    """Python's `struct.Struct`, and on its class side, Python's `struct`.

    `Struct(">I").pack(1)` and `Struct.pack(">I", 1)` both answer
    `b'\\x00\\x00\\x00\\x01'`. `size` is a read-only attribute, as in
    Python; `format` stays `object`'s message, the `format()` builtin, as ADR
    114 keeps it on every receiver, and the format reads in `Struct('>I')`. `tests/test_types/test_struct.py` holds the class to
    `struct.__all__` and to `struct.Struct`'s own members, so a name a later
    Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: struct.Struct

    error = StructError

    def __init__(self, format: Str) -> None:  # noqa: A002 — struct's own name
        self._native = _answer(struct.Struct, _format(format, "Struct"))

    @property
    def size(self) -> Int:
        return Int(self._native.size)

    def pack(self, *v: Object) -> Bytes:
        return Bytes(_answer(self._native.pack, *_natives(v)))

    def pack_into(self, buffer: Object, offset: Int, /, *v: Object) -> NoneClass:
        _answer(
            self._native.pack_into,
            _writable(buffer, "pack_into"),
            _offset(offset, "pack_into"),
            *_natives(v),
        )
        return none

    def unpack(self, buffer: Object, /) -> Tuple:
        return _unpacked(_answer(self._native.unpack, _buffer(buffer, "unpack")))

    def unpack_from(self, buffer: Object, offset: Int | int = 0) -> Tuple:
        return _unpacked(
            _answer(
                self._native.unpack_from,
                _buffer(buffer, "unpack_from"),
                _offset(offset, "unpack_from"),
            )
        )

    def iter_unpack(self, buffer: Object, /) -> UnpackIterator:
        return _records(
            _answer(self._native.iter_unpack, _buffer(buffer, "iter_unpack"))
        )

    def __str__(self) -> str:
        return repr(self._native)
