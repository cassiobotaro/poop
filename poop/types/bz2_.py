"""`Bz2`, the injected class that mirrors Python's `bz2` module.

Built as `Gzip` is
(`doc/adr/0151-bz2-is-an-injected-class-mirroring-the-bz2-module.md`): its
functions are messages of the class, under `bz2`'s names and with `bz2`'s
parameters. `open` answers the `File` that `Path.open` answers
(`doc/adr/0111-path-is-pathlib-s-path-and-reaches-the-disk-as-python-does.md`),
so a compressed file is read and written as any other, and the streaming
`BZ2Compressor` and `BZ2Decompressor` are POOP types reached as attributes of
the class.
"""

import bz2
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int, bytes_like
from poop.types._filelike import filelike
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.file import File
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.path_ import answer as on_disk

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.int import Int
    from poop.types.none import NoneClass
    from poop.types.string import Str

    type Text = Str | NoneClass | None


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — bz2 answers bytes or a file
    """`fn`'s answer, with a failure raised as its mirror.

    A failure on the disk is worded as `Path`'s are, and a stream `bz2` cannot
    read is the `OSError` it is in Python (`Invalid data stream`). `bz2`'s
    sentences name the stream, never a call, so they pass through unchanged
    (ADR 38); only the class becomes the one `except_` catches.
    """
    try:
        return on_disk(fn, *args, **kwargs)
    except EOFError as exc:
        reraise_programs_own(exc)
        raise mirrors.EOFError(str(exc)) from None


def target(value: object, selector: str) -> object:
    """What a compressed `open` takes as its file: a name, a path, or a file."""
    value = pathed(value)
    if isinstance(value, File):
        return value._file
    if (own := filelike(value)) is not None:
        return own
    if isinstance(value, PurePath):
        return value._native
    raw = getattr(value, "_value", value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a str, a path or a file, "
        f"got {article(type(value).__name__)}"
    )


def optional_text(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else a_text(value, selector, role, "")


@final
class BZ2Compressor(Object, name="BZ2Compressor"):
    """A compressor fed one piece at a time: `Bz2.BZ2Compressor(9)`."""

    __slots__ = ("_native",)

    def __init__(self, compresslevel: Int | int = 9, /) -> None:
        self._native = answer(
            bz2.BZ2Compressor, an_int(compresslevel, "BZ2Compressor", "compresslevel")
        )

    def compress(self, data: object, /) -> Bytes:
        return Bytes(answer(self._native.compress, bytes_like(data, "compress")))

    def flush(self) -> Bytes:
        return Bytes(answer(self._native.flush))


@final
class BZ2Decompressor(Object, name="BZ2Decompressor"):
    """A decompressor fed one piece at a time: `Bz2.BZ2Decompressor()`.

    `eof`, `unused_data` and `needs_input` are attributes, as in Python.
    """

    __slots__ = ("_native",)

    def __init__(self) -> None:
        self._native = bz2.BZ2Decompressor()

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
class Bz2(Object, name="Bz2"):
    """Python's `bz2`, as a class: `Bz2.compress(b"data")`, `Bz2.open(path)`.

    Every name in Python 3.15's `bz2.__all__` but `BZ2File`, whose instances
    `open` answers as a `File`. `tests/test_types/test_bz2.py` holds the class
    to it, so a name a later Python adds fails the suite instead of going
    unmirrored.
    """

    __slots__ = ()

    BZ2Compressor = BZ2Compressor
    BZ2Decompressor = BZ2Decompressor

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Bz2 has no instances — send its functions to the class, "
            'as in Bz2.compress(b"data")'
        )

    @staticmethod
    def compress(data: object, compresslevel: Int | int = 9) -> Bytes:
        return Bytes(
            answer(
                bz2.compress,
                bytes_like(data, "compress"),
                an_int(compresslevel, "compress", "compresslevel"),
            )
        )

    @staticmethod
    def decompress(data: object) -> Bytes:
        return Bytes(answer(bz2.decompress, bytes_like(data, "decompress")))

    @staticmethod
    def open(  # noqa: PLR0913, PLR0917 — bz2's own parameters
        filename: object,
        mode: Text = None,
        compresslevel: Int | int = 9,
        encoding: Text = None,
        errors: Text = None,
        newline: Text = None,
    ) -> File:
        raw_mode = a_text(mode, "open", "mode", "rb")
        native = answer(
            bz2.open,
            target(filename, "open"),
            raw_mode,
            an_int(compresslevel, "open", "compresslevel"),
            optional_text(encoding, "open", "encoding"),
            optional_text(errors, "open", "errors"),
            optional_text(newline, "open", "newline"),
        )
        return File._of(native, binary="t" not in raw_mode)
