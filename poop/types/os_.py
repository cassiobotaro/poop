"""`Os`, the injected class that mirrors Python's `os`.

Built as `Platform` is
(`doc/adr/0195-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md`):
`getcwd`, `listdir`, `mkdir`, `remove` and `rename` are messages of the class,
`environ` is the process's environment read and written with `Dict`'s
spelling, and `path` is `os.path`, a class of its own. ADR 223 adds the calls
that start, replace, signal and wait for a process, and the file descriptors
they hand around. ADR 248 sends every other name of `os` through one bridge,
`_os_bridge`. The disk is reached with no sandbox (ADR 111).
"""

# ruff: noqa: PTH110, PTH111, PTH112, PTH113, PTH114, PTH117, PTH119, PTH120, PTH122 — `os.path` is what this module mirrors

import os
import posixpath
import sys
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import a_collection, an_int, bytes_like
from poop.types._at import no_key, nothing_to_remove
from poop.types._bridge import to_poop
from poop.types._keyed import _KeyedMixin
from poop.types._mapping import given
from poop.types._message import article
from poop.types._os_bridge import (
    STRUCTS,
    DirEntry,
    StructResult,
    Walk,
    bridged,
    walked,
)
from poop.types._pathlike import pathed
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._taken import entered
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.dict import Dict
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import _mapping_data, entries_of
from poop.types.meta import PoopMeta, class_side_attribute
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath, a_segment
from poop.types.path_ import answer as on_disk
from poop.types.set import Set
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    import io
    import pathlib
    from collections.abc import Callable

    from poop.types.none import NoneClass

    type Flag = Boolean | bool


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _path(value: object, selector: str) -> str | bytes | pathlib.PurePath:
    """A path argument: a `str`, a `bytes` or a path, as Python's `os` takes.

    A `bytes` path answers `bytes` names, as `os.listdir(b".")` does.
    """
    value = pathed(value)
    if isinstance(_faithful(value), bytes):
        return cast("bytes", _faithful(value))
    if isinstance(value, PurePath) or isinstance(_faithful(value), str):
        return a_segment(value, selector)
    raise mirrors.TypeError(
        f"#{selector} expects a str, a bytes or a path, got {_kind(value)}"
    )


def _path_or_fd(value: object, selector: str) -> str | bytes | pathlib.PurePath | int:
    """A path, or the descriptor of a file already open, where Python takes both."""
    raw = _faithful(value)
    return int(raw) if isinstance(raw, int) else _path(value, selector)


def _name(native: str | bytes) -> Str | Bytes:
    """A path `os` answers, as the kind it was given: a `str` or a `bytes`."""
    if isinstance(native, bytes):
        return Bytes(native)
    return Str(native)


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _is_mapping(value: object) -> bool:
    return _mapping_data(value) is not None or isinstance(value, _KeyedMixin)


