"""`Os`, the injected class that mirrors the part of Python's `os` ADR 278 keeps.

Built as `Platform` is
(`doc/adr/0278-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md`):
`getcwd`, `listdir`, `mkdir`, `remove` and `rename` are messages of the class,
`environ` is the process's environment read and written with `Dict`'s
spelling, and `path` is `os.path`, a class of its own. Nothing that starts,
replaces or signals a process is mirrored: `Subprocess` runs other programs
(ADR 277). The disk is reached with no sandbox (ADR 111).
"""

# ruff: noqa: PTH110, PTH111, PTH112, PTH113, PTH114, PTH117, PTH118, PTH119, PTH120, PTH122 — `os.path` is what this module mirrors

import os
import posixpath
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import a_collection, an_int
from poop.types._at import no_key
from poop.types._bridge import to_poop
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean, to_boolean
from poop.types.dict import Dict
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import a_segment
from poop.types.path_ import answer as on_disk
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    import pathlib

    from poop.types.none import NoneClass

    type Flag = Boolean | bool


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _path(value: object, selector: str) -> str | pathlib.PurePath:
    return a_segment(value, selector)


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


@final
class Environ(Object, name="Os.environ"):
    """The process's environment: `Os.environ.at("HOME")`.

    Read and written with `Dict`'s spelling, its keys and values `str`s. A
    change is the process's own, as in Python, so a program `Subprocess` runs
    afterwards sees it.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Os.environ has no constructor — it is the one environment, "
            'as in Os.environ.at("HOME")'
        )

    @classmethod
    def _the_one(cls) -> Environ:
        return object.__new__(cls)

    def at(self, key: object) -> Str:
        native = _text(key, "at", "key")
        if native not in os.environ:
            raise no_key(self, native)
        return Str(os.environ[native])

    @staticmethod
    def _put(key: str, value: str) -> None:
        """`key` set to `value`, with the system's refusal raised as its mirror.

        `illegal environment variable name` for a key holding `=`, `embedded
        null byte` for a NUL, and `Invalid argument` for an empty key.
        """
        on_disk(os.environ.__setitem__, key, value)

    def at_put(self, key: object, value: object) -> object:
        self._put(_text(key, "at_put", "key"), _text(value, "at_put", "value"))
        return value

    def includes(self, key: object) -> Boolean:
        return to_boolean(_text(key, "includes", "key") in os.environ)

    def get(self, key: object, default: object = None) -> object:
        native = _text(key, "get", "key")
        if native in os.environ:
            return Str(os.environ[native])
        return none if default is None else default

    def setdefault(self, key: object, default: object) -> Str:
        native = _text(key, "setdefault", "key")
        if native not in os.environ:
            self._put(native, _text(default, "setdefault", "default"))
        return Str(os.environ[native])

    def pop(self, key: object, default: object = MISSING) -> object:
        native = _text(key, "pop", "key")
        if native not in os.environ:
            if default is MISSING:
                raise no_key(self, native)
            return none if default is None else default
        return Str(os.environ.pop(native))

    def keys(self) -> List:
        return List(*(Str(k) for k in os.environ))

    def values(self) -> List:
        return List(*(Str(v) for v in os.environ.values()))

    def items(self) -> List:
        return List(*(Tuple(Str(k), Str(v)) for k, v in os.environ.items()))

    def len(self) -> Int:
        return Int(len(os.environ))

    def copy(self) -> Dict:
        """A `dict` of the environment as it is now, which later changes miss."""
        return Dict._wrapping({Str(k): Str(v) for k, v in os.environ.items()})

    def __str__(self) -> str:
        return f"environ({self.copy()!r})"

    def __repr__(self) -> str:
        return str(self)


def _strict(value: object) -> bool:
    if isinstance(value, (bool, Boolean)):
        return bool(value)
    raise mirrors.TypeError(f"#realpath's strict must be a bool, got {_kind(value)}")


def _paths(value: object, selector: str) -> list[str | pathlib.PurePath]:
    return [_path(p, selector) for p in a_collection(value, selector)]


@final
class OsPath(Object, name="Os.path"):
    """Python's `os.path`, as a class: `Os.path.join("a", "b.txt")`.

    Every name in Python 3.15's `posixpath.__all__` but `sameopenfile` and
    `samestat`, which take a descriptor and a stat result POOP does not hand
    out, `commonprefix`, which 3.15 deprecates for `commonpath`, and
    `ALLOW_MISSING` and `ALL_BUT_LAST`, `realpath`'s third and fourth kinds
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
    def abspath(path: object) -> Str:
        return Str(on_disk(os.path.abspath, _path(path, "abspath")))

    @staticmethod
    def basename(p: object) -> Str:
        return Str(os.path.basename(_path(p, "basename")))

    @staticmethod
    def dirname(p: object) -> Str:
        return Str(os.path.dirname(_path(p, "dirname")))

    @staticmethod
    def commonpath(paths: object) -> Str:
        return Str(on_disk(os.path.commonpath, _paths(paths, "commonpath")))

    @staticmethod
    def exists(path: object) -> Boolean:
        return to_boolean(os.path.exists(_path(path, "exists")))

    @staticmethod
    def lexists(path: object) -> Boolean:
        return to_boolean(os.path.lexists(_path(path, "lexists")))

    @staticmethod
    def isabs(s: object) -> Boolean:
        return to_boolean(os.path.isabs(_path(s, "isabs")))

    @staticmethod
    def isdir(s: object) -> Boolean:
        return to_boolean(os.path.isdir(_path(s, "isdir")))

    @staticmethod
    def isfile(path: object) -> Boolean:
        return to_boolean(os.path.isfile(_path(path, "isfile")))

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
        return Int(on_disk(os.path.getsize, _path(filename, "getsize")))

    @staticmethod
    def getatime(filename: object) -> object:
        return to_poop(on_disk(os.path.getatime, _path(filename, "getatime")))

    @staticmethod
    def getmtime(filename: object) -> object:
        return to_poop(on_disk(os.path.getmtime, _path(filename, "getmtime")))

    @staticmethod
    def getctime(filename: object) -> object:
        return to_poop(on_disk(os.path.getctime, _path(filename, "getctime")))

    @staticmethod
    def samefile(f1: object, f2: object) -> Boolean:
        return to_boolean(
            on_disk(os.path.samefile, _path(f1, "samefile"), _path(f2, "samefile"))
        )

    @staticmethod
    def join(a: object, *p: object) -> Str:
        return Str(os.path.join(_path(a, "join"), *(_path(s, "join") for s in p)))

    @staticmethod
    def split(p: object) -> Tuple:
        return Tuple(*(Str(s) for s in os.path.split(_path(p, "split"))))

    @staticmethod
    def splitext(p: object) -> Tuple:
        return Tuple(*(Str(s) for s in os.path.splitext(_path(p, "splitext"))))

    @staticmethod
    def splitdrive(p: object) -> Tuple:
        return Tuple(*(Str(s) for s in os.path.splitdrive(_path(p, "splitdrive"))))

    @staticmethod
    def splitroot(p: object) -> Tuple:
        return Tuple(*(Str(s) for s in os.path.splitroot(_path(p, "splitroot"))))

    @staticmethod
    def normcase(s: object) -> Str:
        return Str(os.path.normcase(_path(s, "normcase")))

    @staticmethod
    def normpath(path: object) -> Str:
        return Str(os.path.normpath(_path(path, "normpath")))

    @staticmethod
    def expanduser(path: object) -> Str:
        return Str(os.path.expanduser(_path(path, "expanduser")))

    @staticmethod
    def expandvars(path: object) -> Str:
        return Str(os.path.expandvars(_path(path, "expandvars")))

    @staticmethod
    def realpath(filename: object, *, strict: Flag = False) -> Str:
        return Str(
            on_disk(
                os.path.realpath, _path(filename, "realpath"), strict=_strict(strict)
            )
        )

    @staticmethod
    def relpath(path: object, start: object = None) -> Str:
        origin = None if _is_absent(start) else _path(start, "relpath")
        return Str(on_disk(os.path.relpath, _path(path, "relpath"), origin))


