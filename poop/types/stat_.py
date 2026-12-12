"""`Stat`, the injected class that mirrors Python's `stat` module.

Built as `Math` is
(`doc/adr/0267-stat-is-an-injected-class-mirroring-the-stat-module.md`):
the module's constants are `Int` attributes of the class, and its functions
are messages of the class, under `stat`'s names. Each function takes a mode,
the `st_mode` of a `Path`'s `stat()`, and answers a POOP value.
"""

import stat
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop
from poop.types._raised import reraise_programs_own
from poop.types.int import Int
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.string import Str

    type Mode = Int | Boolean | int


def _answer[T](fn: Callable[[int], T], selector: str, mode: object) -> T:
    raw = an_int(mode, selector, "mode")
    if raw < 0:
        raise mirrors.OverflowError(
            f"#{selector}'s mode must not be negative, got {raw}"
        )
    try:
        return fn(raw)
    except OverflowError as exc:
        # `_stat` reads the mode as a C unsigned integer, as wide as the platform says.
        reraise_programs_own(exc)
        raise mirrors.OverflowError(
            f"#{selector}'s mode is too large, got {raw}"
        ) from None


@final
class Stat(Object, name="Stat"):
    """Python's `stat`, as a class: `Stat.filemode(Path("a").stat().st_mode)`.

    `stat` has no `__all__`: every public name of Python 3.15's module.
    `tests/test_types/test_stat.py` holds the class to it, so a name a later
    Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    ST_MODE = Int(stat.ST_MODE)
    ST_INO = Int(stat.ST_INO)
    ST_DEV = Int(stat.ST_DEV)
    ST_NLINK = Int(stat.ST_NLINK)
    ST_UID = Int(stat.ST_UID)
    ST_GID = Int(stat.ST_GID)
    ST_SIZE = Int(stat.ST_SIZE)
    ST_ATIME = Int(stat.ST_ATIME)
    ST_MTIME = Int(stat.ST_MTIME)
    ST_CTIME = Int(stat.ST_CTIME)
    S_IFDIR = Int(stat.S_IFDIR)
    S_IFCHR = Int(stat.S_IFCHR)
    S_IFBLK = Int(stat.S_IFBLK)
    S_IFREG = Int(stat.S_IFREG)
    S_IFIFO = Int(stat.S_IFIFO)
    S_IFLNK = Int(stat.S_IFLNK)
    S_IFSOCK = Int(stat.S_IFSOCK)
    S_IFDOOR = Int(stat.S_IFDOOR)
    S_IFPORT = Int(stat.S_IFPORT)
    S_IFWHT = Int(stat.S_IFWHT)
    S_ISUID = Int(stat.S_ISUID)
    S_ISGID = Int(stat.S_ISGID)
    S_ENFMT = Int(stat.S_ENFMT)
    S_ISVTX = Int(stat.S_ISVTX)
    S_IREAD = Int(stat.S_IREAD)
    S_IWRITE = Int(stat.S_IWRITE)
    S_IEXEC = Int(stat.S_IEXEC)
    S_IRWXU = Int(stat.S_IRWXU)
    S_IRUSR = Int(stat.S_IRUSR)
    S_IWUSR = Int(stat.S_IWUSR)
    S_IXUSR = Int(stat.S_IXUSR)
    S_IRWXG = Int(stat.S_IRWXG)
    S_IRGRP = Int(stat.S_IRGRP)
    S_IWGRP = Int(stat.S_IWGRP)
    S_IXGRP = Int(stat.S_IXGRP)
    S_IRWXO = Int(stat.S_IRWXO)
    S_IROTH = Int(stat.S_IROTH)
    S_IWOTH = Int(stat.S_IWOTH)
    S_IXOTH = Int(stat.S_IXOTH)
    UF_SETTABLE = Int(stat.UF_SETTABLE)
    UF_NODUMP = Int(stat.UF_NODUMP)
    UF_IMMUTABLE = Int(stat.UF_IMMUTABLE)
    UF_APPEND = Int(stat.UF_APPEND)
    UF_OPAQUE = Int(stat.UF_OPAQUE)
    UF_NOUNLINK = Int(stat.UF_NOUNLINK)
    UF_COMPRESSED = Int(stat.UF_COMPRESSED)
    UF_TRACKED = Int(stat.UF_TRACKED)
    UF_DATAVAULT = Int(stat.UF_DATAVAULT)
    UF_HIDDEN = Int(stat.UF_HIDDEN)
    SF_SETTABLE = Int(stat.SF_SETTABLE)
    SF_ARCHIVED = Int(stat.SF_ARCHIVED)
    SF_IMMUTABLE = Int(stat.SF_IMMUTABLE)
    SF_APPEND = Int(stat.SF_APPEND)
    SF_RESTRICTED = Int(stat.SF_RESTRICTED)
    SF_NOUNLINK = Int(stat.SF_NOUNLINK)
    SF_SNAPSHOT = Int(stat.SF_SNAPSHOT)
    SF_FIRMLINK = Int(stat.SF_FIRMLINK)
    SF_DATALESS = Int(stat.SF_DATALESS)
    FILE_ATTRIBUTE_ARCHIVE = Int(stat.FILE_ATTRIBUTE_ARCHIVE)
    FILE_ATTRIBUTE_COMPRESSED = Int(stat.FILE_ATTRIBUTE_COMPRESSED)
    FILE_ATTRIBUTE_DEVICE = Int(stat.FILE_ATTRIBUTE_DEVICE)
    FILE_ATTRIBUTE_DIRECTORY = Int(stat.FILE_ATTRIBUTE_DIRECTORY)
    FILE_ATTRIBUTE_ENCRYPTED = Int(stat.FILE_ATTRIBUTE_ENCRYPTED)
    FILE_ATTRIBUTE_HIDDEN = Int(stat.FILE_ATTRIBUTE_HIDDEN)
    FILE_ATTRIBUTE_INTEGRITY_STREAM = Int(stat.FILE_ATTRIBUTE_INTEGRITY_STREAM)
    FILE_ATTRIBUTE_NORMAL = Int(stat.FILE_ATTRIBUTE_NORMAL)
    FILE_ATTRIBUTE_NOT_CONTENT_INDEXED = Int(stat.FILE_ATTRIBUTE_NOT_CONTENT_INDEXED)
    FILE_ATTRIBUTE_NO_SCRUB_DATA = Int(stat.FILE_ATTRIBUTE_NO_SCRUB_DATA)
    FILE_ATTRIBUTE_OFFLINE = Int(stat.FILE_ATTRIBUTE_OFFLINE)
    FILE_ATTRIBUTE_READONLY = Int(stat.FILE_ATTRIBUTE_READONLY)
    FILE_ATTRIBUTE_REPARSE_POINT = Int(stat.FILE_ATTRIBUTE_REPARSE_POINT)
    FILE_ATTRIBUTE_SPARSE_FILE = Int(stat.FILE_ATTRIBUTE_SPARSE_FILE)
    FILE_ATTRIBUTE_SYSTEM = Int(stat.FILE_ATTRIBUTE_SYSTEM)
    FILE_ATTRIBUTE_TEMPORARY = Int(stat.FILE_ATTRIBUTE_TEMPORARY)
    FILE_ATTRIBUTE_VIRTUAL = Int(stat.FILE_ATTRIBUTE_VIRTUAL)
    STATX_ATTR_COMPRESSED = Int(stat.STATX_ATTR_COMPRESSED)
    STATX_ATTR_IMMUTABLE = Int(stat.STATX_ATTR_IMMUTABLE)
    STATX_ATTR_APPEND = Int(stat.STATX_ATTR_APPEND)
    STATX_ATTR_NODUMP = Int(stat.STATX_ATTR_NODUMP)
    STATX_ATTR_ENCRYPTED = Int(stat.STATX_ATTR_ENCRYPTED)
    STATX_ATTR_AUTOMOUNT = Int(stat.STATX_ATTR_AUTOMOUNT)
    STATX_ATTR_MOUNT_ROOT = Int(stat.STATX_ATTR_MOUNT_ROOT)
    STATX_ATTR_VERITY = Int(stat.STATX_ATTR_VERITY)
    STATX_ATTR_DAX = Int(stat.STATX_ATTR_DAX)
    STATX_ATTR_WRITE_ATOMIC = Int(stat.STATX_ATTR_WRITE_ATOMIC)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Stat has no instances — send its functions to the class, "
            'as in Stat.filemode(Path("a.txt").stat().st_mode)'
        )

    @staticmethod
    def S_IMODE(mode: Mode) -> Int:
        return to_poop(_answer(stat.S_IMODE, "S_IMODE", mode))

    @staticmethod
    def S_IFMT(mode: Mode) -> Int:
        return to_poop(_answer(stat.S_IFMT, "S_IFMT", mode))

    @staticmethod
    def S_ISDIR(mode: Mode) -> Boolean:
        return to_poop(_answer(stat.S_ISDIR, "S_ISDIR", mode))

    @staticmethod
    def S_ISCHR(mode: Mode) -> Boolean:
        return to_poop(_answer(stat.S_ISCHR, "S_ISCHR", mode))

    @staticmethod
    def S_ISBLK(mode: Mode) -> Boolean:
        return to_poop(_answer(stat.S_ISBLK, "S_ISBLK", mode))

    @staticmethod
    def S_ISREG(mode: Mode) -> Boolean:
        return to_poop(_answer(stat.S_ISREG, "S_ISREG", mode))

    @staticmethod
    def S_ISFIFO(mode: Mode) -> Boolean:
        return to_poop(_answer(stat.S_ISFIFO, "S_ISFIFO", mode))

    @staticmethod
    def S_ISLNK(mode: Mode) -> Boolean:
        return to_poop(_answer(stat.S_ISLNK, "S_ISLNK", mode))

    @staticmethod
    def S_ISSOCK(mode: Mode) -> Boolean:
        return to_poop(_answer(stat.S_ISSOCK, "S_ISSOCK", mode))

    @staticmethod
    def S_ISDOOR(mode: Mode) -> Boolean:
        return to_poop(_answer(stat.S_ISDOOR, "S_ISDOOR", mode))

    @staticmethod
    def S_ISPORT(mode: Mode) -> Boolean:
        return to_poop(_answer(stat.S_ISPORT, "S_ISPORT", mode))

    @staticmethod
    def S_ISWHT(mode: Mode) -> Boolean:
        return to_poop(_answer(stat.S_ISWHT, "S_ISWHT", mode))

    @staticmethod
    def filemode(mode: Mode) -> Str:
        return to_poop(_answer(stat.filemode, "filemode", mode))