class Environ(_KeyedMixin, Object, name="Os.environ"):
    """The process's environment: `Os.environ.at("HOME")`.

    Read and written with `Dict`'s spelling, its keys and values `str`s. A
    change is the process's own, as in Python, so a program `Subprocess` runs
    afterwards sees it. `Os.environb` is the same environment with `bytes`
    keys and values, as Python's `os.environb`.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — it is the one environment, "
            'as in Os.environ.at("HOME")'
        )

    @classmethod
    def _the_one(cls) -> Environ:
        return object.__new__(cls)

    @property
    def _map(self) -> Any:  # noqa: ANN401 — `os.environ` or `os.environb`
        return os.environ

    def _key(self, value: object, selector: str, role: str) -> Any:  # noqa: ANN401 — a str here, bytes in `Os.environb`
        return _text(value, selector, role)

    def _wrap(self, native: Any) -> Object:  # noqa: ANN401 — a str here, bytes in `Os.environb`
        return Str(native)

    def at(self, key: object) -> Object:
        native = self._key(key, "at", "key")
        if native not in self._map:
            raise no_key(self, native)
        return self._wrap(self._map[native])

    def _put(self, key: object, value: object) -> None:
        """`key` set to `value`, with the system's refusal raised as its mirror.

        `illegal environment variable name` for a key holding `=`, `embedded
        null byte` for a NUL, and `Invalid argument` for an empty key.
        """
        on_disk(self._map.__setitem__, key, value)

    def at_put(self, key: object, value: object) -> object:
        self._put(self._key(key, "at_put", "key"), self._key(value, "at_put", "value"))
        return value

    def includes(self, key: object) -> Boolean:
        return to_boolean(self._key(key, "includes", "key") in self._map)

    def get(self, key: object, default: object = None) -> object:
        native = self._key(key, "get", "key")
        if native in self._map:
            return self._wrap(self._map[native])
        return none if default is None else default

    def setdefault(self, key: object, default: object) -> Object:
        native = self._key(key, "setdefault", "key")
        if native not in self._map:
            self._put(native, self._key(default, "setdefault", "default"))
        return self._wrap(self._map[native])

    def pop(self, key: object, default: object = MISSING) -> object:
        native = self._key(key, "pop", "key")
        if native not in self._map:
            if default is MISSING:
                raise no_key(self, native)
            return none if default is None else default
        return self._wrap(self._map.pop(native))

    def popitem(self) -> Tuple:
        """Takes the first entry away, as Python's does."""
        key = next(iter(self._map), None)
        if key is None:
            raise nothing_to_remove(self)
        return Tuple(self._wrap(key), self._wrap(self._map.pop(key)))

    def clear(self) -> NoneClass:
        self._map.clear()
        return none

    def update(self, other: object = None, /, **pairs: object) -> NoneClass:
        """Stores each entry of a mapping, of pairs or of the keywords."""
        for key, value in given(other, cast("Any", pairs), "update"):
            self.at_put(key, value)
        return none

    def __or__(self, other: object) -> Dict:
        if not _is_mapping(other):
            return NotImplemented
        return Dict._wrapping({**self.copy()._data, **(entries_of(other) or {})})

    def __ror__(self, other: object) -> Dict:
        if not _is_mapping(other):
            return NotImplemented
        return Dict._wrapping({**(entries_of(other) or {}), **self.copy()._data})

    def __ior__(self, other: object) -> Self:
        self.update(other)
        return self

    def keys(self) -> List:
        return List(*(self._wrap(k) for k in self._map))

    def values(self) -> List:
        return List(*(self._wrap(v) for v in self._map.values()))

    def items(self) -> List:
        return List(
            *(Tuple(self._wrap(k), self._wrap(v)) for k, v in self._map.items())
        )

    def len(self) -> Int:
        return Int(len(self._map))

    def copy(self) -> Dict:
        """A `dict` of the environment as it is now, which later changes miss."""
        return Dict._wrapping(
            {self._wrap(k): self._wrap(v) for k, v in self._map.items()}
        )

    def __str__(self) -> str:
        return f"environ({self.copy()!r})"

    def __repr__(self) -> str:
        return str(self)


@final
class EnvironB(Environ, name="Os.environb"):
    """`Os.environ` with `bytes` keys and values, as Python's `os.environb`."""

    __slots__ = ()

    @property
    def _map(self) -> Any:  # noqa: ANN401 — `os.environb`
        return os.environb

    def _key(self, value: object, selector: str, role: str) -> bytes:
        raw = _faithful(value)
        if isinstance(raw, bytes):
            return raw
        raise mirrors.TypeError(
            f"#{selector}'s {role} must be a bytes, got {_kind(value)}"
        )

    def _wrap(self, native: Any) -> Object:  # noqa: ANN401 — bytes
        return Bytes(native)


def _strict(value: object) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(f"#realpath's strict must be a bool, got {_kind(value)}")


def _stat(value: object) -> os.stat_result:
    if isinstance(value, StructResult) and isinstance(value._native, os.stat_result):
        return value._native
    raise mirrors.TypeError(
        f"#samestat expects what Os.stat answers, got {_kind(value)}"
    )


def _paths(value: object, selector: str) -> list[str | bytes | pathlib.PurePath]:
    return [_path(p, selector) for p in a_collection(value, selector)]


