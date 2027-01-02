"""`File`, what `Path.open` answers: Python's file object as a POOP value.

A text file reads and writes `str`, a binary one `bytes`, as in Python. It is
a context manager for `With`, which closes it, and it walks its lines with
every collection message (`f.do(lambda line: line.print())`), as a Python
file is its own iterator.
"""

import io
from functools import partial
from typing import TYPE_CHECKING, Any, Never, Self

from poop.types import mirrors
from poop.types._argument import (
    a_buffer_to_fill,
    a_collection,
    a_text,
    an_int,
    bytes_like,
)
from poop.types._hooked import past
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import Buffer, _faithful
from poop.types._selectors import not_understood
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import MessageNotUnderstood
from poop.types.string import Str
from poop.types.tuple import Tuple

# circular: _bridge imports this module
lazy from poop.types._bridge import to_poop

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


_OF_ANOTHER_KIND = "Python's file of this kind does not answer it"


def _wrapped(native: str | bytes) -> Str | Bytes:
    return Bytes(native) if isinstance(native, bytes) else Str(native)


class _Lines:
    """A file's lines from where it stands, asked for one at a time.

    Not a generator, which stays spent: a file at its end that is sent `seek`,
    or that grew, has lines again, as Python's has.

    It holds the native file and not the `File`, which holds it: a file the
    program lets go of must be closed then, with what it wrote saved, and one
    in a cycle is only closed when Python next looks for cycles.
    """

    __slots__ = ("_file",)

    def __init__(self, file: io.IOBase) -> None:
        self._file = file

    def __iter__(self) -> Self:
        return self

    def __next__(self) -> Str | Bytes:
        file = self._file
        # Python's `BytesIO` finds its next line without sending `readline`.
        if isinstance(file, io.BytesIO):
            file = past(file)
        line = _answer(file.readline)
        if not line and isinstance(file, io.TextIOWrapper) and file.seekable():
            # Only the end that `next` finds lets `tell` answer again, after a
            # `readlines(hint)`.
            line = _answer(next, file, "")
        if not line:
            raise mirrors.StopIteration
        return _wrapped(line)


