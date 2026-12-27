"""`Lzma`, the injected class that mirrors Python's `lzma` module.

Built as `Bz2` is
(`doc/adr/0152-lzma-is-an-injected-class-mirroring-the-lzma-module.md`): its
constants are attributes, its functions are messages of the class, under
`lzma`'s names and with `lzma`'s parameters, `open` answers a `File`, and the
streaming `LZMACompressor` and `LZMADecompressor` are POOP types reached as
attributes of the class. A filter chain is a `list` of `dict`s, as in Python.
"""

import lzma
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_collection, a_text, an_int, bytes_like
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.bz2_ import optional_text, target
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.mapping_proxy import entries_of
from poop.types.object import Object
from poop.types.path_ import answer as on_disk

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.list import List
    from poop.types.none import NoneClass
    from poop.types.string import Str

    type Text = Str | NoneClass | None
    type Number = Int | NoneClass | int | None


LZMAError = module_mirror(lzma.LZMAError, "Exception")


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — lzma answers bytes or a file
    """`fn`'s answer, with a failure raised as its mirror.

    `lzma`'s sentences name the stream or the options, never a call (`Input
    format not supported by decoder`, `Invalid or unsupported options`), so
    they pass through unchanged (ADR 38); only the class becomes the one
    `except_` catches. A failure on the disk is worded as `Path`'s are.
    """
    try:
        return on_disk(fn, *args, **kwargs)
    except lzma.LZMAError as exc:
        reraise_programs_own(exc)
        raise LZMAError(str(exc)) from None
    except EOFError as exc:
        reraise_programs_own(exc)
        raise mirrors.EOFError(str(exc)) from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None


def _optional_int(value: object, selector: str, role: str) -> int | None:
    return an_int(value, selector, role, None)


def _filters(value: object, selector: str) -> list[dict[str, object]] | None:
    """A filter chain as `lzma` reads it: a `list` of `dict`s of ints."""
    if _is_absent(value):
        return None
    chain: list[dict[str, object]] = []
    for spec in a_collection(value, selector):
        entries = entries_of(spec)
        if entries is None:
            raise mirrors.TypeError(
                f"#{selector}'s filters must hold dicts, "
                f"got {article(type(spec).__name__)}"
            )
        options: dict[str, object] = {}
        for key, option in entries.items():
            name = _faithful(key)
            if not isinstance(name, str):
                raise mirrors.TypeError(
                    f"#{selector}'s filter keys must be strs, "
                    f"got {article(type(key).__name__)}"
                )
            options[name] = an_int(option, selector, name)
        chain.append(options)
    return chain


@final
class LZMACompressor(Object, name="LZMACompressor"):
    """A compressor fed one piece at a time: `Lzma.LZMACompressor()`."""

    __slots__ = ("_native",)

    def __init__(
        self,
        format: Int | int = lzma.FORMAT_XZ,  # noqa: A002 — lzma's own name
        check: Int | int = -1,
        preset: Number = None,
        filters: List | NoneClass | None = None,
    ) -> None:
        selector = "LZMACompressor"
        self._native = answer(
            lzma.LZMACompressor,
            an_int(format, selector, "format"),
            an_int(check, selector, "check"),
            _optional_int(preset, selector, "preset"),
            _filters(filters, selector),
        )

    def compress(self, data: object, /) -> Bytes:
        return Bytes(answer(self._native.compress, bytes_like(data, "compress")))

    def flush(self) -> Bytes:
        return Bytes(answer(self._native.flush))


@final
class LZMADecompressor(Object, name="LZMADecompressor"):
    """A decompressor fed one piece at a time: `Lzma.LZMADecompressor()`.

    `check`, `eof`, `unused_data` and `needs_input` are attributes, as in
    Python.
    """

    __slots__ = ("_native",)

    def __init__(
        self,
        format: Int | int = lzma.FORMAT_AUTO,  # noqa: A002 — lzma's own name
        memlimit: Number = None,
        filters: List | NoneClass | None = None,
    ) -> None:
        selector = "LZMADecompressor"
        self._native = answer(
            lzma.LZMADecompressor,
            an_int(format, selector, "format"),
            _optional_int(memlimit, selector, "memlimit"),
            _filters(filters, selector),
        )

    def decompress(self, data: object, /, max_length: Int | int = -1) -> Bytes:
        return Bytes(
            answer(
                self._native.decompress,
                bytes_like(data, "decompress"),
                an_int(max_length, "decompress", "max_length"),
            )
        )

    @property
    def check(self) -> Int:
        return Int(self._native.check)

    @property
    def eof(self) -> Boolean:
        return to_boolean(self._native.eof)

    @property
    def unused_data(self) -> Bytes:
        return Bytes(self._native.unused_data)

    @property
    def needs_input(self) -> Boolean:
        return to_boolean(self._native.needs_input)