@final
class OsPath(Object, name="Os.path"):
    """Python's `os.path`, as a class: `Os.path.join("a", "b.txt")`.

    Every name in Python 3.15's `posixpath.__all__` but `commonprefix`,
    which 3.15 deprecates for `commonpath`, and `ALLOW_MISSING` and `ALL_BUT_LAST`, `realpath`'s third and fourth kinds
    of strictness. `tests/test_types/test_os.py` holds the class to it.
    """

    __slots__ = ()

    sep = Str(posixpath.sep)
    altsep = none
    curdir = Str(posixpath.curdir)
    pardir = Str(posixpath.pardir)
    extsep = Str(posixpath.extsep)
    pathsep = Str(posixpath.pathsep)
    defpath = Str(posixpath.defpath)
    devnull = Str(posixpath.devnull)
    supports_unicode_filenames = to_boolean(posixpath.supports_unicode_filenames)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Os.path has no instances — send its functions to it, "
            'as in Os.path.join("a", "b.txt")'
        )

    @staticmethod
    def abspath(path: object) -> Str | Bytes:
        return _name(on_disk(os.path.abspath, _path(path, "abspath")))

    @staticmethod
    def basename(p: object) -> Str | Bytes:
        return _name(os.path.basename(_path(p, "basename")))

    @staticmethod
    def dirname(p: object) -> Str | Bytes:
        return _name(os.path.dirname(_path(p, "dirname")))

    @staticmethod
    def commonpath(paths: object) -> Str | Bytes:
        return _name(on_disk(os.path.commonpath, _paths(paths, "commonpath")))

    @staticmethod
    def exists(path: object) -> Boolean:
        return to_boolean(os.path.exists(_path_or_fd(path, "exists")))

    @staticmethod
    def lexists(path: object) -> Boolean:
        return to_boolean(os.path.lexists(_path(path, "lexists")))

    @staticmethod
    def isabs(s: object) -> Boolean:
        return to_boolean(os.path.isabs(_path(s, "isabs")))

    @staticmethod
    def isdir(s: object) -> Boolean:
        return to_boolean(os.path.isdir(_path_or_fd(s, "isdir")))

    @staticmethod
    def isfile(path: object) -> Boolean:
        return to_boolean(os.path.isfile(_path_or_fd(path, "isfile")))

    @staticmethod
    def islink(path: object) -> Boolean:
        return to_boolean(os.path.islink(_path(path, "islink")))

    @staticmethod
    def ismount(path: object) -> Boolean:
        return to_boolean(os.path.ismount(_path(path, "ismount")))

    @staticmethod
    def isjunction(path: object) -> Boolean:
        return to_boolean(os.path.isjunction(_path(path, "isjunction")))

    @staticmethod
    def isdevdrive(path: object) -> Boolean:
        return to_boolean(os.path.isdevdrive(_path(path, "isdevdrive")))

    @staticmethod
    def getsize(filename: object) -> Int:
        return Int(on_disk(os.path.getsize, _path_or_fd(filename, "getsize")))

    @staticmethod
    def getatime(filename: object) -> object:
        return to_poop(on_disk(os.path.getatime, _path_or_fd(filename, "getatime")))

    @staticmethod
    def getmtime(filename: object) -> object:
        return to_poop(on_disk(os.path.getmtime, _path_or_fd(filename, "getmtime")))

    @staticmethod
    def getctime(filename: object) -> object:
        return to_poop(on_disk(os.path.getctime, _path_or_fd(filename, "getctime")))

    @staticmethod
    def samefile(f1: object, f2: object) -> Boolean:
        return to_boolean(
            on_disk(
                os.path.samefile,
                _path_or_fd(f1, "samefile"),
                _path_or_fd(f2, "samefile"),
            )
        )

    @staticmethod
    def sameopenfile(fp1: object, fp2: object) -> Boolean:
        first = an_int(fp1, "sameopenfile", "fp1")
        second = an_int(fp2, "sameopenfile", "fp2")
        return to_boolean(on_disk(os.path.sameopenfile, first, second))

    @staticmethod
    def samestat(s1: object, s2: object) -> Boolean:
        return to_boolean(os.path.samestat(_stat(s1), _stat(s2)))

    @staticmethod
    def join(a: object, *p: object) -> Str | Bytes:
        joined: Any = os.path.join
        return _name(joined(_path(a, "join"), *(_path(s, "join") for s in p)))

    @staticmethod
    def split(p: object) -> Tuple:
        return Tuple(*(_name(s) for s in os.path.split(_path(p, "split"))))

    @staticmethod
    def splitext(p: object) -> Tuple:
        return Tuple(*(_name(s) for s in os.path.splitext(_path(p, "splitext"))))

    @staticmethod
    def splitdrive(p: object) -> Tuple:
        return Tuple(*(_name(s) for s in os.path.splitdrive(_path(p, "splitdrive"))))

    @staticmethod
    def splitroot(p: object) -> Tuple:
        return Tuple(*(_name(s) for s in os.path.splitroot(_path(p, "splitroot"))))

    @staticmethod
    def normcase(s: object) -> Str | Bytes:
        return _name(os.path.normcase(_path(s, "normcase")))

    @staticmethod
    def normpath(path: object) -> Str | Bytes:
        return _name(os.path.normpath(_path(path, "normpath")))

    @staticmethod
    def expanduser(path: object) -> Str | Bytes:
        return _name(os.path.expanduser(_path(path, "expanduser")))

    @staticmethod
    def expandvars(path: object) -> Str | Bytes:
        return _name(os.path.expandvars(_path(path, "expandvars")))

    @staticmethod
    def realpath(filename: object, *, strict: Flag = False) -> Str | Bytes:
        return _name(
            on_disk(
                os.path.realpath, _path(filename, "realpath"), strict=_strict(strict)
            )
        )

    @staticmethod
    def relpath(path: object, start: object = None) -> Str | Bytes:
        origin = None if _is_absent(start) else _path(start, "relpath")
        return _name(on_disk(os.path.relpath, _path(path, "relpath"), origin))


