"""`Path`, Python's `pathlib.Path`, and on its class side the rest of `pathlib`.

One injected name, as a program writes it after `from pathlib import Path`
(`doc/adr/0111-path-is-pathlib-s-path-and-reaches-the-disk-as-python-does.md`).
`Path("data") / "in.txt"` is a path, and it reaches the disk as Python's does,
with no sandbox: a program reads, writes and deletes what the user running it
can. `PurePath`, `PurePosixPath`, `PureWindowsPath` and `UnsupportedOperation`
are attributes of `Path`.

Python's properties (`name`, `suffix`, `parent`, …) are read-only
attributes, as in Python: `p.suffix`. A failure on the disk is
raised as the mirror of the `OSError` CPython raised, worded without the
`[Errno N]` prefix.
"""

import functools
import os
import pathlib
from typing import TYPE_CHECKING, Any, Never, Self, final

from poop.types import mirrors
from poop.types._argument import a_block, a_text, an_int, bytes_like
from poop.types._hooked import begun, crossing, past, read, stands_for
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import PoopExcMeta, module_mirror, poop_class_of
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple
lazy from poop.types._bridge import to_poop, to_python

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator
    from types import NotImplementedType

    from poop.types.boolean import Boolean
    from poop.types.exceptions import Mirror
    from poop.types.none import NoneClass

    type Flag = Boolean | NoneClass | None
    type Text = Str | NoneClass | None


UnsupportedOperation = module_mirror(
    pathlib.UnsupportedOperation, "NotImplementedError"
)


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    """`fn`'s answer, with a failure raised as its mirror.

    An `OSError` is worded as its `strerror` and the paths it names, without
    CPython's `[Errno 2]`: `No such file or directory: 'in.txt'`. A
    `ValueError` from `pathlib` names the paths it refuses and passes through.
    """
    try:
        return fn(*args, **kwargs)
    except pathlib.UnsupportedOperation as exc:
        reraise_programs_own(exc)
        raise UnsupportedOperation(str(exc)) from None
    except OSError as exc:
        reraise_programs_own(exc)
        raise _mirrored(exc) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _mirrored(exc: OSError) -> Mirror:
    """The mirror of a native `OSError`; the program's own error is raised again.

    An error the program raised itself — from a signal handler, or a file of
    its own that a call reads — is already POOP's, with its class, its words
    and its cause, so it goes on as raised, as Python's would.
    """
    if isinstance(type(exc), PoopExcMeta):
        raise exc
    mirror: Any = poop_class_of(exc)
    if exc.strerror is None:
        made = mirror(str(exc))
    else:
        names = [
            # A call sent a descriptor names it where another names the path.
            repr(n if isinstance(n, int) else os.fsdecode(n))
            for n in (exc.filename, exc.filename2)
            if n is not None
        ]
        text = exc.strerror if not names else f"{exc.strerror}: {' -> '.join(names)}"
        made = mirror(text)
    # The sentence is POOP's and the fields are the native's, so a handler
    # reads `e.errno` and `e.filename` as Python's does (ADR 237).
    for field in ("errno", "strerror", "filename", "filename2"):
        vars(OSError)[field].__set__(made, getattr(exc, field))
    return made


def a_segment(value: object, selector: str) -> str | pathlib.PurePath:
    """The raw `str` or native path behind a path argument, or POOP's refusal."""
    value = pathed(value)
    if isinstance(value, PurePath):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a str or a path, got {article(type(value).__name__)}"
    )


def a_file_name(value: object, selector: str) -> str | bytes | pathlib.PurePath:
    """`a_segment` where Python hands the name to the system: a `bytes` goes too."""
    raw = _faithful(pathed(value))
    return raw if isinstance(raw, bytes) else a_segment(value, selector)


def _a_str(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, got {article(type(value).__name__)}"
    )