@final
class Lzma(Object, name="Lzma"):
    """Python's `lzma`, as a class: `Lzma.compress(b"data")`, `Lzma.open(path)`.

    Every name in Python 3.15's `lzma.__all__` but `LZMAFile`, whose instances
    `open` answers as a `File`. `tests/test_types/test_lzma.py` holds the class
    to it, so a name a later Python adds fails the suite instead of going
    unmirrored.
    """

    __slots__ = ()

    CHECK_NONE = Int(lzma.CHECK_NONE)
    CHECK_CRC32 = Int(lzma.CHECK_CRC32)
    CHECK_CRC64 = Int(lzma.CHECK_CRC64)
    CHECK_SHA256 = Int(lzma.CHECK_SHA256)
    CHECK_ID_MAX = Int(lzma.CHECK_ID_MAX)
    CHECK_UNKNOWN = Int(lzma.CHECK_UNKNOWN)
    FILTER_LZMA1 = Int(lzma.FILTER_LZMA1)
    FILTER_LZMA2 = Int(lzma.FILTER_LZMA2)
    FILTER_DELTA = Int(lzma.FILTER_DELTA)
    FILTER_X86 = Int(lzma.FILTER_X86)
    FILTER_IA64 = Int(lzma.FILTER_IA64)
    FILTER_ARM = Int(lzma.FILTER_ARM)
    FILTER_ARMTHUMB = Int(lzma.FILTER_ARMTHUMB)
    FILTER_POWERPC = Int(lzma.FILTER_POWERPC)
    FILTER_SPARC = Int(lzma.FILTER_SPARC)
    FORMAT_AUTO = Int(lzma.FORMAT_AUTO)
    FORMAT_XZ = Int(lzma.FORMAT_XZ)
    FORMAT_ALONE = Int(lzma.FORMAT_ALONE)
    FORMAT_RAW = Int(lzma.FORMAT_RAW)
    MF_HC3 = Int(lzma.MF_HC3)
    MF_HC4 = Int(lzma.MF_HC4)
    MF_BT2 = Int(lzma.MF_BT2)
    MF_BT3 = Int(lzma.MF_BT3)
    MF_BT4 = Int(lzma.MF_BT4)
    MODE_FAST = Int(lzma.MODE_FAST)
    MODE_NORMAL = Int(lzma.MODE_NORMAL)
    PRESET_DEFAULT = Int(lzma.PRESET_DEFAULT)
    PRESET_EXTREME = Int(lzma.PRESET_EXTREME)

    LZMACompressor = LZMACompressor
    LZMADecompressor = LZMADecompressor
    LZMAError = LZMAError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Lzma has no instances — send its functions to the class, "
            'as in Lzma.compress(b"data")'
        )

    @staticmethod
    def compress(
        data: object,
        format: Int | int = lzma.FORMAT_XZ,  # noqa: A002 — lzma's own name
        check: Int | int = -1,
        preset: Number = None,
        filters: List | NoneClass | None = None,
    ) -> Bytes:
        return Bytes(
            answer(
                lzma.compress,
                bytes_like(data, "compress"),
                an_int(format, "compress", "format"),
                an_int(check, "compress", "check"),
                _optional_int(preset, "compress", "preset"),
                _filters(filters, "compress"),
            )
        )

    @staticmethod
    def decompress(
        data: object,
        format: Int | int = lzma.FORMAT_AUTO,  # noqa: A002 — lzma's own name
        memlimit: Number = None,
        filters: List | NoneClass | None = None,
    ) -> Bytes:
        return Bytes(
            answer(
                lzma.decompress,
                bytes_like(data, "decompress"),
                an_int(format, "decompress", "format"),
                _optional_int(memlimit, "decompress", "memlimit"),
                _filters(filters, "decompress"),
            )
        )

    @staticmethod
    def is_check_supported(check_id: Int | int, /) -> Boolean:
        return to_boolean(
            lzma.is_check_supported(an_int(check_id, "is_check_supported", "check_id"))
        )

    @staticmethod
    def open(  # noqa: PLR0913 — lzma's own parameters
        filename: object,
        mode: Text = None,
        *,
        format: Number = None,  # noqa: A002 — lzma's own name
        check: Int | int = -1,
        preset: Number = None,
        filters: List | NoneClass | None = None,
        encoding: Text = None,
        errors: Text = None,
        newline: Text = None,
    ) -> File:
        raw_mode = a_text(mode, "open", "mode", "rb")
        native = answer(
            lzma.open,
            target(filename, "open"),
            raw_mode,
            format=_optional_int(format, "open", "format"),
            check=an_int(check, "open", "check"),
            preset=_optional_int(preset, "open", "preset"),
            filters=_filters(filters, "open"),
            encoding=optional_text(encoding, "open", "encoding"),
            errors=optional_text(errors, "open", "errors"),
            newline=optional_text(newline, "open", "newline"),
        )
        return File._of(native, binary="t" not in raw_mode)
