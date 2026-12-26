"""`Zstd`, the injected class that mirrors Python's `compression.zstd` module.

Built as `Bz2` and `Lzma` are
(`doc/adr/0179-zstd-is-an-injected-class-mirroring-the-compression-zstd-module.md`):
its constants are attributes, its functions are messages of the class, under
`compression.zstd`'s names and with its parameters, `open` answers a `File`,
and the streaming `ZstdCompressor` and `ZstdDecompressor`, the `ZstdDict` and
the three parameter enums are POOP types reached as attributes of the class.
An `options` argument is a `dict` from a parameter to an `int`, as in Python.
"""

from compression import zstd
from typing import TYPE_CHECKING, Any, Never, cast, final
lazy import enum

from poop.types import mirrors
from poop.types._argument import a_collection, a_text, an_int, bytes_like
from poop.types._mapping import _MappingMixin
from poop.types._message import article
from poop.types._network import a_flag
from poop.types._raised import reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.bz2_ import optional_text, target
from poop.types.enum_ import IntEnum
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import answer as on_disk
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.dict import Dict
    from poop.types.none import NoneClass

    type Text = Str | NoneClass | None
    type Number = Int | NoneClass | int | None
    type Options = Dict | NoneClass | None


ZstdError = module_mirror(zstd.ZstdError, "Exception")


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — zstd answers bytes, a dict or a file
    """`fn`'s answer, with a failure raised as its mirror.

    `compression.zstd`'s sentences name the stream, the level or the
    parameter, never a call (`Unknown frame descriptor`, `illegal compression
    level 100; the valid range is [-131072, 22]`), so they pass through
    unchanged (ADR 38); only the class becomes the one `except_` catches. A
    failure on the disk is worded as `Path`'s are.
    """
    try:
        return on_disk(fn, *args, **kwargs)
    except zstd.ZstdError as exc:
        reraise_programs_own(exc)
        raise ZstdError(str(exc)) from None
    except EOFError as exc:
        reraise_programs_own(exc)
        raise mirrors.EOFError(str(exc)) from None
    except TypeError as exc:
        # `Only one of level or options should be used.`, and a parameter of
        # the other enum in `options`: both name zstd's words alone.
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None


class _Parameter(IntEnum, name="Parameter"):
    """A parameter of a compression or a decompression, as an `int` member."""

    __slots__ = ()

    _native: type[enum.IntEnum]

    def bounds(self) -> Tuple:
        """The lowest and highest value the parameter takes, both included."""
        lower, upper = self._as_native().bounds()
        return Tuple(Int(lower), Int(upper))

    def _as_native(self) -> Any:  # noqa: ANN401 — the native enum's member
        return type(self)._native[cast("enum.Enum", self)._name_]


class CompressionParameter(_Parameter):
    """`compression.zstd.CompressionParameter`, a key of a compressor's `options`."""

    __slots__ = ()

    compression_level = Int(int(zstd.CompressionParameter.compression_level))
    window_log = Int(int(zstd.CompressionParameter.window_log))
    hash_log = Int(int(zstd.CompressionParameter.hash_log))
    chain_log = Int(int(zstd.CompressionParameter.chain_log))
    search_log = Int(int(zstd.CompressionParameter.search_log))
    min_match = Int(int(zstd.CompressionParameter.min_match))
    target_length = Int(int(zstd.CompressionParameter.target_length))
    strategy = Int(int(zstd.CompressionParameter.strategy))
    enable_long_distance_matching = Int(
        int(zstd.CompressionParameter.enable_long_distance_matching)
    )
    ldm_hash_log = Int(int(zstd.CompressionParameter.ldm_hash_log))
    ldm_min_match = Int(int(zstd.CompressionParameter.ldm_min_match))
    ldm_bucket_size_log = Int(int(zstd.CompressionParameter.ldm_bucket_size_log))
    ldm_hash_rate_log = Int(int(zstd.CompressionParameter.ldm_hash_rate_log))
    content_size_flag = Int(int(zstd.CompressionParameter.content_size_flag))
    checksum_flag = Int(int(zstd.CompressionParameter.checksum_flag))
    dict_id_flag = Int(int(zstd.CompressionParameter.dict_id_flag))
    nb_workers = Int(int(zstd.CompressionParameter.nb_workers))
    job_size = Int(int(zstd.CompressionParameter.job_size))
    overlap_log = Int(int(zstd.CompressionParameter.overlap_log))