def _optional_text(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else a_text(value, selector, role, "")


def _optional_flag(value: object) -> bool | None:
    return None if _is_absent(value) else bool(value)


def _texts(natives: Iterable[str]) -> List:
    return List(*(Str(n) for n in natives))


def _seen(native: object) -> object:
    """What a path sends itself, as the program's override reads it."""
    if not isinstance(native, pathlib.PurePath):
        return to_poop(native)
    if (own := stands_for(native)) is not None and own._native is native:
        return own
    return next(k for k in _FLAVOURS if isinstance(native, k._flavour))._of(native)


def _sent(value: object) -> object:
    """What the program's override answers, as `pathlib` takes it."""
    if isinstance(value, (PurePath, StatResult, PathInfo)):
        return value._native
    if isinstance(value, File):
        return value._file
    if isinstance(value, _IteratorBase):
        return map(_sent, value)
    if isinstance(value, Tuple):
        return tuple(map(_sent, value))
    return to_python(value)


# What a path asks itself for: every message and every part Python's own answers.
_HOOKS = {
    name: read(name, _sent)
    if isinstance(getattr(pathlib.Path, name), property | functools.cached_property)
    else crossing(name, _seen, _sent)
    for name in dir(pathlib.Path)
    if not name.startswith("_") and name not in {"parser", "with_segments"}
} | {"__str__": str}

# How `pathlib` makes another path, which has to be of the program's class.
_OWN = {"with_segments": crossing("with_segments", _seen, _sent)}


class PurePath(Object, name="PurePath"):
    """A path as text, which never touches the disk: `Path.PurePath("a/b.txt")`.

    Built with the host's flavour, as Python's is. `PurePosixPath` and
    `PureWindowsPath` fix the flavour.
    """

    __slots__ = ("_native",)

    _native: pathlib.PurePath
    _flavour: type[pathlib.PurePath] = pathlib.PurePath

    def __init__(self, *segments: object) -> None:
        natives = [a_segment(s, type(self).__name__) for s in segments]
        if type(self).__module__ == "__main__":
            # The class `Path` answers with is the system's own.
            kind = type(self._flavour())
            answer(begun(self, kind, _HOOKS, _OWN), *natives)
        else:
            self._native = answer(self._flavour, *natives)

    @classmethod
    def _of(cls, native: pathlib.PurePath) -> Any:  # noqa: ANN401 — the receiver's own class
        path = object.__new__(cls)
        path._native = native
        return path

    def _again(self, native: pathlib.PurePath) -> Any:  # noqa: ANN401 — the receiver's own class
        if type(self).__module__ != "__main__":
            return type(self)._of(native)
        own = stands_for(native)
        if own is not None and own._native is native:
            return own
        return self.with_segments(Str(str(native)))

    def with_segments(self, *segments: object) -> Any:  # noqa: ANN401 — the receiver's own class
        """Another path of its class, which every message that answers one makes."""
        return type(self)(*segments)

    # --- Python's properties, as read-only attributes ---

    @property
    def name(self) -> Str:
        return Str(past(self._native).name)

    @property
    def suffix(self) -> Str:
        return Str(past(self._native).suffix)

    @property
    def suffixes(self) -> List:
        return _texts(past(self._native).suffixes)

    @property
    def stem(self) -> Str:
        return Str(past(self._native).stem)

    @property
    def parent(self) -> Any:  # noqa: ANN401 — the receiver's own class
        return self._again(past(self._native).parent)

    @property
    def parents(self) -> Tuple:
        return Tuple(*(self._again(p) for p in past(self._native).parents))

    @property
    def parts(self) -> Tuple:
        return Tuple(*(Str(p) for p in past(self._native).parts))

    @property
    def anchor(self) -> Str:
        return Str(past(self._native).anchor)

    @property
    def drive(self) -> Str:
        return Str(past(self._native).drive)

    @property
    def root(self) -> Str:
        return Str(past(self._native).root)

    # --- the pure methods ---

    def joinpath(self, *segments: object) -> Any:  # noqa: ANN401 — the receiver's own class
        natives = [a_segment(s, "joinpath") for s in segments]
        return self._again(answer(past(self._native).joinpath, *natives))

    def with_name(self, name: Str) -> Any:  # noqa: ANN401 — the receiver's own class
        raw = _a_str(name, "with_name", "name")
        return self._again(answer(past(self._native).with_name, raw))

    def with_stem(self, stem: Str) -> Any:  # noqa: ANN401 — the receiver's own class
        raw = _a_str(stem, "with_stem", "stem")
        return self._again(answer(past(self._native).with_stem, raw))

    def with_suffix(self, suffix: Str) -> Any:  # noqa: ANN401 — the receiver's own class
        raw = _a_str(suffix, "with_suffix", "suffix")
        return self._again(answer(past(self._native).with_suffix, raw))

    def relative_to(self, other: object, *, walk_up: Flag = None) -> Any:  # noqa: ANN401 — the receiver's own class
        native = a_segment(other, "relative_to")
        return self._again(
            answer(
                past(self._native).relative_to,
                native,
                walk_up=_unwrap_bool(walk_up, False),
            )
        )

    def is_relative_to(self, other: object) -> Boolean:
        native = a_segment(other, "is_relative_to")
        return to_boolean(past(self._native).is_relative_to(native))

    def full_match(self, pattern: object, *, case_sensitive: Flag = None) -> Boolean:
        native = a_segment(pattern, "full_match")
        return to_boolean(
            answer(
                past(self._native).full_match,
                native,
                case_sensitive=_optional_flag(case_sensitive),
            )
        )

    def match(self, path_pattern: object, *, case_sensitive: Flag = None) -> Boolean:
        native = a_segment(path_pattern, "match")
        return to_boolean(
            answer(
                past(self._native).match,
                native,
                case_sensitive=_optional_flag(case_sensitive),
            )
        )

    def as_posix(self) -> Str:
        return Str(past(self._native).as_posix())

    def is_absolute(self) -> Boolean:
        return to_boolean(past(self._native).is_absolute())

    # --- operators and slots ---

    def __truediv__(self, other: object) -> Any:  # noqa: ANN401 — the receiver's own class
        other = pathed(other)
        if not isinstance(other, PurePath) and not isinstance(_faithful(other), str):
            return NotImplemented
        return self._again(self._native / a_segment(other, "/"))

    def __rtruediv__(self, other: object) -> Any:  # noqa: ANN401 — the receiver's own class
        other = pathed(other)
        if not isinstance(_faithful(other), str):
            return NotImplemented
        return self._again(a_segment(other, "/") / self._native)

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, PurePath):
            return unequal(other)
        return to_boolean(self._native == other._native)

    def _ordered(
        self, other: object, op: Callable[[Any, Any], bool]
    ) -> Boolean | NotImplementedType:
        if (
            not isinstance(other, PurePath)
            or other._native.parser is not self._native.parser
        ):
            return NotImplemented
        return to_boolean(op(self._native, other._native))

    def __lt__(self, other: object) -> Boolean | NotImplementedType:
        return self._ordered(other, lambda a, b: a < b)

    def __le__(self, other: object) -> Boolean | NotImplementedType:
        return self._ordered(other, lambda a, b: a <= b)

    def __gt__(self, other: object) -> Boolean | NotImplementedType:
        return self._ordered(other, lambda a, b: a > b)

    def __ge__(self, other: object) -> Boolean | NotImplementedType:
        return self._ordered(other, lambda a, b: a >= b)

    def __hash__(self) -> int:
        return hash(self._native)

    def __fspath__(self) -> str:
        return str(self._native)

    def __bytes__(self) -> bytes:
        return bytes(self._native)

    def __str__(self) -> str:
        return past(self._native).__str__()

    def __repr__(self) -> str:
        return f"{type(self).__name__}({str(to_python(self.as_posix()))!r})"


