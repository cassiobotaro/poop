"""`Zipfile`, the injected class that mirrors Python's `zipfile` module.

Built as `Sqlite3` is
(`doc/adr/0155-zipfile-is-an-injected-class-mirroring-the-zipfile-module.md`):
its constants and exceptions are attributes, `is_zipfile` is a message of the
class, and `ZipFile` and `ZipInfo` are POOP types reached through it, which
answer the methods Python's have, Python's attributes being attributes
(ADR 114). An archive is a `str`, a `Path` or an open `File`, and a member
opened is a `File`. The disk is reached with no sandbox (ADR 111).
"""

import pathlib
import zipfile
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_collection, a_text, an_int, bytes_like
from poop.types._bridge import to_poop, to_python
from poop.types._field import field
from poop.types._filelike import filelike
from poop.types._hooked import begun, crossing, past, read
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._raw import BUFFERS, Buffer, _faithful
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import Path as DiskPath
from poop.types.path_ import PathIterator, PurePath
from poop.types.path_ import answer as on_disk
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass

    type Flag = Boolean | bool
    type Text = Str | NoneClass | None
    type Number = Int | NoneClass | int | None


BadZipFile = module_mirror(zipfile.BadZipFile, "Exception")
LargeZipFile = module_mirror(zipfile.LargeZipFile, "Exception")


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — zipfile answers many kinds
    """`fn`'s answer, with a failure raised as its mirror.

    `zipfile`'s sentences name the archive or the member, never a call
    (`File is not a zip file`, `There is no item named 'x' in the archive`),
    so they pass through unchanged (ADR 38). A failure on the disk is worded
    as `Path`'s are.
    """
    try:
        return on_disk(fn, *args, **kwargs)
    except zipfile.BadZipFile as exc:
        reraise_programs_own(exc)
        raise BadZipFile(str(exc)) from None
    except zipfile.LargeZipFile as exc:
        reraise_programs_own(exc)
        raise LargeZipFile(str(exc)) from None
    except KeyError as exc:
        reraise_programs_own(exc)
        raise mirrors.KeyError(exc.args[0] if exc.args else "") from None
    except NotImplementedError as exc:
        reraise_programs_own(exc)
        raise mirrors.NotImplementedError(str(exc)) from None
    except RuntimeError as exc:
        reraise_programs_own(exc)
        raise mirrors.RuntimeError(str(exc)) from None
    except EOFError as exc:
        reraise_programs_own(exc)
        raise mirrors.EOFError(str(exc)) from None


def archive(value: object, selector: str) -> object:
    """What `zipfile` takes as an archive: a name, a native path, or a file."""
    value = pathed(value)
    if isinstance(value, File):
        return value._file
    if (own := filelike(value)) is not None:
        return own
    if isinstance(value, PurePath):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a str, a path or a file, "
        f"got {article(type(value).__name__)}"
    )


def _printed_to(value: object) -> Any:  # noqa: ANN401 — a native text file
    if _is_absent(value):
        return None
    if isinstance(value, File) and not value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        "#printdir's file must be a file opened as text or none, "
        f"got {article(type(value).__name__)}"
    )


def named(value: object, selector: str) -> object:
    """`archive`, and a `bytes` name, which only the questions about one take."""
    raw = _faithful(pathed(value))
    return raw if isinstance(raw, bytes) else archive(value, selector)


def a_file_name(
    value: object, selector: str, role: str
) -> str | bytes | pathlib.PurePath:
    """A path Python hands to the system, which takes a `bytes` name too."""
    raw = _faithful(pathed(value))
    return raw if isinstance(raw, bytes) else a_path(value, selector, role)


def a_path(value: object, selector: str, role: str) -> str | pathlib.PurePath:
    value = pathed(value)
    if isinstance(value, PurePath):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a path, "
        f"got {article(type(value).__name__)}"
    )


def a_flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _optional_text(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else a_text(value, selector, role, "")


def _optional_int(value: object, selector: str, role: str) -> int | None:
    return an_int(value, selector, role, None)


def _password(value: object, selector: str) -> bytes | None:
    if _is_absent(value):
        return None
    return bytes(bytes_like(value, selector))


def _member(value: object, selector: str) -> str | zipfile.ZipInfo:
    if isinstance(value, ZipInfo):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a member's name or a ZipInfo, "
        f"got {article(type(value).__name__)}"
    )