CompressionParameter._native = zstd.CompressionParameter


class DecompressionParameter(_Parameter):
    """`compression.zstd.DecompressionParameter`, a key of a decompressor's `options`."""

    __slots__ = ()

    window_log_max = Int(int(zstd.DecompressionParameter.window_log_max))


DecompressionParameter._native = zstd.DecompressionParameter


class Strategy(IntEnum):
    """`compression.zstd.Strategy`, the values of `CompressionParameter.strategy`."""

    __slots__ = ()

    fast = Int(int(zstd.Strategy.fast))
    dfast = Int(int(zstd.Strategy.dfast))
    greedy = Int(int(zstd.Strategy.greedy))
    lazy = Int(int(zstd.Strategy.lazy))
    lazy2 = Int(int(zstd.Strategy.lazy2))
    btlazy2 = Int(int(zstd.Strategy.btlazy2))
    btopt = Int(int(zstd.Strategy.btopt))
    btultra = Int(int(zstd.Strategy.btultra))
    btultra2 = Int(int(zstd.Strategy.btultra2))


def _optional_int(value: object, selector: str, role: str) -> int | None:
    return an_int(value, selector, role, None)


def _options(value: object, selector: str) -> dict[object, int] | None:
    """An `options` dict as `compression.zstd` reads it.

    A key is a member of either parameter enum, handed over as the native
    member so zstd can tell a compression parameter from a decompression one,
    or a plain `int`; a value is an `int`.
    """
    if _is_absent(value):
        return None
    if not isinstance(value, _MappingMixin):
        raise mirrors.TypeError(
            f"#{selector}'s options must be a dict, got {article(type(value).__name__)}"
        )
    options: dict[object, int] = {}
    for key, option in value._data.items():
        native = (
            key._as_native()
            if isinstance(key, _Parameter)
            else an_int(key, selector, "options key")
        )
        options[native] = an_int(option, selector, "options value")
    return options


def _zstd_dict(value: object, selector: str) -> object:
    """A `zstd_dict` as zstd reads it: a `ZstdDict`, or one with its use."""
    if _is_absent(value):
        return None
    if isinstance(value, ZstdDict):
        return value._native
    if isinstance(value, Tuple):
        pair = list(value)
        if len(pair) == 2 and isinstance(pair[0], ZstdDict):
            return (pair[0]._native, an_int(pair[1], selector, "zstd_dict"))
    raise mirrors.TypeError(
        f"#{selector}'s zstd_dict must be a ZstdDict, got {article(type(value).__name__)}"
    )


def _samples(value: object, selector: str) -> list[bytes]:
    return [
        bytes(bytes_like(sample, selector)) for sample in a_collection(value, selector)
    ]


@final
class ZstdDict(Object, name="ZstdDict"):
    """A dictionary of samples zstd compresses against: `Zstd.ZstdDict(content)`.

    `dict_content` and `dict_id` are attributes, as in Python; the three
    `as_*` attributes answer the dictionary paired with how zstd loads it,
    which `zstd_dict` takes as the dictionary itself.
    """

    __slots__ = ("_native",)

    def __init__(
        self, dict_content: object, /, *, is_raw: Boolean | bool = False
    ) -> None:
        self._native = answer(
            zstd.ZstdDict,
            bytes_like(dict_content, "ZstdDict"),
            is_raw=a_flag(is_raw, "ZstdDict", "is_raw"),
        )

    @classmethod
    def _of(cls, native: zstd.ZstdDict) -> ZstdDict:
        made = object.__new__(cls)
        made._native = native
        return made

    def len(self) -> Int:
        return Int(len(self))

    def __len__(self) -> int:
        return len(self._native)

    @property
    def dict_content(self) -> Bytes:
        return Bytes(self._native.dict_content)

    @property
    def dict_id(self) -> Int:
        return Int(self._native.dict_id)

    def _paired(self, pair: tuple[zstd.ZstdDict, int]) -> Tuple:
        return Tuple(self, Int(pair[1]))

    @property
    def as_digested_dict(self) -> Tuple:
        return self._paired(self._native.as_digested_dict)

    @property
    def as_undigested_dict(self) -> Tuple:
        return self._paired(self._native.as_undigested_dict)

    @property
    def as_prefix(self) -> Tuple:
        return self._paired(self._native.as_prefix)