type Word = str | bytes | pathlib.PurePath


def _word(value: object, selector: str, role: str) -> Word:
    value = pathed(value)
    if isinstance(value, PurePath):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a path, got {_kind(value)}"
    )


def _argv(value: object, selector: str) -> list[Word]:
    """A program's arguments, its own name first, as `exec*` and `spawn*` take them.

    CPython words an empty list as `execv() arg 2 must not be empty`, naming
    the call; POOP names the argument.
    """
    if not isinstance(value, (List, Tuple)):
        raise mirrors.TypeError(
            f"#{selector}'s args must be a list of strs, got {_kind(value)}"
        )
    return _words(list(value), selector)


def _words(items: list[object], selector: str) -> list[Word]:
    words: list[Word] = []
    for each in items:
        item = pathed(each)
        if not isinstance(item, PurePath) and not isinstance(
            _faithful(item), str | bytes
        ):
            raise mirrors.TypeError(
                f"#{selector}'s args must be a list of strs, "
                f"got {_kind(item)} among them"
            )
        words.append(_word(item, selector, "args"))
    if not words:
        raise mirrors.ValueError(f"#{selector}'s args must not be empty")
    if not words[0]:
        raise mirrors.ValueError(f"#{selector}'s args' first element cannot be empty")
    return words


def _environment(value: object, selector: str) -> dict[Any, Any]:
    native = entered(value)
    if native is not None and all(
        isinstance(k, str | bytes) and isinstance(v, str | bytes)
        for k, v in native.items()
    ):
        return native
    raise mirrors.TypeError(
        f"#{selector}'s env must be a dict of strs to strs, got {_kind(value)}"
    )


def _listed(selector: str, args: tuple[object, ...]) -> list[Word]:
    """The words an `execl*` or `spawnl*` call takes one by one."""
    return _words(list(args), selector)


def _with_env(
    selector: str, args: tuple[object, ...]
) -> tuple[list[Word], dict[Any, Any]]:
    """The words and the environment an `execle`-like call takes, the last one last."""
    if not args:
        raise mirrors.TypeError(
            f"#{selector} needs an environment as its last argument"
        )
    return _listed(selector, args[:-1]), _environment(args[-1], selector)


def _flushed[R](fn: Callable[..., R], *args: object) -> R:
    """`fn`'s answer, POOP's own output flushed first.

    What the program printed before a `fork`, an `exec` or a child's start
    reaches its terminal or file once, and before the child's.
    """
    sys.stdout.flush()
    sys.stderr.flush()
    return on_disk(fn, *args)


def _status(value: object, selector: str) -> int:
    return an_int(value, selector, "status")


