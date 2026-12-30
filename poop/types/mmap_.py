"""`Mmap`, the injected class that mirrors Python's `mmap` module.

Built as `Cmd` is
(`doc/adr/0204-mmap-maps-a-file-opened-as-bytes.md`): the class holds
`mmap.mmap`, the four `ACCESS_*` modes, `PAGESIZE` and
`ALLOCATIONGRANULARITY`, and `error`, which is `OSError` as in Python. A map
is built from a file's descriptor, as Python's is, from the `File` itself,
opened as bytes, or from `-1` for memory no file backs. It answers Python's messages, with `at`, `at_put` and `slice` where
Python subscripts it.
"""

import mmap as _mmap
from typing import TYPE_CHECKING, Any, Never, Self, final

from poop.types import mirrors
from poop.types._argument import an_int, bytes_like
from poop.types._at import at_index, indexing
from poop.types._iterable_mixin import _IterableMixin
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.file import File
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import answer
from poop.types.slice import _resolve_py_slice

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types._index import Index
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.slice import Slice


def _answer(fn: Any, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the native's answer
    """`fn`'s answer, with a failure raised as its mirror.

    `Path`'s `answer` mirrors an `OSError` and a `ValueError`. A map also
    raises `OverflowError`, for a byte past 255 or an offset past what a C
    `ssize_t` holds, and its sentence names no construct POOP forbids, so it
    passes through (ADR 38) under the mirror `except_` catches.
    """
    try:
        return answer(fn, *args, **kwargs)
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None


def _descriptor(file: object) -> int:
    """The descriptor `file` is, or the one behind a `File` opened as bytes."""
    if isinstance(file, File) and file._binary:
        # A closed file has no descriptor: `I/O operation on closed file`.
        return _answer(file._file.fileno)
    raw = _faithful(file)
    if isinstance(raw, int):
        return int(raw)
    raise mirrors.TypeError(
        "#mmap's file must be a descriptor, a file opened as bytes, or -1 for "
        f"memory no file backs, got {article(type(file).__name__)}"
    )


def _optional_int(value: object, selector: str, role: str) -> int | None:
    return None if _is_absent(value) else an_int(value, selector, role)


@final
class mmap(_IterableMixin[Bytes], Object, name="mmap"):  # noqa: N801 — mmap's own name
    """A file, or memory, mapped as bytes: `Mmap.mmap(f, 0)`."""

    __slots__ = (
        "__weakref__",
        "_raw",
    )

    _raw: _mmap.mmap

    @property
    def _value(self) -> _mmap.mmap:
        """What an argument that is bytes-like reads."""
        return self._raw

    def __init__(
        self,
        file: object,
        length: object,
        access: object = _mmap.ACCESS_DEFAULT,
        offset: object = 0,
    ) -> None:
        fd = _descriptor(file)
        size = an_int(length, "mmap", "length")
        mode = an_int(access, "mmap", "access")
        start = an_int(offset, "mmap", "offset")
        self._raw = _answer(_mmap.mmap, fd, size, access=mode, offset=start)

    def _do(self, fn: Any, *args: object) -> Any:  # noqa: ANN401 — the native's answer
        return _answer(fn, *args)

    # What a sequence of bytes answers.

    def len(self) -> Int:
        return Int(self._do(len, self._raw))

    def __len__(self) -> int:
        return len(self._raw)

    def __iter__(self) -> Iterator[Bytes]:
        # Python walks one by its bytes, each a `bytes` of its own.
        return (Bytes(self._raw[i : i + 1]) for i in range(len(self._raw)))

    def at(self, index: Index) -> Int:
        return Int(self._do(at_index, self._raw, index, self))

    def at_put(self, index: Index, byte: object) -> Self:
        value = an_int(byte, "at_put", "byte")
        with indexing(self, self._raw, index, "at_put"):
            self._do(self._raw.__setitem__, index, value)
        return self

    def slice(
        self,
        start_or_slice: Index | Slice | NoneClass | None,
        stop: Index | NoneClass | None = None,
        step: Index | NoneClass | None = None,
    ) -> Bytes:
        span = _resolve_py_slice(start_or_slice, stop, step)
        return Bytes(self._do(self._raw.__getitem__, span))

    # `mmap`'s own messages.

    def close(self) -> NoneClass:
        self._raw.close()
        return none

    @property
    def closed(self) -> Boolean:
        return to_boolean(self._raw.closed)

    def find(self, sub: object, start: object = None, end: object = None) -> Int:
        return Int(
            self._do(
                self._raw.find,
                bytes_like(sub, "find"),
                _optional_int(start, "find", "start"),
                _optional_int(end, "find", "end"),
            )
        )

    def rfind(self, sub: object, start: object = None, end: object = None) -> Int:
        return Int(
            self._do(
                self._raw.rfind,
                bytes_like(sub, "rfind"),
                _optional_int(start, "rfind", "start"),
                _optional_int(end, "rfind", "end"),
            )
        )

    def flush(self, offset: object = 0, size: object = -1) -> NoneClass:
        self._do(
            self._raw.flush,
            an_int(offset, "flush", "offset"),
            an_int(size, "flush", "size"),
        )
        return none

    def move(self, dest: object, src: object, count: object) -> NoneClass:
        self._do(
            self._raw.move,
            an_int(dest, "move", "dest"),
            an_int(src, "move", "src"),
            an_int(count, "move", "count"),
        )
        return none

    def read(self, n: object = None) -> Bytes:
        return Bytes(self._do(self._raw.read, _optional_int(n, "read", "n")))

    def read_byte(self) -> Int:
        return Int(self._do(self._raw.read_byte))

    def readline(self) -> Bytes:
        return Bytes(self._do(self._raw.readline))

    def resize(self, newsize: object) -> NoneClass:
        self._do(self._raw.resize, an_int(newsize, "resize", "newsize"))
        return none

    def seek(self, pos: object, whence: object = 0) -> Int:
        return Int(
            self._do(
                self._raw.seek,
                an_int(pos, "seek", "pos"),
                an_int(whence, "seek", "whence"),
            )
        )

    def seekable(self) -> Boolean:
        return to_boolean(self._do(self._raw.seekable))

    def size(self) -> Int:
        return Int(self._do(self._raw.size))

    def tell(self) -> Int:
        return Int(self._do(self._raw.tell))

    def write(self, data: object) -> Int:
        return Int(self._do(self._raw.write, bytes_like(data, "write")))

    def write_byte(self, byte: object) -> NoneClass:
        self._do(self._raw.write_byte, an_int(byte, "write_byte", "byte"))
        return none

    # --- `With` ---

    def __enter__(self) -> Self:
        if self._raw.closed:
            raise mirrors.ValueError("mmap closed or invalid")
        return self

    def __exit__(self, *_exc: object) -> None:
        self._raw.close()

    def __str__(self) -> str:
        state = "closed" if self._raw.closed else f"length={len(self._raw)}"
        return f"<{type(self).__name__} {state}>"


@final
class Mmap(Object, name="Mmap"):
    """Python's `mmap`, as a class: `Mmap.mmap(f, 0)`.

    `mmap.mmap`, the access modes and the sizes; the Unix flags, protections
    and advice are left out (ADR 204).
    """

    __slots__ = ()

    mmap = mmap
    error = mirrors.OSError
    ACCESS_DEFAULT = Int(_mmap.ACCESS_DEFAULT)
    ACCESS_READ = Int(_mmap.ACCESS_READ)
    ACCESS_WRITE = Int(_mmap.ACCESS_WRITE)
    ACCESS_COPY = Int(_mmap.ACCESS_COPY)
    PAGESIZE = Int(_mmap.PAGESIZE)
    ALLOCATIONGRANULARITY = Int(_mmap.ALLOCATIONGRANULARITY)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Mmap has no instances — map a file opened as bytes, "
            'as in Mmap.mmap(Path("data.bin").open("r+b"), 0)'
        )