@final
class FrameInfo(Object, name="FrameInfo"):
    """What `Zstd.get_frame_info` reads off a frame's header.

    `decompressed_size` is `none` when the header does not hold it.
    """

    __slots__ = ("_native",)

    def __init__(self, native: object) -> None:
        self._native = native

    @property
    def decompressed_size(self) -> Int | NoneClass:
        size = cast("Any", self._native).decompressed_size
        return none if size is None else Int(size)

    @property
    def dictionary_id(self) -> Int:
        return Int(cast("Any", self._native).dictionary_id)


@final
class ZstdCompressor(Object, name="ZstdCompressor"):
    """A compressor fed one piece at a time: `Zstd.ZstdCompressor()`.

    `CONTINUE`, `FLUSH_BLOCK` and `FLUSH_FRAME` are the modes `compress` and
    `flush` take, and `last_mode` is an attribute, as in Python.
    """

    __slots__ = ("_native",)

    CONTINUE = Int(zstd.ZstdCompressor.CONTINUE)
    FLUSH_BLOCK = Int(zstd.ZstdCompressor.FLUSH_BLOCK)
    FLUSH_FRAME = Int(zstd.ZstdCompressor.FLUSH_FRAME)

    def __init__(
        self, level: Number = None, options: Options = None, zstd_dict: object = None
    ) -> None:
        selector = "ZstdCompressor"
        self._native = answer(
            zstd.ZstdCompressor,
            _optional_int(level, selector, "level"),
            _options(options, selector),
            _zstd_dict(zstd_dict, selector),
        )

    def compress(
        self, data: object, /, mode: Int | int = zstd.ZstdCompressor.CONTINUE
    ) -> Bytes:
        return Bytes(
            answer(
                self._native.compress,
                bytes_like(data, "compress"),
                an_int(mode, "compress", "mode"),
            )
        )

    def flush(self, mode: Int | int = zstd.ZstdCompressor.FLUSH_FRAME) -> Bytes:
        return Bytes(answer(self._native.flush, an_int(mode, "flush", "mode")))

    def set_pledged_input_size(self, size: Number, /) -> NoneClass:
        raw = _optional_int(size, "set_pledged_input_size", "size")
        if self._native.last_mode != zstd.ZstdCompressor.FLUSH_FRAME:
            # zstd's own sentence names the message as a call.
            raise mirrors.ValueError(
                "#set_pledged_input_size is sent before a frame's first "
                "compress, when last_mode is FLUSH_FRAME"
            )
        answer(self._native.set_pledged_input_size, raw)
        return none

    @property
    def last_mode(self) -> Int:
        return Int(self._native.last_mode)