def _data(value: object, selector: str) -> str | Buffer:
    raw = _faithful(value)
    if isinstance(raw, (str, *BUFFERS)):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s data must be a str or bytes, got {article(type(value).__name__)}"
    )


# What an archive asks an entry as it writes it.
_INFO_HOOKS = {"is_dir": crossing("is_dir")}


@final
class ZipInfo(Object, name="ZipInfo"):
    """What an archive knows of one member: `Zipfile.ZipInfo("a.txt")`.

    Its fields are attributes, read and assigned as Python's are (ADR 114);
    `is_dir` is a message, and `from_file` is sent to the class.
    """

    __slots__ = ("_native",)

    _native: zipfile.ZipInfo

    def __init__(
        self, filename: Str | str = "NoName", date_time: object = None
    ) -> None:
        name = a_text(filename, "ZipInfo", "filename", "NoName")
        if _is_absent(date_time):
            begun(self, zipfile.ZipInfo, _INFO_HOOKS)(name)
            return
        stamp = tuple(
            an_int(part, "ZipInfo", "date_time")
            for part in a_collection(date_time, "ZipInfo")
        )
        answer(begun(self, zipfile.ZipInfo, _INFO_HOOKS), name, stamp)

    @classmethod
    def _of(cls, native: zipfile.ZipInfo) -> ZipInfo:
        info = object.__new__(cls)
        info._native = native
        return info

    @classmethod
    def from_file(
        cls, filename: object, arcname: object = None, *, strict_timestamps: Flag = True
    ) -> ZipInfo:
        native = answer(
            zipfile.ZipInfo.from_file,
            a_file_name(filename, "from_file", "filename"),
            None if _is_absent(arcname) else a_path(arcname, "from_file", "arcname"),
            strict_timestamps=a_flag(
                strict_timestamps, "from_file", "strict_timestamps"
            ),
        )
        if cls.__module__ != "__main__":
            return cls._of(native)
        # Python calls the class with the two, and fills in the rest.
        info = cls(Str(native.filename), to_poop(native.date_time))
        if not hasattr(info, "_native"):
            # Its `__init__` sent nothing up.
            info._native = native
        info._native.external_attr = native.external_attr
        info._native.file_size = native.file_size
        return info

    def is_dir(self) -> Boolean:
        return to_boolean(past(self._native).is_dir())

    filename = field("ZipInfo", "filename", "str")
    orig_filename = field("ZipInfo", "orig_filename", "str")
    date_time = field("ZipInfo", "date_time", "ints")
    compress_type = field("ZipInfo", "compress_type", "int")
    compress_level = field("ZipInfo", "compress_level", "int?")
    comment = field("ZipInfo", "comment", "bytes")
    extra = field("ZipInfo", "extra", "bytes")
    create_system = field("ZipInfo", "create_system", "int")
    create_version = field("ZipInfo", "create_version", "int")
    extract_version = field("ZipInfo", "extract_version", "int")
    flag_bits = field("ZipInfo", "flag_bits", "int")
    volume = field("ZipInfo", "volume", "int")
    internal_attr = field("ZipInfo", "internal_attr", "int")
    external_attr = field("ZipInfo", "external_attr", "int")
    header_offset = field("ZipInfo", "header_offset", "int")
    # Unset on a `ZipInfo` no archive has written yet, where Python's read
    # fails naming the native class: `None` here.
    CRC = field("ZipInfo", "CRC", "int")
    compress_size = field("ZipInfo", "compress_size", "int")
    file_size = field("ZipInfo", "file_size", "int")

    def __str__(self) -> str:
        return repr(self._native)


def _seen(native: object) -> object:
    """What an archive sends itself, as the program's override reads it."""
    return (
        ZipInfo._of(native) if isinstance(native, zipfile.ZipInfo) else to_poop(native)
    )


def _sent(value: object) -> object:
    """What the program's override answers, as `zipfile` takes it."""
    if isinstance(value, List):
        return [_sent(item) for item in value]
    if isinstance(value, ZipInfo):
        return value._native
    return value._file if isinstance(value, File) else to_python(value)


_HOOKS = {
    name: crossing(name, _seen, _sent)
    for name in ("close", "getinfo", "infolist", "mkdir", "namelist", "open")
}