class File(_IteratorBase[Any], name="File"):
    """An open file: `With(Path("a.txt").open("w"), lambda f: f.write("hi"))`.

    Not final: `Io.StringIO` and `Io.BytesIO` are files kept in memory, and
    add what Python's add (ADR 159).
    """

    __slots__ = ("__weakref__", "_binary", "_file", "_under")

    _file: io.IOBase
    _binary: bool
    # The native this one reads through, and the object that stands for it.
    _under: tuple[object, object] | None

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            'File has no constructor — a path opens one, as in Path("a.txt").open()'
        )

    @classmethod
    def _of(cls, native: io.IOBase, *, binary: bool) -> File:
        file = object.__new__(cls)
        file._file = native
        file._binary = binary
        file._under = None
        _IteratorBase.__init__(file, _Lines(native))
        return file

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
        return _wrapped(
            _answer(past(self._file).read, an_int(size, "read", "size", -1))
        )

    def readline(self, size: Int | None = None) -> Str | Bytes:
        return _wrapped(
            _answer(past(self._file).readline, an_int(size, "readline", "size", -1))
        )

    def readlines(self, hint: Int | None = None) -> List:
        lines = _answer(
            past(self._file).readlines, an_int(hint, "readlines", "hint", -1)
        )
        return List(*(_wrapped(line) for line in lines))

    def readinto(self, b: ByteArray | MemoryView) -> Int | NoneClass:
        """Fills a `bytearray` with what the file holds next: how many bytes."""
        return self._filled("readinto", b)

    def _filled(self, name: str, b: object) -> Int | NoneClass:
        if not self._binary:
            raise mirrors.TypeError(
                f"#{name} reads bytes — open the file in binary mode"
            )
        buffer = a_buffer_to_fill(b, name)
        count = _answer(getattr(past(self._file), name), buffer)
        # A stream that would block has read nothing, as Python says it.
        return none if count is None else Int(count)

    def read1(self, size: Int | None = None) -> Bytes:
        """What one read of the file under this one answers, or what is held."""
        read = self._own("read1")
        return Bytes(_answer(read, an_int(size, "read1", "size", -1)))

    def readinto1(self, b: ByteArray | MemoryView) -> Int | NoneClass:
        self._own("readinto1")
        return self._filled("readinto1", b)

    def readall(self) -> Bytes | NoneClass:
        rest = _answer(self._own("readall"))
        return none if rest is None else Bytes(rest)

    def peek(self, size: Int | None = None) -> Bytes:
        """The bytes read ahead, which the next read answers again."""
        peek = self._own("peek")
        return Bytes(_answer(peek, an_int(size, "peek", "size", 0)))

    # --- the file under this one ---

    def _own(self, name: str) -> Any:  # noqa: ANN401 — the native's method or value
        """What the native holds under `name`.

        Python has a class for text, for bytes and for a file with no buffer,
        each with messages the others lack, where POOP has `File`: one the
        native lacks is refused as a message no `File` answers.
        """
        try:
            return _answer(getattr, past(self._file), name)
        except AttributeError as exc:
            reraise_programs_own(exc)
        raise MessageNotUnderstood(
            not_understood(type(self).__name__, name, _OF_ANOTHER_KIND),
            name=name,
            obj=self,
        )

    def _standing_for(self, native: Any) -> object:  # noqa: ANN401 — a native file
        """The object for the file under this one: the same at each send.

        Python answers `None` once it was detached.
        """
        if native is None:
            return none
        if self._under is None or self._under[0] is not native:
            self._under = (native, File._of(native, binary=True))
        return self._under[1]

    @property
    def buffer(self) -> object:
        """The bytes under a file of text: `Sys.stdout.buffer.write(b"a")`."""
        return self._standing_for(self._own("buffer"))

    @property
    def raw(self) -> object:
        """The file with no buffer under one of bytes."""
        return self._standing_for(self._own("raw"))

    def detach(self) -> object:
        """The file under this one, which is of no use from then on."""
        return self._standing_for(_answer(self._own("detach")))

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
        return to_boolean(_answer(getattr, self._file, "closed"))

    def readable(self) -> Boolean:
        return to_boolean(_answer(past(self._file).readable))

    def writable(self) -> Boolean:
        return to_boolean(_answer(past(self._file).writable))

    def seekable(self) -> Boolean:
        return to_boolean(_answer(past(self._file).seekable))

    def isatty(self) -> Boolean:
        return to_boolean(_answer(past(self._file).isatty))

    def fileno(self) -> Int:
        return Int(_answer(past(self._file).fileno))

    @property
    def name(self) -> object:
        """The path it was opened by, or the descriptor: an `int`, as in Python."""
        return to_poop(self._own("name"))

    @property
    def mode(self) -> object:
        return to_poop(self._own("mode"))

    @property
    def encoding(self) -> Str | NoneClass:
        encoding = self._own("encoding")
        return none if encoding is None else Str(encoding)

    @property
    def errors(self) -> Str | NoneClass:
        errors = self._own("errors")
        return none if errors is None else Str(errors)

    @property
    def newlines(self) -> Str | Tuple | NoneClass:
        """The line endings read so far: none, one, or a tuple of them."""
        seen = self._own("newlines")
        if isinstance(seen, tuple):
            return Tuple(*map(Str, seen))
        return none if seen is None else Str(seen)

    @property
    def line_buffering(self) -> Boolean:
        return to_boolean(self._own("line_buffering"))

    @property
    def write_through(self) -> Boolean:
        return to_boolean(self._own("write_through"))

    @property
    def closefd(self) -> Boolean:
        return to_boolean(self._own("closefd"))

    def reconfigure(
        self,
        *,
        encoding: object = None,
        errors: object = None,
        newline: object = MISSING,
        line_buffering: object = None,
        write_through: object = None,
    ) -> NoneClass:
        """Changes how a file of text is coded: `Sys.stdout.reconfigure(errors="replace")`."""
        reconfigure = self._own("reconfigure")
        given: dict[str, object] = {}
        texts = {"encoding": encoding, "errors": errors}
        if newline is not MISSING:
            texts["newline"] = newline
        for role, value in texts.items():
            given[role] = (
                None if _is_absent(value) else a_text(value, "reconfigure", role, "")
            )
        flags = {"line_buffering": line_buffering, "write_through": write_through}
        for role, value in flags.items():
            given[role] = None if _is_absent(value) else as_flag(value)
            if given[role] is None and not _is_absent(value):
                raise mirrors.TypeError(
                    f"#reconfigure's {role} must be a bool, "
                    f"got {article(type(value).__name__)}"
                )
        _answer(partial(reconfigure, **given))
        return none

    # --- `With` ---

    def __enter__(self) -> Self:
        if self.closed:
            raise mirrors.ValueError("I/O operation on closed file")
        return self

    def __exit__(self, *_exc: object) -> None:
        # The native's own exit: a named temporary file is deleted by it, and
        # not by `close`, when `delete_on_close` is false.
        self._file.__exit__(None, None, None)

    def __str__(self) -> str:
        try:
            name = getattr(self._file, "name", "")
        except ValueError:  # detached from the file that has the name
            name = ""
        mode = getattr(self._file, "mode", "")
        return f"<File name={name!r} mode={mode!r}>"