@final
class Os(Object, name="Os"):
    """Python's `os`, in part, as a class: `Os.getcwd()`.

    The working directory, a directory's entries, `mkdir`, `remove` and
    `rename`, the environment as `environ` and `os.path` as `path`. Nothing
    that starts, replaces or signals a process; `tests/test_types/test_os.py`
    holds the class to that list.
    """

    __slots__ = ()

    environ = Environ._the_one()
    path = OsPath

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Os has no instances — send its functions to the class, as in Os.getcwd()"
        )

    @staticmethod
    def getcwd() -> Str:
        return Str(on_disk(os.getcwd))

    @staticmethod
    def listdir(path: object = ".") -> List:
        return List(*(Str(n) for n in on_disk(os.listdir, _path(path, "listdir"))))

    @staticmethod
    def mkdir(path: object, mode: object = 0o777) -> NoneClass:
        on_disk(os.mkdir, _path(path, "mkdir"), an_int(mode, "mkdir", "mode"))
        return none

    @staticmethod
    def remove(path: object) -> NoneClass:
        on_disk(os.remove, _path(path, "remove"))
        return none

    @staticmethod
    def rename(src: object, dst: object) -> NoneClass:
        on_disk(os.rename, _path(src, "rename"), _path(dst, "rename"))
        return none