@final
class PurePosixPath(PurePath, name="PurePosixPath"):
    """A POSIX path as text, on any system: `Path.PurePosixPath("/etc/hosts")`."""

    __slots__ = ()
    _flavour = pathlib.PurePosixPath


@final
class PureWindowsPath(PurePath, name="PureWindowsPath"):
    """A Windows path as text, on any system: `Path.PureWindowsPath("C:/x")`."""

    __slots__ = ()
    _flavour = pathlib.PureWindowsPath


@final
class PathIterator(_IteratorBase[Any], name="path_iterator"):
    """What `iterdir`, `glob`, `rglob` and `walk` answer, one entry at a time."""

    __slots__ = ()


@final
class StatResult(Object, name="stat_result"):
    """What `stat` and `lstat` answer: Python's fields, each a read-only attribute."""

    __slots__ = ("_native",)

    _native: os.stat_result

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "stat_result has no constructor — Path.stat answers one"
        )

    @classmethod
    def _of(cls, native: os.stat_result) -> StatResult:
        result = object.__new__(cls)
        result._native = native
        return result

    @property
    def st_mode(self) -> Int:
        return Int(self._native.st_mode)

    @property
    def st_ino(self) -> Int:
        return Int(self._native.st_ino)

    @property
    def st_dev(self) -> Int:
        return Int(self._native.st_dev)

    @property
    def st_nlink(self) -> Int:
        return Int(self._native.st_nlink)

    @property
    def st_uid(self) -> Int:
        return Int(self._native.st_uid)

    @property
    def st_gid(self) -> Int:
        return Int(self._native.st_gid)

    @property
    def st_size(self) -> Int:
        return Int(self._native.st_size)

    @property
    def st_atime(self) -> object:
        return _float(self._native.st_atime)

    @property
    def st_mtime(self) -> object:
        return _float(self._native.st_mtime)

    @property
    def st_ctime(self) -> object:
        return _float(self._native.st_ctime)

    @property
    def st_atime_ns(self) -> Int:
        return Int(self._native.st_atime_ns)

    @property
    def st_mtime_ns(self) -> Int:
        return Int(self._native.st_mtime_ns)

    @property
    def st_ctime_ns(self) -> Int:
        return Int(self._native.st_ctime_ns)

    def __str__(self) -> str:
        return repr(self._native).replace("os.stat_result", "stat_result")


