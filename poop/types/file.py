"""`File`, what `Path.open` answers: Python's file object as a POOP value.

A text file reads and writes `str`, a binary one `bytes`, as in Python. It is
a context manager for `With`, which closes it, and it walks its lines with
every collection message (`f.do(lambda line: line.print())`), as a Python
file is its own iterator.
"""

import io
from typing import TYPE_CHECKING, Any, Never, Self

from poop.types import mirrors
from poop.types._argument import a_collection, an_int, bytes_like
from poop.types._hooked import past
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raw import Buffer, _faithful
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.byte_array import ByteArray
    from poop.types.memory_view import MemoryView
    from poop.types.none import NoneClass


def _answer(fn: Callable[..., Any], *args: object) -> Any:  # noqa: ANN401 — the answer is the native's
    # circular: path_ imports this module
    from poop.types.path_ import answer  # noqa: PLC0415

    return answer(fn, *args)


class _Lines:
    """A file's lines from where it stands, asked for one at a time.

    Not a generator, which stays spent: a file at its end that is sent `seek`,
    or that grew, has lines again, as Python's has.
    """

    __slots__ = ("_of",)

    def __init__(self, of: File) -> None:
        self._of = of

    def __iter__(self) -> Self:
        return self

    def __next__(self) -> Str | Bytes:
        file = self._of._file
        # Python's `BytesIO` finds its next line without sending `readline`.
        if isinstance(file, io.BytesIO):
            file = past(file)
        line = _answer(file.readline)
        if not line:
            raise mirrors.StopIteration
        return self._of._wrap(line)


class File(_IteratorBase[Any], name="File"):
    """An open file: `With(Path("a.txt").open("w"), lambda f: f.write("hi"))`.

    Not final: `Io.StringIO` and `Io.BytesIO` are files kept in memory, and
    add what Python's add (ADR 159).
    """

    __slots__ = ("__weakref__", "_binary", "_file")

    _file: io.IOBase
    _binary: bool

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            'File has no constructor — a path opens one, as in Path("a.txt").open()'
        )

    @classmethod
    def _of(cls, native: io.IOBase, *, binary: bool) -> File:
        file = object.__new__(cls)
        file._file = native
        file._binary = binary
        _IteratorBase.__init__(file, _Lines(file))
        return file

    def _wrap(self, native: str | bytes) -> Str | Bytes:
        return Bytes(native) if isinstance(native, bytes) else Str(native)

    def _data(self, value: object, selector: str) -> str | Buffer:
        if self._binary:
            return bytes_like(value, selector)
        raw = _faithful(value)
        if isinstance(raw, str):
            return raw
        raise mirrors.TypeError(
            f"#{selector} expects a str, got {article(type(value).__name__)}"
        )

    # --- reading ---

    def read(self, size: Int | None = None) -> Str | Bytes:
        return self._wrap(
            _answer(past(self._file).read, an_int(size, "read", "size", -1))
        )

    def readline(self, size: Int | None = None) -> Str | Bytes:
        return self._wrap(
            _answer(past(self._file).readline, an_int(size, "readline", "size", -1))
        )

    def readlines(self, hint: Int | None = None) -> List:
        lines = _answer(
            past(self._file).readlines, an_int(hint, "readlines", "hint", -1)
        )
        return List(*(self._wrap(line) for line in lines))

    def readinto(self, b: ByteArray | MemoryView) -> Int | NoneClass:
        """Fills a `bytearray` with what the file holds next: how many bytes."""
        return self._filled("readinto", b)

    def _filled(self, name: str, b: object) -> Int | NoneClass:
        if not self._binary:
            raise mirrors.TypeError(
                f"#{name} reads bytes — open the file in binary mode"
            )
        buffer = bytes_like(b, name)
        if memoryview(buffer).readonly:
            raise mirrors.TypeError(
                f"#{name} writes to a bytearray or to a memoryview of one, "
                f"got {article(type(b).__name__)}"
            )
        count = _answer(getattr(past(self._file), name), buffer)
        # A stream that would block has read nothing, as Python says it.
        return none if count is None else Int(count)

    # --- writing ---

    def write(self, data: object) -> Int:
        return Int(_answer(past(self._file).write, self._data(data, "write")))

    def writelines(self, lines: object) -> NoneClass:
        # Each is written as it is met, as Python writes them.
        natives = (
            self._data(line, "writelines") for line in a_collection(lines, "writelines")
        )
        _answer(past(self._file).writelines, natives)
        return none

    def truncate(self, size: Int | None = None) -> Int:
        native = (
            None if size is None or size is none else an_int(size, "truncate", "size")
        )
        return Int(_answer(past(self._file).truncate, native))

    def flush(self) -> NoneClass:
        _answer(past(self._file).flush)
        return none

    # --- position ---

    def seek(self, offset: Int, whence: Int | None = None) -> Int:
        # A line `has_next` read ahead is of the place the file leaves.
        self._buffered()
        return Int(
            _answer(
                past(self._file).seek,
                an_int(offset, "seek", "offset"),
                an_int(whence, "seek", "whence", 0),
            )
        )

    def tell(self) -> Int:
        return Int(_answer(past(self._file).tell))

    # --- state ---

    def close(self) -> NoneClass:
        _answer(past(self._file).close)
        return none

    @property
    def closed(self) -> Boolean:
        return to_boolean(self._file.closed)

    def readable(self) -> Boolean:
        return to_boolean(_answer(past(self._file).readable))

    def writable(self) -> Boolean:
        return to_boolean(_answer(past(self._file).writable))

    def seekable(self) -> Boolean:
        return to_boolean(_answer(past(self._file).seekable))

    def isatty(self) -> Boolean:
        return to_boolean(_answer(past(self._file).isatty))

    @property
    def name(self) -> Str:
        return Str(str(getattr(self._file, "name", "")))

    @property
    def mode(self) -> Str:
        return Str(str(getattr(self._file, "mode", "")))

    @property
    def encoding(self) -> Str | NoneClass:
        encoding = getattr(self._file, "encoding", None)
        return none if encoding is None else Str(encoding)

    # --- `With` ---

    def __enter__(self) -> Self:
        if self._file.closed:
            raise mirrors.ValueError("I/O operation on closed file")
        return self

    def __exit__(self, *_exc: object) -> None:
        # The native's own exit: a named temporary file is deleted by it, and
        # not by `close`, when `delete_on_close` is false.
        self._file.__exit__(None, None, None)

    def __str__(self) -> str:
        return f"<File name={self.name._value!r} mode={self.mode._value!r}>"
