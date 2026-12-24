"""`Zlib`, the injected class that mirrors Python's `zlib` module.

Built as `Math` is
(`doc/adr/0120-zlib-is-an-injected-class-mirroring-the-zlib-module.md`): its
constants are attributes, its functions are messages of the class, under
`zlib`'s names and with `zlib`'s parameters. `compressobj` and `decompressobj`
answer a `Compress` and a `Decompress`, the streaming objects `zlib` answers,
which a program reaches only through them.
"""

import zlib
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import an_int, bytes_like
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import NATIVE_TO_POOP, PoopExcMeta
from poop.types.int import Int
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.exceptions import Mirror
    from poop.types.none import NoneClass

    type Absent = NoneClass | None


# `zlib.error` derives from `Exception` alone, so its mirror is built under
# `Exception`'s, as `Statistics.StatisticsError` is built under
# `ValueError`'s: `except_(Exception, …)` catches it, as `except Exception`
# does. It is reached as `Zlib.error`, never as a bare name, so it stays out
# of `MIRRORS`, whose names are the builtins a program writes.
error = cast(
    "type[Mirror]",
    PoopExcMeta(
        "error",
        (mirrors.Exception, zlib.error),
        {"_native": zlib.error, "__module__": "builtins", "__slots__": ()},
    ),
)
NATIVE_TO_POOP[zlib.error] = error


def answer(fn: Callable[..., Any], *args: object) -> Any:  # noqa: ANN401 — zlib answers bytes, ints and its own objects
    """`fn`'s answer, with a refusal raised as its mirror.

    `zlib`'s sentences name the stream, never a call — `Error -3 while
    decompressing data: incorrect header check`, `Bad compression level` — so
    they pass through unchanged (ADR 38); only the class becomes the one
    `except_` catches.
    """
    try:
        return fn(*args)
    except zlib.error as exc:
        reraise_programs_own(exc)
        raise error(str(exc)) from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _data(value: object, selector: str) -> bytes | bytearray | memoryview:
    return bytes_like(value, selector)


def _zdict(
    value: object, selector: str, default: bytes | None
) -> bytes | bytearray | memoryview | None:
    # `compressobj` leaves its dictionary out when it is absent, and
    # `decompressobj` takes `b""` for none: each keeps `zlib`'s own default.
    if _is_absent(value):
        return default
    return bytes_like(value, selector)


@final
class Compress(Object, name="Compress"):
    """What `Zlib.compressobj` answers: a compressor fed one piece at a time."""

    __slots__ = ("_native",)

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Compress has no constructor — Zlib answers one, as in Zlib.compressobj()"
        )

    @classmethod
    def _of(cls, native: object) -> Compress:
        compressor = object.__new__(cls)
        compressor._native = native
        return compressor

    def compress(self, data: object, /) -> Bytes:
        return Bytes(answer(self._native.compress, _data(data, "compress")))

    def flush(self, mode: Int | int = zlib.Z_FINISH, /) -> Bytes:
        return Bytes(answer(self._native.flush, an_int(mode, "flush", "mode")))

    def copy(self) -> Compress:
        return Compress._of(answer(self._native.copy))


@final
class Decompress(Object, name="Decompress"):
    """What `Zlib.decompressobj` answers: a decompressor fed one piece at a time.

    `eof`, `unused_data` and `unconsumed_tail` are attributes, as they are in
    Python.
    """

    __slots__ = ("_native",)

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Decompress has no constructor — Zlib answers one, "
            "as in Zlib.decompressobj()"
        )

    @classmethod
    def _of(cls, native: object) -> Decompress:
        decompressor = object.__new__(cls)
        decompressor._native = native
        return decompressor

    def decompress(self, data: object, /, max_length: Int | int = 0) -> Bytes:
        return Bytes(
            answer(
                self._native.decompress,
                _data(data, "decompress"),
                an_int(max_length, "decompress", "max_length"),
            )
        )

    def flush(self, length: Int | int = zlib.DEF_BUF_SIZE, /) -> Bytes:
        return Bytes(answer(self._native.flush, an_int(length, "flush", "length")))

    def copy(self) -> Decompress:
        return Decompress._of(answer(self._native.copy))

    @property
    def eof(self) -> Boolean:
        return to_boolean(self._native.eof)

    @property
    def unused_data(self) -> Bytes:
        return Bytes(self._native.unused_data)

    @property
    def unconsumed_tail(self) -> Bytes:
        return Bytes(self._native.unconsumed_tail)


