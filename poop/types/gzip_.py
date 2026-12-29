"""`Gzip`, the injected class that mirrors Python's `gzip` module.

Built as `Zlib` is
(`doc/adr/0121-gzip-is-an-injected-class-mirroring-the-gzip-module.md`): its
functions are messages of the class, under `gzip`'s names and with `gzip`'s
parameters. `open` answers the `File` that `Path.open` answers
(`doc/adr/0111-path-is-pathlib-s-path-and-reaches-the-disk-as-python-does.md`),
so a compressed file is read and written as any other.
"""

import gzip
import zlib
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_real_or_exact, a_text, an_int, bytes_like
from poop.types._filelike import filelike
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.path_ import answer as on_disk
from poop.types.zlib_ import error as zlib_error

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.float import Float
    from poop.types.int import Int
    from poop.types.none import NoneClass
    from poop.types.string import Str

    type Text = Str | NoneClass | None


BadGzipFile = module_mirror(gzip.BadGzipFile, "OSError")


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — gzip answers bytes or a file
    """`fn`'s answer, with a failure raised as its mirror.

    A failure on the disk is worded as `Path`'s are. `gzip`'s own sentences
    name the stream, never a call (`Not a gzipped file (b'he')`), so they pass
    through unchanged (ADR 38); only the class becomes the one `except_`
    catches. A deflate stream `zlib` cannot read is `Zlib.error`, as in Python.
    """
    try:
        return on_disk(fn, *args, **kwargs)
    except zlib.error as exc:
        reraise_programs_own(exc)
        raise zlib_error(str(exc)) from None
    except EOFError as exc:
        reraise_programs_own(exc)
        raise mirrors.EOFError(str(exc)) from None


def _target(value: object) -> object:
    """What `gzip.open` takes as its file: a name, a native path, or a file."""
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
        f"#open expects a str, a path or a file, got {article(type(value).__name__)}"
    )


def _optional_text(value: object, role: str) -> str | None:
    return None if _is_absent(value) else a_text(value, "open", role, "")


@final
class Gzip(Object, name="Gzip"):
    """Python's `gzip`, as a class: `Gzip.compress(b"data")`, `Gzip.open(path)`.

    Every name in Python 3.15's `gzip.__all__` but `GzipFile`, whose instances
    `open` answers as a `File`. `tests/test_types/test_gzip.py` holds the
    class to it, so a name a later Python adds fails the suite instead of
    going unmirrored.
    """

    __slots__ = ()

    BadGzipFile = BadGzipFile

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Gzip has no instances — send its functions to the class, "
            'as in Gzip.compress(b"data")'
        )

    @staticmethod
    def compress(
        data: object,
        compresslevel: Int | int = 6,
        *,
        mtime: Int | Float | NoneClass | int | None = 0,
    ) -> Bytes:
        return Bytes(
            answer(
                gzip.compress,
                bytes_like(data, "compress"),
                an_int(compresslevel, "compress", "compresslevel"),
                mtime=None if _is_absent(mtime) else a_real_or_exact(mtime, "compress"),
            )
        )

    @staticmethod
    def decompress(data: object) -> Bytes:
        return Bytes(answer(gzip.decompress, bytes_like(data, "decompress")))

    @staticmethod
    def open(  # noqa: PLR0913, PLR0917 — gzip's own parameters
        filename: object,
        mode: Text = None,
        compresslevel: Int | int = 6,
        encoding: Text = None,
        errors: Text = None,
        newline: Text = None,
    ) -> File:
        raw_mode = a_text(mode, "open", "mode", "rb")
        native = answer(
            gzip.open,
            _target(filename),
            raw_mode,
            an_int(compresslevel, "open", "compresslevel"),
            _optional_text(encoding, "encoding"),
            _optional_text(errors, "errors"),
            _optional_text(newline, "newline"),
        )
        return File._of(native, binary="t" not in raw_mode)