@final
class PipeFile(File, name="PipeFile"):
    """What `Os.popen` answers: a `File` over the command's pipe.

    `close` answers the command's exit status, none when it is 0, as
    Python's does. Python names the class `_wrap_close`, a private name no
    POOP class answers to.
    """

    __slots__ = ()

    def close(self) -> Object:
        status = _answer_status(self._file)
        return none if status is None else Int(status)


def _answer_status(native: io.IOBase) -> int | None:
    return on_disk(native.close)


def _the_rest(written: dict[str, object]) -> dict[str, object]:
    """Python's `os` names `Os` has not written by hand, as Python's own.

    Functions go through the bridge, result classes are their wrappers, and
    constants are their values. `_exit` and `_clearenv` stay out: a leading
    underscore is private in POOP (ADR 15).
    """
    rest: dict[str, object] = {}
    for name in os.__all__:
        if name in written or name.startswith("_"):
            continue
        value = getattr(os, name)
        if name in STRUCTS:
            rest[name] = STRUCTS[name]
        elif name == "DirEntry":
            rest[name] = DirEntry
        elif name in {"walk", "fwalk"}:
            rest[name] = _walker(name)
        elif callable(value):
            rest[name] = bridged(name)
        else:
            rest[name] = to_poop(value)
    # Python documents it and leaves it out of `__all__`.
    rest["process_cpu_count"] = bridged("process_cpu_count")
    return rest


def _walker(name: str) -> staticmethod[..., Walk]:
    def send(*args: object, **kwargs: object) -> Walk:
        return walked(name, *args, **kwargs)

    send.__name__ = name
    send.__qualname__ = f"Os.{name}"
    send.__doc__ = (
        f"Python's `os.{name}`: each directory's tuple, its list yours to prune."
    )
    return staticmethod(send)


@final
class _SystemName(Str, name="str"):
    """`Os.name`, a `str` in Python, that answers `Os.name()` too."""

    __slots__ = ()

    def __call__(self) -> Str:
        return Str("Os")


class _OsMeta(PoopMeta):
    """The class side of `Os`, where `name` is Python's attribute.

    Every POOP class answers `name()` with its own name, through a class-side
    descriptor that wins over anything the class defines, and `os.name` is
    `"posix"` or `"nt"`: a value that answers both.
    """

    @class_side_attribute
    def name(cls) -> Str:  # noqa: N805  # ty: ignore[incompatible-attribute-override] — see the docstring
        return _SystemName(os.name)