@final
class Zlib(Object, name="Zlib"):
    """Python's `zlib`, as a class: `Zlib.compress(b"data")`, `Zlib.MAX_WBITS`.

    Every public name of Python 3.15's `zlib`. `tests/test_types/test_zlib.py`
    holds the class to `dir(zlib)`, so a name a later Python adds fails the
    suite instead of going unmirrored.
    """

    __slots__ = ()

    DEFLATED = Int(zlib.DEFLATED)
    DEF_BUF_SIZE = Int(zlib.DEF_BUF_SIZE)
    DEF_MEM_LEVEL = Int(zlib.DEF_MEM_LEVEL)
    MAX_WBITS = Int(zlib.MAX_WBITS)
    Z_BEST_COMPRESSION = Int(zlib.Z_BEST_COMPRESSION)
    Z_BEST_SPEED = Int(zlib.Z_BEST_SPEED)
    Z_BLOCK = Int(zlib.Z_BLOCK)
    Z_DEFAULT_COMPRESSION = Int(zlib.Z_DEFAULT_COMPRESSION)
    Z_DEFAULT_STRATEGY = Int(zlib.Z_DEFAULT_STRATEGY)
    Z_FILTERED = Int(zlib.Z_FILTERED)
    Z_FINISH = Int(zlib.Z_FINISH)
    Z_FIXED = Int(zlib.Z_FIXED)
    Z_FULL_FLUSH = Int(zlib.Z_FULL_FLUSH)
    Z_HUFFMAN_ONLY = Int(zlib.Z_HUFFMAN_ONLY)
    Z_NO_COMPRESSION = Int(zlib.Z_NO_COMPRESSION)
    Z_NO_FLUSH = Int(zlib.Z_NO_FLUSH)
    Z_PARTIAL_FLUSH = Int(zlib.Z_PARTIAL_FLUSH)
    Z_RLE = Int(zlib.Z_RLE)
    Z_SYNC_FLUSH = Int(zlib.Z_SYNC_FLUSH)
    Z_TREES = Int(zlib.Z_TREES)
    ZLIB_VERSION = Str(zlib.ZLIB_VERSION)
    ZLIB_RUNTIME_VERSION = Str(zlib.ZLIB_RUNTIME_VERSION)

    error = error

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Zlib has no instances — send its functions to the class, "
            'as in Zlib.compress(b"data")'
        )

    # One-shot compression.

    @staticmethod
    def compress(
        data: object,
        /,
        level: Int | int = zlib.Z_DEFAULT_COMPRESSION,
        wbits: Int | int = zlib.MAX_WBITS,
    ) -> Bytes:
        return Bytes(
            answer(
                zlib.compress,
                _data(data, "compress"),
                an_int(level, "compress", "level"),
                an_int(wbits, "compress", "wbits"),
            )
        )

    @staticmethod
    def decompress(
        data: object,
        /,
        wbits: Int | int = zlib.MAX_WBITS,
        bufsize: Int | int = zlib.DEF_BUF_SIZE,
    ) -> Bytes:
        return Bytes(
            answer(
                zlib.decompress,
                _data(data, "decompress"),
                an_int(wbits, "decompress", "wbits"),
                an_int(bufsize, "decompress", "bufsize"),
            )
        )

    # Streaming.

    @staticmethod
    def compressobj(  # noqa: PLR0913, PLR0917 — zlib's own parameters
        level: Int | int = zlib.Z_DEFAULT_COMPRESSION,
        method: Int | int = zlib.DEFLATED,
        wbits: Int | int = zlib.MAX_WBITS,
        memLevel: Int | int = zlib.DEF_MEM_LEVEL,  # noqa: N803 — zlib's own name
        strategy: Int | int = zlib.Z_DEFAULT_STRATEGY,
        zdict: object = None,
    ) -> Compress:
        args = [
            an_int(level, "compressobj", "level"),
            an_int(method, "compressobj", "method"),
            an_int(wbits, "compressobj", "wbits"),
            an_int(memLevel, "compressobj", "memLevel"),
            an_int(strategy, "compressobj", "strategy"),
        ]
        dictionary = _zdict(zdict, "compressobj", None)
        if dictionary is not None:
            args.append(dictionary)
        return Compress._of(answer(zlib.compressobj, *args))

    @staticmethod
    def decompressobj(
        wbits: Int | int = zlib.MAX_WBITS, zdict: object = None
    ) -> Decompress:
        return Decompress._of(
            answer(
                zlib.decompressobj,
                an_int(wbits, "decompressobj", "wbits"),
                _zdict(zdict, "decompressobj", b""),
            )
        )

    # Checksums.

    @staticmethod
    def crc32(data: object, value: Int | int = 0, /) -> Int:
        return Int(
            answer(zlib.crc32, _data(data, "crc32"), an_int(value, "crc32", "value"))
        )

    @staticmethod
    def adler32(data: object, value: Int | int = 1, /) -> Int:
        return Int(
            answer(
                zlib.adler32,
                _data(data, "adler32"),
                an_int(value, "adler32", "value"),
            )
        )

    @staticmethod
    def crc32_combine(crc1: Int, crc2: Int, len2: Int, /) -> Int:
        return Int(
            answer(
                zlib.crc32_combine,
                an_int(crc1, "crc32_combine", "crc1"),
                an_int(crc2, "crc32_combine", "crc2"),
                an_int(len2, "crc32_combine", "len2"),
            )
        )

    @staticmethod
    def adler32_combine(adler1: Int, adler2: Int, len2: Int, /) -> Int:
        return Int(
            answer(
                zlib.adler32_combine,
                an_int(adler1, "adler32_combine", "adler1"),
                an_int(adler2, "adler32_combine", "adler2"),
                an_int(len2, "adler32_combine", "len2"),
            )
        )