def _float(value: float) -> object:
    from poop.types.float import Float  # noqa: PLC0415 — float imports this module's neighbours

    return Float(value)


@final
class PathInfo(Object, name="PathInfo"):
    """What `info` answers: the file's kind, read once and cached, as in Python."""

    __slots__ = ("_native",)

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError("PathInfo has no constructor — Path.info answers one")

    @classmethod
    def _of(cls, native: object) -> PathInfo:
        info = object.__new__(cls)
        info._native = native
        return info

    def exists(self, *, follow_symlinks: Flag = None) -> Boolean:
        return to_boolean(
            self._native.exists(follow_symlinks=_unwrap_bool(follow_symlinks, True))
        )

    def is_dir(self, *, follow_symlinks: Flag = None) -> Boolean:
        return to_boolean(
            self._native.is_dir(follow_symlinks=_unwrap_bool(follow_symlinks, True))
        )

    def is_file(self, *, follow_symlinks: Flag = None) -> Boolean:
        return to_boolean(
            self._native.is_file(follow_symlinks=_unwrap_bool(follow_symlinks, True))
        )

    def is_symlink(self) -> Boolean:
        return to_boolean(self._native.is_symlink())

    def __str__(self) -> str:
        return "<PathInfo>"


def _native_lines(value: object, selector: str) -> list[str]:
    return [
        _a_str(item, selector, "every name") for item in _faithful_list(value, selector)
    ]


def _faithful_list(value: object, selector: str) -> list[object]:
    if isinstance(value, List):
        return list(value)
    raise mirrors.TypeError(  # pragma: no cover — walk hands it the List it built
        f"#{selector} expects a list, got {article(type(value).__name__)}"
    )