@final
class Os(Object, metaclass=_OsMeta, name="Os"):
    """Python's `os`, as a class: `Os.getcwd()`.

    The working directory, a directory's entries, `mkdir`, `remove` and
    `rename`, the environment as `environ` and `os.path` as `path` (ADR 195);
    and the process: `system`, `popen`, `fork`, the `exec*` and `spawn*`
    families, `kill`, `wait`, the wait-status helpers and the file
    descriptors they pass around (ADR 223); and every other public name of
    `os`, through one bridge (ADR 248). `tests/test_types/test_os.py` holds
    the class to that list.
    """

    __slots__ = ()

    environ = Environ._the_one()
    environb = EnvironB._the_one()
    path = OsPath
    error = mirrors.OSError

    P_WAIT = Int(os.P_WAIT)
    P_NOWAIT = Int(os.P_NOWAIT)
    P_NOWAITO = Int(os.P_NOWAITO)
    WNOHANG = Int(os.WNOHANG)
    WUNTRACED = Int(os.WUNTRACED)
    WCONTINUED = Int(os.WCONTINUED)
    O_RDONLY = Int(os.O_RDONLY)
    O_WRONLY = Int(os.O_WRONLY)
    O_RDWR = Int(os.O_RDWR)
    O_APPEND = Int(os.O_APPEND)
    O_CREAT = Int(os.O_CREAT)
    O_EXCL = Int(os.O_EXCL)
    O_TRUNC = Int(os.O_TRUNC)
    O_NONBLOCK = Int(os.O_NONBLOCK)
    O_CLOEXEC = Int(os.O_CLOEXEC)
    O_NOCTTY = Int(os.O_NOCTTY)
    O_SYNC = Int(os.O_SYNC)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Os has no instances — send its functions to the class, as in Os.getcwd()"
        )

    @staticmethod
    def getcwd() -> Str:
        return Str(on_disk(os.getcwd))

    @staticmethod
    def listdir(path: object = ".") -> List:
        return List(
            *(_name(n) for n in on_disk(os.listdir, _path_or_fd(path, "listdir")))
        )

    @staticmethod
    def mkdir(
        path: object, mode: object = 0o777, *, dir_fd: object = None
    ) -> NoneClass:
        on_disk(
            os.mkdir,
            _path(path, "mkdir"),
            an_int(mode, "mkdir", "mode"),
            dir_fd=an_int(dir_fd, "mkdir", "dir_fd", None),
        )
        return none

    @staticmethod
    def remove(path: object, *, dir_fd: object = None) -> NoneClass:
        on_disk(
            os.remove,
            _path(path, "remove"),
            dir_fd=an_int(dir_fd, "remove", "dir_fd", None),
        )
        return none

    @staticmethod
    def rename(
        src: object,
        dst: object,
        *,
        src_dir_fd: object = None,
        dst_dir_fd: object = None,
    ) -> NoneClass:
        on_disk(
            os.rename,
            _path(src, "rename"),
            _path(dst, "rename"),
            src_dir_fd=an_int(src_dir_fd, "rename", "src_dir_fd", None),
            dst_dir_fd=an_int(dst_dir_fd, "rename", "dst_dir_fd", None),
        )
        return none

    @staticmethod
    def getenv(key: object, default: object = None) -> object:
        return Os.environ.get(key, default)

    @staticmethod
    def getenvb(key: object, default: object = None) -> object:
        return Os.environb.get(key, default)

    # --- the process ---

    @staticmethod
    def getpid() -> Int:
        return Int(os.getpid())

    @staticmethod
    def getppid() -> Int:
        return Int(os.getppid())

    @staticmethod
    def system(command: object) -> Int:
        """The command line run by `/bin/sh`, answered as its wait status."""
        return Int(_flushed(os.system, _word(command, "system", "command")))

    @staticmethod
    def popen(cmd: object, mode: object = "r", buffering: object = -1) -> PipeFile:
        """A `File` over the pipe to or from a command line the shell reads."""
        raw = _faithful(cmd)
        if not isinstance(raw, str):
            raise mirrors.TypeError(f"#popen's cmd must be a str, got {_kind(cmd)}")
        raw_mode = _text(mode, "popen", "mode")
        size = an_int(buffering, "popen", "buffering")
        if size == 0:
            raise mirrors.ValueError("#popen does not support unbuffered streams")
        native = _flushed(os.popen, raw, raw_mode, size)  # ty: ignore[deprecated]
        return cast("PipeFile", PipeFile._of(cast("io.IOBase", native), binary=False))

    @staticmethod
    def fork() -> Int:
        """A copy of this process: the child's pid in the parent, 0 in the child."""
        return Int(_flushed(os.fork))

    @staticmethod
    def abort() -> Never:
        return _flushed(os.abort)  # pragma: no cover — ends the process

    @staticmethod
    def kill(pid: object, signal: object) -> NoneClass:
        on_disk(os.kill, an_int(pid, "kill", "pid"), an_int(signal, "kill", "signal"))
        return none

    @staticmethod
    def killpg(pgid: object, signal: object) -> NoneClass:
        on_disk(
            os.killpg,
            an_int(pgid, "killpg", "pgid"),
            an_int(signal, "killpg", "signal"),
        )
        return none

    @staticmethod
    def wait() -> Tuple:
        pid, status = on_disk(os.wait)
        return Tuple(Int(pid), Int(status))

    @staticmethod
    def waitpid(pid: object, options: object) -> Tuple:
        found, status = on_disk(
            os.waitpid,
            an_int(pid, "waitpid", "pid"),
            an_int(options, "waitpid", "options"),
        )
        return Tuple(Int(found), Int(status))

    @staticmethod
    def waitstatus_to_exitcode(status: object) -> Int:
        return Int(
            on_disk(
                os.waitstatus_to_exitcode, _status(status, "waitstatus_to_exitcode")
            )
        )

    @staticmethod
    def WIFEXITED(status: object) -> Boolean:
        return to_boolean(os.WIFEXITED(_status(status, "WIFEXITED")))

    @staticmethod
    def WEXITSTATUS(status: object) -> Int:
        return Int(os.WEXITSTATUS(_status(status, "WEXITSTATUS")))

    @staticmethod
    def WIFSIGNALED(status: object) -> Boolean:
        return to_boolean(os.WIFSIGNALED(_status(status, "WIFSIGNALED")))

    @staticmethod
    def WTERMSIG(status: object) -> Int:
        return Int(os.WTERMSIG(_status(status, "WTERMSIG")))

    @staticmethod
    def WIFSTOPPED(status: object) -> Boolean:
        return to_boolean(os.WIFSTOPPED(_status(status, "WIFSTOPPED")))

    @staticmethod
    def WSTOPSIG(status: object) -> Int:
        return Int(os.WSTOPSIG(_status(status, "WSTOPSIG")))

    @staticmethod
    def WCOREDUMP(status: object) -> Boolean:
        return to_boolean(os.WCOREDUMP(_status(status, "WCOREDUMP")))

    @staticmethod
    def WIFCONTINUED(status: object) -> Boolean:
        return to_boolean(os.WIFCONTINUED(_status(status, "WIFCONTINUED")))

    # --- `exec*`: the program replaces this process ---

    @staticmethod
    def execv(path: object, args: object) -> Never:
        return _flushed(os.execv, _word(path, "execv", "path"), _argv(args, "execv"))

    @staticmethod
    def execve(path: object, argv: object, env: object) -> Never:
        return _flushed(
            os.execve,
            _word(path, "execve", "path"),
            _argv(argv, "execve"),
            _environment(env, "execve"),
        )

    @staticmethod
    def execvp(file: object, args: object) -> Never:
        return _flushed(os.execvp, _word(file, "execvp", "file"), _argv(args, "execvp"))

    @staticmethod
    def execvpe(file: object, args: object, env: object) -> Never:
        return _flushed(
            os.execvpe,
            _word(file, "execvpe", "file"),
            _argv(args, "execvpe"),
            _environment(env, "execvpe"),
        )

    @staticmethod
    def execl(file: object, *args: object) -> Never:
        return _flushed(os.execv, _word(file, "execl", "file"), _listed("execl", args))

    @staticmethod
    def execle(file: object, *args: object) -> Never:
        words, env = _with_env("execle", args)
        return _flushed(os.execve, _word(file, "execle", "file"), words, env)

    @staticmethod
    def execlp(file: object, *args: object) -> Never:
        return _flushed(
            os.execvp, _word(file, "execlp", "file"), _listed("execlp", args)
        )

    @staticmethod
    def execlpe(file: object, *args: object) -> Never:
        words, env = _with_env("execlpe", args)
        return _flushed(os.execvpe, _word(file, "execlpe", "file"), words, env)

    # --- `spawn*`: the program runs beside this one ---

    @staticmethod
    def spawnv(mode: object, file: object, args: object) -> Int:
        return Int(
            _flushed(
                os.spawnv,  # ty: ignore[deprecated]
                an_int(mode, "spawnv", "mode"),
                _word(file, "spawnv", "file"),
                _argv(args, "spawnv"),
            )
        )

    @staticmethod
    def spawnve(mode: object, file: object, args: object, env: object) -> Int:
        return Int(
            _flushed(
                os.spawnve,  # ty: ignore[deprecated]
                an_int(mode, "spawnve", "mode"),
                _word(file, "spawnve", "file"),
                _argv(args, "spawnve"),
                _environment(env, "spawnve"),
            )
        )

    @staticmethod
    def spawnvp(mode: object, file: object, args: object) -> Int:
        return Int(
            _flushed(
                os.spawnvp,  # ty: ignore[deprecated]
                an_int(mode, "spawnvp", "mode"),
                _word(file, "spawnvp", "file"),
                _argv(args, "spawnvp"),
            )
        )

    @staticmethod
    def spawnvpe(mode: object, file: object, args: object, env: object) -> Int:
        return Int(
            _flushed(
                os.spawnvpe,  # ty: ignore[deprecated]
                an_int(mode, "spawnvpe", "mode"),
                _word(file, "spawnvpe", "file"),
                _argv(args, "spawnvpe"),
                _environment(env, "spawnvpe"),
            )
        )

    @staticmethod
    def spawnl(mode: object, file: object, *args: object) -> Int:
        return Int(
            _flushed(
                os.spawnv,  # ty: ignore[deprecated]
                an_int(mode, "spawnl", "mode"),
                _word(file, "spawnl", "file"),
                _listed("spawnl", args),
            )
        )

    @staticmethod
    def spawnle(mode: object, file: object, *args: object) -> Int:
        words, env = _with_env("spawnle", args)
        return Int(
            _flushed(
                os.spawnve,  # ty: ignore[deprecated]
                an_int(mode, "spawnle", "mode"),
                _word(file, "spawnle", "file"),
                words,
                env,
            )
        )

    @staticmethod
    def spawnlp(mode: object, file: object, *args: object) -> Int:
        return Int(
            _flushed(
                os.spawnvp,  # ty: ignore[deprecated]
                an_int(mode, "spawnlp", "mode"),
                _word(file, "spawnlp", "file"),
                _listed("spawnlp", args),
            )
        )

    @staticmethod
    def spawnlpe(mode: object, file: object, *args: object) -> Int:
        words, env = _with_env("spawnlpe", args)
        return Int(
            _flushed(
                os.spawnvpe,  # ty: ignore[deprecated]
                an_int(mode, "spawnlpe", "mode"),
                _word(file, "spawnlpe", "file"),
                words,
                env,
            )
        )

    # --- file descriptors ---

    @staticmethod
    def open(
        path: object, flags: object, mode: object = 0o777, *, dir_fd: object = None
    ) -> Int:
        return Int(
            on_disk(
                os.open,
                _path(path, "open"),
                an_int(flags, "open", "flags"),
                an_int(mode, "open", "mode"),
                dir_fd=an_int(dir_fd, "open", "dir_fd", None),
            )
        )

    @staticmethod
    def close(fd: object) -> NoneClass:
        on_disk(os.close, an_int(fd, "close", "fd"))
        return none

    @staticmethod
    def read(fd: object, length: object) -> Bytes:
        return Bytes(
            on_disk(os.read, an_int(fd, "read", "fd"), an_int(length, "read", "length"))
        )

    @staticmethod
    def write(fd: object, data: object) -> Int:
        return Int(
            on_disk(os.write, an_int(fd, "write", "fd"), bytes_like(data, "write"))
        )

    @staticmethod
    def pipe() -> Tuple:
        """Two descriptors, `(r, w)`: what is written to `w` is read from `r`."""
        r, w = on_disk(os.pipe)
        return Tuple(Int(r), Int(w))

    @staticmethod
    def fdopen(  # noqa: PLR0913, PLR0917 — Python's own parameters
        fd: object,
        mode: object = "r",
        buffering: object = -1,
        encoding: object = None,
        errors: object = None,
        newline: object = None,
        closefd: object = True,
    ) -> File:
        """A `File` over an open descriptor, as `Path.open` answers one."""
        raw_mode = _text(mode, "fdopen", "mode")
        native = on_disk(
            os.fdopen,
            an_int(fd, "fdopen", "fd"),
            raw_mode,
            an_int(buffering, "fdopen", "buffering"),
            _optional(encoding, "fdopen", "encoding"),
            _optional(errors, "fdopen", "errors"),
            _optional(newline, "fdopen", "newline"),
            _closefd(closefd),
        )
        return File._of(native, binary="b" in raw_mode)

    # --- the rest of Python's `os`, through one bridge (ADR 248) ---

    locals().update(_the_rest(locals()))


def _optional(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else _text(value, selector, role)


def _closefd(value: object) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(f"#fdopen's closefd must be a bool, got {_kind(value)}")


# Which functions take a descriptor or an option on this system, asked as in
# `Os.supports_fd.includes(Os.stat)`. Set once `Os` holds those functions.
for _holds in (
    "supports_dir_fd",
    "supports_effective_ids",
    "supports_fd",
    "supports_follow_symlinks",
):
    _takers = (getattr(Os, function.__name__) for function in getattr(os, _holds))
    type.__setattr__(Os, _holds, Set(*_takers))