@final
class ZipFile(Object, name="ZipFile"):
    """An archive opened to read or write: `Zipfile.ZipFile("a.zip")`.

    A context manager for `With`, which closes it. `comment` and `filename`
    are attributes, as in Python, and `comment` is assigned as Python's is.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: zipfile.ZipFile

    def __init__(  # noqa: PLR0913 — zipfile's own parameters
        self,
        file: object,
        mode: Str | str = "r",
        compression: Int | int = zipfile.ZIP_STORED,
        allowZip64: Flag = True,  # noqa: N803 — zipfile's own name
        compresslevel: Number = None,
        *,
        strict_timestamps: Flag = True,
        metadata_encoding: Text = None,
    ) -> None:
        selector = "ZipFile"
        answer(
            begun(self, zipfile.ZipFile, _HOOKS),
            archive(file, selector),
            a_text(mode, selector, "mode", "r"),
            an_int(compression, selector, "compression"),
            a_flag(allowZip64, selector, "allowZip64"),
            _optional_int(compresslevel, selector, "compresslevel"),
            strict_timestamps=a_flag(strict_timestamps, selector, "strict_timestamps"),
            metadata_encoding=_optional_text(
                metadata_encoding, selector, "metadata_encoding"
            ),
        )

    @classmethod
    def _of(cls, native: zipfile.ZipFile) -> ZipFile:
        opened = object.__new__(cls)
        opened._native = native
        return opened

    # Reading.

    def namelist(self) -> List:
        return List(*(Str(n) for n in answer(past(self._native).namelist)))

    def infolist(self) -> List:
        return List(*(ZipInfo._of(i) for i in answer(past(self._native).infolist)))

    def getinfo(self, name: Str) -> ZipInfo:
        return ZipInfo._of(
            answer(past(self._native).getinfo, a_text(name, "getinfo", "name", ""))
        )

    def read(self, name: object, pwd: object = None) -> Bytes:
        return Bytes(
            answer(
                past(self._native).read, _member(name, "read"), _password(pwd, "read")
            )
        )

    def open(
        self,
        name: object,
        mode: Str | str = "r",
        pwd: object = None,
        *,
        force_zip64: Flag = False,
    ) -> File:
        raw_mode = a_text(mode, "open", "mode", "r")
        if raw_mode not in {"r", "w"}:
            # CPython's sentence names the call: `open() requires mode "r" or "w"`.
            raise mirrors.ValueError(
                f'#open\'s mode must be "r" or "w", got {raw_mode!r}'
            )
        native = answer(
            past(self._native).open,
            _member(name, "open"),
            raw_mode,
            _password(pwd, "open"),
            force_zip64=a_flag(force_zip64, "open", "force_zip64"),
        )
        return File._of(native, binary=True)

    def testzip(self) -> Str | NoneClass:
        bad = answer(past(self._native).testzip)
        return none if bad is None else Str(bad)

    def printdir(self, file: object = None) -> NoneClass:
        answer(past(self._native).printdir, _printed_to(file))
        return none

    def setpassword(self, pwd: object) -> NoneClass:
        answer(past(self._native).setpassword, _password(pwd, "setpassword"))
        return none

    def extract(self, member: object, path: object = None, pwd: object = None) -> Str:
        return Str(
            answer(
                past(self._native).extract,
                _member(member, "extract"),
                None if _is_absent(path) else a_path(path, "extract", "path"),
                _password(pwd, "extract"),
            )
        )

    def extractall(
        self, path: object = None, members: object = None, pwd: object = None
    ) -> NoneClass:
        answer(
            past(self._native).extractall,
            None if _is_absent(path) else a_path(path, "extractall", "path"),
            None
            if _is_absent(members)
            else [
                _member(m, "extractall") for m in a_collection(members, "extractall")
            ],
            _password(pwd, "extractall"),
        )
        return none

    # Writing.

    def write(
        self,
        filename: object,
        arcname: object = None,
        compress_type: Number = None,
        compresslevel: Number = None,
    ) -> NoneClass:
        answer(
            past(self._native).write,
            a_file_name(filename, "write", "filename"),
            None if _is_absent(arcname) else a_path(arcname, "write", "arcname"),
            _optional_int(compress_type, "write", "compress_type"),
            _optional_int(compresslevel, "write", "compresslevel"),
        )
        return none

    def writestr(
        self,
        zinfo_or_arcname: object,
        data: object,
        compress_type: Number = None,
        compresslevel: Number = None,
    ) -> NoneClass:
        answer(
            past(self._native).writestr,
            _member(zinfo_or_arcname, "writestr"),
            _data(data, "writestr"),
            _optional_int(compress_type, "writestr", "compress_type"),
            _optional_int(compresslevel, "writestr", "compresslevel"),
        )
        return none

    def mkdir(
        self, zinfo_or_directory_name: object, mode: Int | int = 0o777
    ) -> NoneClass:
        answer(
            past(self._native).mkdir,
            _member(zinfo_or_directory_name, "mkdir"),
            an_int(mode, "mkdir", "mode"),
        )
        return none

    def close(self) -> NoneClass:
        answer(past(self._native).close)
        return none

    comment = field("ZipFile", "comment", "bytes")
    debug = field("ZipFile", "debug", "int")

    @property
    def mode(self) -> Str:
        return Str(self._native.mode)

    @property
    def filename(self) -> Str | NoneClass:
        name = self._native.filename
        return none if name is None else Str(str(name))

    def __enter__(self) -> ZipFile:
        return self

    def __exit__(self, *_exc: object) -> None:
        answer(self._native.close)

    def __str__(self) -> str:
        return repr(self._native)


def _seen_of_path(native: object) -> object:
    """What a member's path sends itself, as the program's override reads it."""
    return Path._of(native) if isinstance(native, zipfile.Path) else to_poop(native)


def _sent_of_path(value: object) -> object:
    if isinstance(value, (Path, PurePath)):
        return value._native
    if isinstance(value, PathIterator):
        return map(_sent_of_path, value)
    return _sent(value)


_PATH_HOOKS = {
    name: read(name, _sent_of_path)
    if isinstance(getattr(zipfile.Path, name), property)
    else crossing(name, _seen_of_path, _sent_of_path)
    for name in dir(zipfile.Path)
    if not name.startswith("_")
} | {"__str__": str}


@final
class Path(Object, name="Path"):
    """A member of an archive, or its root, read as `Path` reads the disk.

    `Zipfile.Path("a.zip") / "docs" / "a.txt"`. `root` is the archive and `at`
    the member's name, both attributes, as in Python.
    """

    __slots__ = ("_native", "_root")

    _native: zipfile.Path
    _root: ZipFile

    def __init__(self, root: object, at: Str | str = "") -> None:
        name = a_text(at, "Path", "at", "")
        if isinstance(root, ZipFile):
            self._root = root
            opened: Any = root._native
        else:
            opened = archive(root, "Path")
        answer(begun(self, zipfile.Path, _PATH_HOOKS), opened, name)
        if not isinstance(root, ZipFile):
            self._root = ZipFile._of(self._native.root)

    @classmethod
    def _of(cls, native: zipfile.Path) -> Path:
        path = object.__new__(cls)
        path._native = native
        path._root = ZipFile._of(native.root)
        return path

    def _again(self, native: zipfile.Path) -> Path:
        return type(self)(self._root, Str(native.at))

    def _sent(self, name: str, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — zipfile answers many kinds
        return answer(getattr(past(self._native), name), *args, **kwargs)

    def _filed(self) -> Any:  # noqa: ANN401 — the native path
        """The native path, refused at the root of an archive with no name."""
        if not self._native.at:
            self.named()
        return past(self._native)

    def named(self) -> None:
        if self._native.root.filename is None:
            raise mirrors.TypeError(
                "an archive opened from a file with no name has no path of its own"
            )

    root = property(lambda self: self._root)
    at = field("Path", "at", "str")

    @property
    def name(self) -> Str:
        return Str(self._filed().name)

    @property
    def suffix(self) -> Str:
        return Str(self._filed().suffix)

    @property
    def suffixes(self) -> List:
        return List(*(Str(each) for each in self._filed().suffixes))

    @property
    def stem(self) -> Str:
        return Str(self._filed().stem)

    @property
    def filename(self) -> DiskPath:
        self.named()
        return DiskPath._of(past(self._native).filename)

    @property
    def parent(self) -> Path | DiskPath:
        parent = self._filed().parent
        if isinstance(parent, pathlib.PurePath):
            return DiskPath._of(parent)
        return self._again(parent)

    def exists(self) -> Boolean:
        return to_boolean(self._sent("exists"))

    def is_dir(self) -> Boolean:
        return to_boolean(self._sent("is_dir"))

    def is_file(self) -> Boolean:
        return to_boolean(self._sent("is_file"))

    def is_symlink(self) -> Boolean:
        return to_boolean(self._sent("is_symlink"))

    def match(self, path_pattern: object) -> Boolean:
        return to_boolean(
            self._sent("match", a_path(path_pattern, "match", "path_pattern"))
        )

    def _each(self, found: Any) -> PathIterator:  # noqa: ANN401 — an iterator of native paths
        return PathIterator(map(self._again, found))

    def iterdir(self) -> PathIterator:
        return self._each(self._sent("iterdir"))

    def glob(self, pattern: object) -> PathIterator:
        return self._each(self._sent("glob", a_text(pattern, "glob", "pattern", "")))

    def rglob(self, pattern: object) -> PathIterator:
        return self._each(self._sent("rglob", a_text(pattern, "rglob", "pattern", "")))

    def joinpath(self, *other: object) -> Path:
        names = [a_path(each, "joinpath", "other") for each in other]
        return self._again(self._sent("joinpath", *names))

    def __truediv__(self, other: object) -> Path:
        return self.joinpath(other)

    def relative_to(self, other: object, *extra: object) -> Str:
        if not isinstance(other, Path):
            raise mirrors.TypeError(
                "#relative_to's other must be a Zipfile.Path, "
                f"got {article(type(other).__name__)}"
            )
        self.named()
        other.named()
        names = [a_path(each, "relative_to", "extra") for each in extra]
        return Str(self._sent("relative_to", other._native, *names))

    def open(
        self,
        mode: Str | str = "r",
        encoding: Text = None,
        errors: Text = None,
        newline: Text = None,
        *,
        pwd: object = None,
    ) -> File:
        raw_mode = a_text(mode, "open", "mode", "r")
        if raw_mode not in {"r", "w", "rb", "wb", "rt", "wt", "br", "bw"}:
            raise mirrors.ValueError(
                '#open\'s mode must be "r" or "w", with "b" for bytes, '
                f"got {raw_mode!r}"
            )
        native = self._sent(
            "open",
            # `zipfile` reads the direction off the first letter.
            raw_mode[::-1] if raw_mode[0] == "b" else raw_mode,
            pwd=_password(pwd, "open"),
            **_text_options("open", encoding, errors, newline),
        )
        return File._of(native, binary="b" in raw_mode)

    def read_text(
        self, encoding: Text = None, errors: Text = None, newline: Text = None
    ) -> Str:
        options = _text_options("read_text", encoding, errors, newline)
        return Str(self._sent("read_text", **options))

    def read_bytes(self) -> Bytes:
        return Bytes(self._sent("read_bytes"))

    # The same member of the same open archive, as Python compares them.

    def __eq__(self, other: object) -> Boolean:
        if type(self) is not type(other):
            return unequal(other)
        mine, theirs = self._native, other._native
        return to_boolean(mine.root is theirs.root and mine.at == theirs.at)

    def __hash__(self) -> int:
        return hash((id(self._native.root), self._native.at))

    def __str__(self) -> str:
        self.named()
        return zipfile.Path.__str__(self._native)

    def __repr__(self) -> str:
        native = self._native
        return f"{type(self).__name__}({native.root.filename!r}, {native.at!r})"


def _text_options(
    selector: str, encoding: object, errors: object, newline: object
) -> dict[str, str]:
    """The options given, since `zipfile` refuses any for a member read as bytes."""
    given = {"encoding": encoding, "errors": errors, "newline": newline}
    return {
        role: a_text(value, selector, role, "")
        for role, value in given.items()
        if not _is_absent(value)
    }


@final
class Zipfile(Object, name="Zipfile"):
    """Python's `zipfile`, as a class: `Zipfile.ZipFile("a.zip")`.

    Every name in Python 3.15's `zipfile.__all__` but `PyZipFile` (ADR 155). `tests/test_types/test_zipfile.py` holds the class to the rest,
    so a name a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    ZIP_STORED = Int(zipfile.ZIP_STORED)
    ZIP_DEFLATED = Int(zipfile.ZIP_DEFLATED)
    ZIP_BZIP2 = Int(zipfile.ZIP_BZIP2)
    ZIP_LZMA = Int(zipfile.ZIP_LZMA)
    ZIP_ZSTANDARD = Int(zipfile.ZIP_ZSTANDARD)

    BadZipFile = BadZipFile
    BadZipfile = BadZipFile
    error = BadZipFile
    LargeZipFile = LargeZipFile

    Path = Path
    ZipFile = ZipFile
    ZipInfo = ZipInfo

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Zipfile has no instances — send its functions to the class, "
            'as in Zipfile.ZipFile("a.zip")'
        )

    @staticmethod
    def is_zipfile(filename: object) -> Boolean:
        return to_boolean(answer(zipfile.is_zipfile, named(filename, "is_zipfile")))