class Path(PurePath, name="Path"):
    """A path on this machine's disk: `Path("notes.txt").read_text()`.

    Every method of Python's `Path` that reaches the disk is a message here,
    under its name and with its parameters. Nothing confines it: a program
    reaches every file the user running it can.
    """

    __slots__ = ()
    _flavour = pathlib.Path

    # Always a concrete path: `_of` and the constructor are the only writers.
    _native: pathlib.Path  # ty: ignore[incompatible-mutable-override]

    PurePath = PurePath
    PurePosixPath = PurePosixPath
    PureWindowsPath = PureWindowsPath
    UnsupportedOperation = UnsupportedOperation

    # --- the class side ---

    @classmethod
    def _at(cls, native: pathlib.Path) -> Self:
        """The path a message of the class answers, built by the program's class."""
        if cls.__module__ != "__main__":
            return cls._of(native)
        return cls(Str(str(native)))

    @classmethod
    def cwd(cls) -> Self:
        return cls._at(answer(pathlib.Path.cwd))

    @classmethod
    def home(cls) -> Self:
        return cls._at(answer(pathlib.Path.home))

    @classmethod
    def from_uri(cls, uri: Str) -> Self:
        return cls._at(answer(pathlib.Path.from_uri, _a_str(uri, "from_uri", "uri")))

    # --- names on the disk ---

    def as_uri(self) -> Str:
        return Str(answer(past(self._native).as_uri))

    def absolute(self) -> Path:
        return self._again(answer(past(self._native).absolute))

    def resolve(self, strict: Flag = None) -> Path:
        return self._again(
            answer(past(self._native).resolve, strict=_unwrap_bool(strict, False))
        )

    def expanduser(self) -> Path:
        return self._again(answer(past(self._native).expanduser))

    def readlink(self) -> Path:
        return self._again(answer(past(self._native).readlink))

    def samefile(self, other_path: object) -> Boolean:
        native = a_segment(other_path, "samefile")
        return to_boolean(answer(past(self._native).samefile, native))

    # --- questions about the file ---

    def exists(self, *, follow_symlinks: Flag = None) -> Boolean:
        return to_boolean(
            answer(
                past(self._native).exists,
                follow_symlinks=_unwrap_bool(follow_symlinks, True),
            )
        )

    def is_file(self, *, follow_symlinks: Flag = None) -> Boolean:
        return to_boolean(
            answer(
                past(self._native).is_file,
                follow_symlinks=_unwrap_bool(follow_symlinks, True),
            )
        )

    def is_dir(self, *, follow_symlinks: Flag = None) -> Boolean:
        return to_boolean(
            answer(
                past(self._native).is_dir,
                follow_symlinks=_unwrap_bool(follow_symlinks, True),
            )
        )

    def is_symlink(self) -> Boolean:
        return to_boolean(answer(past(self._native).is_symlink))

    def is_junction(self) -> Boolean:
        return to_boolean(answer(past(self._native).is_junction))

    def is_mount(self) -> Boolean:
        return to_boolean(answer(past(self._native).is_mount))

    def is_socket(self) -> Boolean:
        return to_boolean(answer(past(self._native).is_socket))

    def is_fifo(self) -> Boolean:
        return to_boolean(answer(past(self._native).is_fifo))

    def is_block_device(self) -> Boolean:
        return to_boolean(answer(past(self._native).is_block_device))

    def is_char_device(self) -> Boolean:
        return to_boolean(answer(past(self._native).is_char_device))

    @property
    def info(self) -> PathInfo:
        return PathInfo._of(past(self._native).info)

    def stat(self, *, follow_symlinks: Flag = None) -> StatResult:
        return StatResult._of(
            answer(
                past(self._native).stat,
                follow_symlinks=_unwrap_bool(follow_symlinks, True),
            )
        )

    def lstat(self) -> StatResult:
        return StatResult._of(answer(past(self._native).lstat))

    def owner(self, *, follow_symlinks: Flag = None) -> Str:
        return Str(
            answer(
                past(self._native).owner,
                follow_symlinks=_unwrap_bool(follow_symlinks, True),
            )
        )

    def group(self, *, follow_symlinks: Flag = None) -> Str:
        return Str(
            answer(
                past(self._native).group,
                follow_symlinks=_unwrap_bool(follow_symlinks, True),
            )
        )

    # --- reading and writing ---

    def read_text(
        self, encoding: Text = None, errors: Text = None, newline: Text = None
    ) -> Str:
        return Str(
            answer(
                past(self._native).read_text,
                encoding=_optional_text(encoding, "read_text", "encoding"),
                errors=_optional_text(errors, "read_text", "errors"),
                newline=_optional_text(newline, "read_text", "newline"),
            )
        )

    def read_bytes(self) -> Bytes:
        return Bytes(answer(past(self._native).read_bytes))

    def write_text(
        self,
        data: Str,
        encoding: Text = None,
        errors: Text = None,
        newline: Text = None,
    ) -> Int:
        raw = _a_str(data, "write_text", "data")
        return Int(
            answer(
                past(self._native).write_text,
                raw,
                encoding=_optional_text(encoding, "write_text", "encoding"),
                errors=_optional_text(errors, "write_text", "errors"),
                newline=_optional_text(newline, "write_text", "newline"),
            )
        )

    def write_bytes(self, data: object) -> Int:
        raw = bytes_like(data, "write_bytes")
        return Int(answer(past(self._native).write_bytes, raw))

    def open(
        self,
        mode: Text = None,
        buffering: Int | None = None,
        encoding: Text = None,
        errors: Text = None,
        newline: Text = None,
    ) -> File:
        raw_mode = a_text(mode, "open", "mode", "r")
        native = answer(
            past(self._native).open,
            raw_mode,
            an_int(buffering, "open", "buffering", -1),
            _optional_text(encoding, "open", "encoding"),
            _optional_text(errors, "open", "errors"),
            _optional_text(newline, "open", "newline"),
        )
        return File._of(native, binary="b" in raw_mode)

    # --- directories ---

    def iterdir(self) -> PathIterator:
        return PathIterator(self._walking(answer(past(self._native).iterdir)))

    def glob(
        self,
        pattern: object,
        *,
        case_sensitive: Flag = None,
        recurse_symlinks: Flag = None,
    ) -> PathIterator:
        native = a_segment(pattern, "glob")
        found = answer(
            past(self._native).glob,
            native,
            case_sensitive=_optional_flag(case_sensitive),
            recurse_symlinks=_unwrap_bool(recurse_symlinks, False),
        )
        return PathIterator(self._walking(found))

    def rglob(
        self,
        pattern: object,
        *,
        case_sensitive: Flag = None,
        recurse_symlinks: Flag = None,
    ) -> PathIterator:
        native = a_segment(pattern, "rglob")
        found = answer(
            past(self._native).rglob,
            native,
            case_sensitive=_optional_flag(case_sensitive),
            recurse_symlinks=_unwrap_bool(recurse_symlinks, False),
        )
        return PathIterator(self._walking(found))

    def walk(
        self,
        top_down: Flag = None,
        on_error: object = None,
        follow_symlinks: Flag = None,
    ) -> PathIterator:
        """`(dirpath, dirnames, filenames)` for each directory, as in Python.

        Top-down, a program prunes the walk by removing names from
        `dirnames`, as in Python: the list it holds is read back before the
        walk goes on.
        """
        handler = None if _is_absent(on_error) else a_block(on_error, "walk")
        walked = answer(
            past(self._native).walk,
            top_down=_unwrap_bool(top_down, True),
            on_error=None if handler is None else _on_error(handler),
            follow_symlinks=_unwrap_bool(follow_symlinks, False),
        )
        return PathIterator(_walk(walked, self._again))

    def _walking(self, natives: Iterator[pathlib.Path]) -> Iterator[Path]:
        while True:
            try:
                native = answer(next, natives)
            except mirrors.StopIteration:  # pragma: no cover — never from pathlib
                return
            except StopIteration:
                return
            yield self._again(native)

    def mkdir(
        self,
        mode: Int | None = None,
        parents: Flag = None,
        exist_ok: Flag = None,
        *,
        parent_mode: Int | None = None,
    ) -> NoneClass:
        answer(
            past(self._native).mkdir,
            an_int(mode, "mkdir", "mode", 0o777),
            parents=_unwrap_bool(parents, False),
            exist_ok=_unwrap_bool(exist_ok, False),
            parent_mode=an_int(parent_mode, "mkdir", "parent_mode", None),
        )
        return none

    def rmdir(self) -> NoneClass:
        answer(past(self._native).rmdir)
        return none

    # --- creating, moving and removing ---

    def touch(self, mode: Int | None = None, exist_ok: Flag = None) -> NoneClass:
        answer(
            past(self._native).touch,
            an_int(mode, "touch", "mode", 0o666),
            exist_ok=_unwrap_bool(exist_ok, True),
        )
        return none

    def unlink(self, missing_ok: Flag = None) -> NoneClass:
        answer(past(self._native).unlink, missing_ok=_unwrap_bool(missing_ok, False))
        return none

    def _moved(self, target: object, given: object, native: pathlib.Path) -> Any:  # noqa: ANN401 — the receiver's own class
        """Where it went: the path the program handed over, or one of its own."""
        return target if native is given else self._again(native)

    def rename(self, target: object) -> Path:
        native = a_segment(target, "rename")
        return self._moved(target, native, answer(past(self._native).rename, native))

    def replace(self, target: object) -> Path:
        native = a_segment(target, "replace")
        return self._moved(target, native, answer(past(self._native).replace, native))

    def copy(
        self,
        target: object,
        *,
        follow_symlinks: Flag = None,
        preserve_metadata: Flag = None,
    ) -> Path:
        native = a_segment(target, "copy")
        return self._again(
            answer(
                past(self._native).copy,
                native,
                follow_symlinks=_unwrap_bool(follow_symlinks, True),
                preserve_metadata=_unwrap_bool(preserve_metadata, False),
            )
        )

    def copy_into(
        self,
        target_dir: object,
        *,
        follow_symlinks: Flag = None,
        preserve_metadata: Flag = None,
    ) -> Path:
        native = a_segment(target_dir, "copy_into")
        return self._again(
            answer(
                past(self._native).copy_into,
                native,
                follow_symlinks=_unwrap_bool(follow_symlinks, True),
                preserve_metadata=_unwrap_bool(preserve_metadata, False),
            )
        )

    def move(self, target: object) -> Path:
        native = a_segment(target, "move")
        return self._again(answer(past(self._native).move, native))

    def move_into(self, target_dir: object) -> Path:
        native = a_segment(target_dir, "move_into")
        return self._again(answer(past(self._native).move_into, native))

    def symlink_to(self, target: object, target_is_directory: Flag = None) -> NoneClass:
        native = a_segment(target, "symlink_to")
        answer(
            past(self._native).symlink_to,
            native,
            target_is_directory=_unwrap_bool(target_is_directory, False),
        )
        return none

    def hardlink_to(self, target: object) -> NoneClass:
        native = a_segment(target, "hardlink_to")
        answer(past(self._native).hardlink_to, native)
        return none

    def chmod(self, mode: Int, *, follow_symlinks: Flag = None) -> NoneClass:
        answer(
            past(self._native).chmod,
            an_int(mode, "chmod", "mode"),
            follow_symlinks=_unwrap_bool(follow_symlinks, True),
        )
        return none

    def lchmod(self, mode: Int) -> NoneClass:
        answer(past(self._native).lchmod, an_int(mode, "lchmod", "mode"))
        return none


# Each native class's mirror, the narrowest first.
_FLAVOURS = (Path, PurePosixPath, PureWindowsPath, PurePath)


def _on_error(handler: Callable[..., object]) -> Callable[[OSError], None]:
    from poop.types.error import Error  # noqa: PLC0415 — error imports the types

    def call(exc: OSError) -> None:
        handler(Error(_mirrored(exc)))

    return call


def _walk(
    walked: Iterator[tuple[pathlib.Path, list[str], list[str]]],
    again: Callable[[pathlib.Path], Object],
) -> Iterator[Tuple]:
    while True:
        try:
            dirpath, dirnames, filenames = answer(next, walked)
        except StopIteration:
            return
        held = _texts(dirnames)
        yield Tuple(again(dirpath), held, _texts(filenames))
        dirnames[:] = _native_lines(held, "walk")
