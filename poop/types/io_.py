"""`Io`, the injected class that mirrors part of Python's `io` module.

Built as `Zipfile` is
(`doc/adr/0159-io-is-an-injected-class-mirroring-part-of-the-io-module.md`):
its constants and exceptions are attributes, `text_encoding` is a message of
the class, and `StringIO`, `BytesIO` and `TextIOWrapper` are reached through
it. A stream in memory is a `File`, so every message that takes a `File`
takes one; `StringIO` and `BytesIO` add what Python's add, `getvalue` first.
`open`, `FileIO` and the buffered classes open a file by its name, which only
`Path` does in POOP (ADR 111), so they are left out.
"""

import io
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int, bytes_like
from poop.types._bridge import to_python
from poop.types._filelike import filelike
from poop.types._hooked import crossing, hooked, past
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.file import File, _answer, _Lines
from poop.types.int import Int
from poop.types.memory_view import MemoryView
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from poop.types.byte_array import ByteArray
    from poop.types.none import NoneClass

    type Text = Str | NoneClass | None
    type Flag = Boolean | bool


# `io.UnsupportedOperation` derives from both `OSError` and `ValueError`; a
# mirror has one parent, and `OSError` is the one a file's other failures
# share.
UnsupportedOperation = module_mirror(io.UnsupportedOperation, "OSError")


def _newline(value: object, selector: str, default: str | None) -> str | None:
    """A `newline` argument: `None` means universal newlines, as in Python."""
    if value is none or value is None:
        return None
    if value is _UNSET:
        return default
    return a_text(value, selector, "newline", "")


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


# A `newline` left out, told apart from one passed as `None`.
_UNSET = object()


def _write(poop: Any, data: Any) -> object:  # noqa: ANN401 — a program's file, text or bytes
    """The hook of `write`, which is handed bytes as a `memoryview` too."""
    return to_python(poop.write(Str(data) if isinstance(data, str) else Bytes(data)))


# What Python's modules ask a file they are handed, `print` and `Csv.writer`
# among them, and what a file asks itself.
_HOOKS = {
    "write": _write,
    **{
        name: crossing(name)
        for name in (
            "read",
            "read1",
            "readline",
            "readlines",
            "writelines",
            "truncate",
            "flush",
            "seek",
            "tell",
            "close",
            "readable",
            "writable",
            "seekable",
            "isatty",
            "fileno",
        )
    },
}


def _in_memory[F: File](cls: type[F], native: type[io.IOBase]) -> F:
    """An empty file of `cls`, whose native twin sends it what `cls` overrides."""
    file = object.__new__(cls)
    file._file = hooked(native, file, _HOOKS)()
    file._binary = native is io.BytesIO
    _IteratorBase.__init__(file, _Lines(file))
    return file


@final
class StringIO(File, name="StringIO"):
    """Text kept in memory, read and written as a file: `Io.StringIO("a\\nb")`."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Self:
        # What `__init__` is for, so a subclass takes arguments of its own.
        return _in_memory(cls, io.StringIO)

    def __init__(self, initial_value: object = "", newline: object = _UNSET) -> None:
        text = a_text(initial_value, "StringIO", "initial_value", "")
        ending = _newline(newline, "StringIO", "\n")
        # The native `__new__` made, filled: a second one would leave the first
        # to be collected, and closed through a program's own `close`.
        _answer(self._file.__init__, text, ending)

    @property
    def _memory(self) -> io.StringIO:
        return cast("io.StringIO", self._file)

    def getvalue(self) -> Str:
        return Str(_answer(self._memory.getvalue))

    @property
    def newlines(self) -> Str | Object:
        seen = cast("io.StringIO", self._file).newlines
        if seen is None:
            return none
        if isinstance(seen, tuple):
            from poop.types.tuple import Tuple  # noqa: PLC0415 — only here

            return Tuple(*(Str(s) for s in seen))
        return Str(seen)

    @property
    def line_buffering(self) -> Boolean:
        return to_boolean(cast("io.StringIO", self._file).line_buffering)

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class BytesIO(File, name="BytesIO"):
    """Bytes kept in memory, read and written as a file: `Io.BytesIO(b"ab")`."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Self:
        return _in_memory(cls, io.BytesIO)

    def __init__(self, initial_bytes: object = b"") -> None:
        data = (
            b"" if _is_absent(initial_bytes) else bytes_like(initial_bytes, "BytesIO")
        )
        _answer(self._file.__init__, data)

    @property
    def _memory(self) -> io.BytesIO:
        return cast("io.BytesIO", self._file)

    def getvalue(self) -> Bytes:
        return Bytes(_answer(self._memory.getvalue))

    def getbuffer(self) -> MemoryView:
        return MemoryView(_answer(self._memory.getbuffer))

    def read1(self, size: Int | None = None) -> Bytes:
        return Bytes(_answer(past(self._file).read1, an_int(size, "read1", "size", -1)))

    def readinto1(self, b: ByteArray | MemoryView) -> Int | NoneClass:
        return self._filled("readinto1", b)

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


def _text_wrapper(  # noqa: PLR0913, PLR0917 — io's own parameters
    buffer: object,
    encoding: Text = None,
    errors: Text = None,
    newline: object = None,
    line_buffering: Flag = False,
    write_through: Flag = False,
) -> File:
    """A binary `File` read and written as text, as `io.TextIOWrapper` is."""
    selector = "TextIOWrapper"
    held = filelike(buffer)
    if isinstance(buffer, File) and buffer._binary:
        held = buffer._file
    if held is None:
        raise mirrors.TypeError(
            f"#{selector} expects a file opened as bytes, "
            f"got {article(type(buffer).__name__)}"
        )
    native = _answer(
        io.TextIOWrapper,
        held,
        None if _is_absent(encoding) else a_text(encoding, selector, "encoding", ""),
        None if _is_absent(errors) else a_text(errors, selector, "errors", ""),
        None if _is_absent(newline) else a_text(newline, selector, "newline", ""),
        _flag(line_buffering, selector, "line_buffering"),
        _flag(write_through, selector, "write_through"),
    )
    return File._of(native, binary=False)


@final
class Io(Object, name="Io"):
    """Python's `io`, as a class: `Io.StringIO()`, `Io.BytesIO(b"ab")`.

    Every name in Python 3.15's `io.__all__` but those ADR 159 leaves out.
    `tests/test_types/test_io.py` holds the class to the rest, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    SEEK_SET = Int(io.SEEK_SET)
    SEEK_CUR = Int(io.SEEK_CUR)
    SEEK_END = Int(io.SEEK_END)
    DEFAULT_BUFFER_SIZE = Int(io.DEFAULT_BUFFER_SIZE)

    UnsupportedOperation = UnsupportedOperation
    BlockingIOError = mirrors.BlockingIOError

    StringIO = StringIO
    BytesIO = BytesIO
    TextIOWrapper = staticmethod(_text_wrapper)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Io has no instances — send its functions to the class, as in Io.StringIO()"
        )

    @staticmethod
    def text_encoding(encoding: object, stacklevel: Int | int = 2) -> Str:
        an_int(stacklevel, "text_encoding", "stacklevel")
        if _is_absent(encoding):
            return Str(io.text_encoding(None))
        raw = _faithful(encoding)
        if isinstance(raw, str):
            return Str(raw)
        raise mirrors.TypeError(
            "#text_encoding's encoding must be a str, "
            f"got {article(type(encoding).__name__)}"
        )