@final
class ZstdDecompressor(Object, name="ZstdDecompressor"):
    """A decompressor fed one piece at a time: `Zstd.ZstdDecompressor()`.

    `eof`, `unused_data` and `needs_input` are attributes, as in Python.
    """

    __slots__ = ("_native",)

    def __init__(self, zstd_dict: object = None, options: Options = None) -> None:
        selector = "ZstdDecompressor"
        self._native = answer(
            zstd.ZstdDecompressor,
            _zstd_dict(zstd_dict, selector),
            _options(options, selector),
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
    def eof(self) -> Boolean:
        return to_boolean(self._native.eof)

    @property
    def unused_data(self) -> Bytes:
        return Bytes(self._native.unused_data)

    @property
    def needs_input(self) -> Boolean:
        return to_boolean(self._native.needs_input)


@final
class Zstd(Object, name="Zstd"):
    """Python's `compression.zstd`, as a class: `Zstd.compress(b"data")`.

    Every name in Python 3.15's `compression.zstd.__all__` but `ZstdFile`,
    whose instances `open` answers as a `File`. `tests/test_types/test_zstd.py`
    holds the class to it, so a name a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    COMPRESSION_LEVEL_DEFAULT = Int(zstd.COMPRESSION_LEVEL_DEFAULT)
    zstd_version = Str(zstd.zstd_version)
    zstd_version_info = Tuple(*(Int(part) for part in zstd.zstd_version_info))

    CompressionParameter = CompressionParameter
    DecompressionParameter = DecompressionParameter
    Strategy = Strategy
    ZstdCompressor = ZstdCompressor
    ZstdDecompressor = ZstdDecompressor
    ZstdDict = ZstdDict
    ZstdError = ZstdError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Zstd has no instances — send its functions to the class, "
            'as in Zstd.compress(b"data")'
        )

    @staticmethod
    def compress(
        data: object,
        level: Number = None,
        options: Options = None,
        zstd_dict: object = None,
    ) -> Bytes:
        return Bytes(
            answer(
                zstd.compress,
                bytes_like(data, "compress"),
                _optional_int(level, "compress", "level"),
                _options(options, "compress"),
                _zstd_dict(zstd_dict, "compress"),
            )
        )

    @staticmethod
    def decompress(
        data: object, zstd_dict: object = None, options: Options = None
    ) -> Bytes:
        return Bytes(
            answer(
                zstd.decompress,
                bytes_like(data, "decompress"),
                _zstd_dict(zstd_dict, "decompress"),
                _options(options, "decompress"),
            )
        )

    @staticmethod
    def train_dict(samples: object, dict_size: Int | int) -> ZstdDict:
        return ZstdDict._of(
            answer(
                zstd.train_dict,
                _samples(samples, "train_dict"),
                an_int(dict_size, "train_dict", "dict_size"),
            )
        )

    @staticmethod
    def finalize_dict(
        zstd_dict: object, /, samples: object, dict_size: Int | int, level: Int | int
    ) -> ZstdDict:
        if not isinstance(zstd_dict, ZstdDict):
            raise mirrors.TypeError(
                "#finalize_dict's zstd_dict must be a ZstdDict, "
                f"got {article(type(zstd_dict).__name__)}"
            )
        return ZstdDict._of(
            answer(
                zstd.finalize_dict,
                zstd_dict._native,
                _samples(samples, "finalize_dict"),
                an_int(dict_size, "finalize_dict", "dict_size"),
                an_int(level, "finalize_dict", "level"),
            )
        )

    @staticmethod
    def get_frame_info(frame_buffer: object) -> FrameInfo:
        return FrameInfo(
            answer(zstd.get_frame_info, bytes_like(frame_buffer, "get_frame_info"))
        )

    @staticmethod
    def get_frame_size(frame_buffer: object) -> Int:
        return Int(
            answer(zstd.get_frame_size, bytes_like(frame_buffer, "get_frame_size"))
        )

    @staticmethod
    def open(  # noqa: PLR0913 — zstd's own parameters
        file: object,
        /,
        mode: Text = None,
        *,
        level: Number = None,
        options: Options = None,
        zstd_dict: object = None,
        encoding: Text = None,
        errors: Text = None,
        newline: Text = None,
    ) -> File:
        raw_mode = a_text(mode, "open", "mode", "rb")
        native = answer(
            zstd.open,
            target(file, "open"),
            raw_mode,
            level=_optional_int(level, "open", "level"),
            options=_options(options, "open"),
            zstd_dict=_zstd_dict(zstd_dict, "open"),
            encoding=optional_text(encoding, "open", "encoding"),
            errors=optional_text(errors, "open", "errors"),
            newline=optional_text(newline, "open", "newline"),
        )
        return File._of(native, binary="t" not in raw_mode)
