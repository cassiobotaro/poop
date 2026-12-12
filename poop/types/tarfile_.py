"""`Tarfile`, the injected class that mirrors Python's `tarfile` module.

Built as `Zipfile` is
(`doc/adr/0219-tarfile-is-an-injected-class-mirroring-the-tarfile-module.md`):
its constants and exceptions are attributes, its functions are messages of the
class, and `TarFile` and `TarInfo` are POOP types reached through it, which
answer the methods Python's have, Python's attributes being attributes
(ADR 115). An archive is a `str`, a `Path` or an open `File`, and a member
read is a `File`. The disk is reached with no sandbox (ADR 111).
"""

import os
import tarfile
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, a_collection, a_text, an_int
from poop.types._bridge import to_poop
from poop.types._field import field
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import answer as on_disk
from poop.types.string import Str
from poop.types.zipfile_ import a_flag, a_path, archive

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.dict import Dict
    from poop.types.none import NoneClass

    type Flag = Boolean | bool
    type Text = Str | NoneClass | None
    type Number = Int | NoneClass | int | None


TarError = module_mirror(tarfile.TarError, "Exception")
ReadError = module_mirror(tarfile.ReadError, TarError)
CompressionError = module_mirror(tarfile.CompressionError, TarError)
StreamError = module_mirror(tarfile.StreamError, TarError)
ExtractError = module_mirror(tarfile.ExtractError, TarError)
HeaderError = module_mirror(tarfile.HeaderError, TarError)
FilterError = module_mirror(tarfile.FilterError, TarError)


def _filter_mirror(native: type[Exception]) -> type[Exception]:
    """A filter error built from a sentence, as every other exception is.

    Python builds these from a member and a path; `answer` words the
    sentence instead, and a program raises one as it raises any exception.
    """
    mirror = module_mirror(native, FilterError)
    # Set after building, not passed as `namespace`: what a namespace holds
    # is also what a handler's `Error` forwards, and `__init__` is not a
    # message a program sends.
    type.__setattr__(mirror, "__init__", Exception.__init__)
    return mirror


AbsoluteLinkError = _filter_mirror(tarfile.AbsoluteLinkError)
OutsideDestinationError = _filter_mirror(tarfile.OutsideDestinationError)
SpecialFileError = _filter_mirror(tarfile.SpecialFileError)
AbsolutePathError = _filter_mirror(tarfile.AbsolutePathError)
LinkOutsideDestinationError = _filter_mirror(tarfile.LinkOutsideDestinationError)
LinkFallbackError = _filter_mirror(tarfile.LinkFallbackError)

_MIRRORS: tuple[tuple[type[Exception], type[Exception]], ...] = (
    (tarfile.LinkFallbackError, LinkFallbackError),
    (tarfile.LinkOutsideDestinationError, LinkOutsideDestinationError),
    (tarfile.AbsolutePathError, AbsolutePathError),
    (tarfile.SpecialFileError, SpecialFileError),
    (tarfile.OutsideDestinationError, OutsideDestinationError),
    (tarfile.AbsoluteLinkError, AbsoluteLinkError),
    (tarfile.FilterError, FilterError),
    (tarfile.HeaderError, HeaderError),
    (tarfile.ExtractError, ExtractError),
    (tarfile.StreamError, StreamError),
    (tarfile.CompressionError, CompressionError),
    (tarfile.ReadError, ReadError),
    (tarfile.TarError, TarError),
)


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — tarfile answers many kinds
    """`fn`'s answer, with a failure raised as its mirror.

    `tarfile`'s sentences name the archive or the member, never a call
    (`file could not be opened successfully`, `'b' is outside the
    destination`), so they pass through unchanged (ADR 38). A failure on the
    disk is worded as `Path`'s are.
    """
    try:
        return on_disk(fn, *args, **kwargs)
    except tarfile.TarError as exc:
        reraise_programs_own(exc)
        mirror = next(m for native, m in _MIRRORS if isinstance(exc, native))
        raise mirror(str(exc)) from None
    except KeyError as exc:
        reraise_programs_own(exc)
        raise mirrors.KeyError(exc.args[0] if exc.args else "") from None
    except EOFError as exc:
        reraise_programs_own(exc)
        raise mirrors.EOFError(str(exc)) from None


def _optional_text(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else a_text(value, selector, role, "")


def _member(value: object, selector: str) -> str | tarfile.TarInfo:
    if isinstance(value, TarInfo):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a member's name or a TarInfo, "
        f"got {article(type(value).__name__)}"
    )


def _info(value: object, selector: str, role: str) -> tarfile.TarInfo:
    if isinstance(value, TarInfo):
        return value._native
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a TarInfo, got {article(type(value).__name__)}"
    )


def _answered_info(value: object, selector: str) -> tarfile.TarInfo | None:
    """What a program's filter block answers: a `TarInfo`, or `None` to skip."""
    if _is_absent(value):
        return None
    return _info(value, selector, "filter")


def _add_filter(
    value: object, selector: str
) -> Callable[[tarfile.TarInfo], Any] | None:
    if _is_absent(value):
        return None
    block = a_block(
        value, selector, "a block over a TarInfo", spelt="name, filter=lambda info: …"
    )

    def chosen(info: tarfile.TarInfo) -> tarfile.TarInfo | None:
        return _answered_info(block(TarInfo._of(info)), selector)

    return chosen


def _extract_filter(value: object, selector: str) -> object:
    """A named filter (`"data"`), or a block over a member and a destination."""
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    block = a_block(
        value,
        selector,
        "a filter's name or a block over a TarInfo and a path",
        spelt='path, filter="data"',
    )

    def chosen(
        info: tarfile.TarInfo, path: str | os.PathLike[str]
    ) -> tarfile.TarInfo | None:
        return _answered_info(block(TarInfo._of(info), Str(os.fspath(path))), selector)

    return chosen


def _members(value: object, selector: str) -> list[tarfile.TarInfo] | None:
    if _is_absent(value):
        return None
    return [_info(m, selector, "members") for m in a_collection(value, selector)]


# What `TarInfo.replace` changes, as Python 3.15's does.
_REPLACEABLE = frozenset(
    {"name", "mtime", "mode", "linkname", "uid", "gid", "uname", "gname", "deep"}
)


@final
class TarInfo(Object, name="TarInfo"):
    """What an archive knows of one member: `Tarfile.TarInfo("a.txt")`.

    Its fields are attributes, read and assigned as Python's are (ADR 115):
    `info.size = 5` before `addfile`. `replace` answers a copy with some of
    them changed, as Python's does.
    """

    __slots__ = ("_native",)

    _native: tarfile.TarInfo

    def __init__(self, name: Str | str = "") -> None:
        self._native = tarfile.TarInfo(a_text(name, "TarInfo", "name", ""))

    @classmethod
    def _of(cls, native: tarfile.TarInfo) -> TarInfo:
        info = object.__new__(cls)
        info._native = native
        return info

    def replace(self, **changes: object) -> TarInfo:
        natives = {
            name: _faithful(value) if not _is_absent(value) else None
            for name, value in changes.items()
        }
        if unknown := sorted(set(natives) - _REPLACEABLE):
            raise mirrors.TypeError(
                f"#replace has no field {unknown[0]!r} to change on a TarInfo"
            )
        return TarInfo._of(
            self._native.replace(**natives)  # ty: ignore[invalid-argument-type]
        )

    def get_info(self) -> Dict:
        return cast("Dict", to_poop(self._native.get_info()))

    def tobuf(
        self,
        format: Int | int = tarfile.DEFAULT_FORMAT,  # noqa: A002 — tarfile's own name
        encoding: Str | str = tarfile.ENCODING,
        errors: Str | str = "surrogateescape",
    ) -> Bytes:
        return Bytes(
            answer(
                self._native.tobuf,
                an_int(format, "tobuf", "format"),
                a_text(encoding, "tobuf", "encoding", tarfile.ENCODING),
                a_text(errors, "tobuf", "errors", "surrogateescape"),
            )
        )

    def isfile(self) -> Boolean:
        return to_boolean(self._native.isfile())

    def isreg(self) -> Boolean:
        return to_boolean(self._native.isreg())

    def isdir(self) -> Boolean:
        return to_boolean(self._native.isdir())

    def issym(self) -> Boolean:
        return to_boolean(self._native.issym())

    def islnk(self) -> Boolean:
        return to_boolean(self._native.islnk())

    def ischr(self) -> Boolean:
        return to_boolean(self._native.ischr())

    def isblk(self) -> Boolean:
        return to_boolean(self._native.isblk())

    def isfifo(self) -> Boolean:
        return to_boolean(self._native.isfifo())

    def isdev(self) -> Boolean:
        return to_boolean(self._native.isdev())

    def issparse(self) -> Boolean:
        return to_boolean(self._native.issparse())

    name = field("TarInfo", "name", "str")
    path = field("TarInfo", "path", "str")
    size = field("TarInfo", "size", "int")
    mtime = field("TarInfo", "mtime", "number")
    mode = field("TarInfo", "mode", "int")
    type = field("TarInfo", "type", "bytes")
    linkname = field("TarInfo", "linkname", "str")
    linkpath = field("TarInfo", "linkpath", "str")
    uid = field("TarInfo", "uid", "int")
    gid = field("TarInfo", "gid", "int")
    uname = field("TarInfo", "uname", "str")
    gname = field("TarInfo", "gname", "str")
    chksum = field("TarInfo", "chksum", "int")
    devmajor = field("TarInfo", "devmajor", "int")
    devminor = field("TarInfo", "devminor", "int")
    offset = field("TarInfo", "offset", "int")
    offset_data = field("TarInfo", "offset_data", "int")

    @property
    def pax_headers(self) -> Dict:
        return to_poop(dict(self._native.pax_headers))

    def __str__(self) -> str:
        # Python's repr carries the record's address, which no program reads.
        return f"<TarInfo {self._native.name!r}>"


def _open(
    selector: str,
    name: object,
    mode: object,
    fileobj: object,
    bufsize: object = tarfile.RECORDSIZE,
    **options: object,
) -> tarfile.TarFile:
    if _is_absent(name) and _is_absent(fileobj):
        raise mirrors.TypeError(f"#{selector} expects a name or a fileobj, got neither")
    kwargs: dict[str, object] = {}
    for role, value in options.items():
        if _is_absent(value):
            continue
        if role in {"encoding", "errors"}:
            kwargs[role] = a_text(value, selector, role, "")
        elif role in {"dereference", "ignore_zeros"}:
            kwargs[role] = a_flag(value, selector, role)
        else:
            kwargs[role] = an_int(value, selector, role)
    return answer(
        tarfile.open,
        None if _is_absent(name) else a_path(name, selector, "name"),
        a_text(mode, selector, "mode", "r"),
        None if _is_absent(fileobj) else archive(fileobj, selector),
        an_int(bufsize, selector, "bufsize"),
        **kwargs,
    )


@final
class TarFile(Object, name="TarFile"):
    """An archive opened to read or write: `Tarfile.open("a.tar.gz")`.

    A context manager for `With`, which closes it. `name` is an attribute.
    """

    __slots__ = ("_native",)

    _native: tarfile.TarFile

    def __init__(  # noqa: PLR0913 — tarfile's own parameters
        self,
        name: object = None,
        mode: Str | str = "r",
        fileobj: object = None,
        *,
        format: Number = None,  # noqa: A002 — tarfile's own name
        dereference: Flag | NoneClass | None = None,
        ignore_zeros: Flag | NoneClass | None = None,
        encoding: Text = None,
        errors: Text = None,
    ) -> None:
        raw_mode = a_text(mode, "TarFile", "mode", "r")
        if raw_mode not in {"r", "a", "w", "x"}:
            raise mirrors.ValueError(
                "#TarFile's mode must be 'r', 'a', 'w' or 'x' — "
                f"a compressed archive is opened by Tarfile.open, got {raw_mode!r}"
            )
        self._native = _open(
            "TarFile",
            name,
            f"{raw_mode}:",
            fileobj,
            format=format,
            dereference=dereference,
            ignore_zeros=ignore_zeros,
            encoding=encoding,
            errors=errors,
        )

    @classmethod
    def _of(cls, native: tarfile.TarFile) -> TarFile:
        archive = object.__new__(cls)
        archive._native = native
        return archive

    @staticmethod
    def open(  # noqa: PLR0913 — tarfile's own parameters
        name: object = None,
        mode: Str | str = "r",
        fileobj: object = None,
        bufsize: Int | int = tarfile.RECORDSIZE,
        *,
        format: Number = None,  # noqa: A002 — tarfile's own name
        dereference: Flag | NoneClass | None = None,
        ignore_zeros: Flag | NoneClass | None = None,
        encoding: Text = None,
        errors: Text = None,
        compresslevel: Number = None,
        preset: Number = None,
    ) -> TarFile:
        """`Tarfile.open`, as Python's `TarFile.open` is `tarfile.open`."""
        return Tarfile.open(
            name,
            mode,
            fileobj,
            bufsize,
            format=format,
            dereference=dereference,
            ignore_zeros=ignore_zeros,
            encoding=encoding,
            errors=errors,
            compresslevel=compresslevel,
            preset=preset,
        )

    # Reading.

    def getmember(self, name: Str) -> TarInfo:
        return TarInfo._of(
            answer(self._native.getmember, a_text(name, "getmember", "name", ""))
        )

    def getmembers(self) -> List:
        return List(*(TarInfo._of(m) for m in answer(self._native.getmembers)))

    def getnames(self) -> List:
        return List(*(Str(n) for n in answer(self._native.getnames)))

    def next(self) -> TarInfo | NoneClass:
        member = answer(self._native.next)
        return none if member is None else TarInfo._of(member)

    def list(self, verbose: Flag = True, *, members: object = None) -> NoneClass:
        answer(
            self._native.list,
            a_flag(verbose, "list", "verbose"),
            members=_members(members, "list"),
        )
        return none

    def extractfile(self, member: object) -> File | NoneClass:
        native = answer(self._native.extractfile, _member(member, "extractfile"))
        return none if native is None else File._of(native, binary=True)

    def extract(
        self,
        member: object,
        path: object = "",
        set_attrs: Flag = True,
        *,
        numeric_owner: Flag = False,
        filter: object = None,  # noqa: A002 — tarfile's own name
    ) -> NoneClass:
        answer(
            self._native.extract,
            _member(member, "extract"),
            a_path(path, "extract", "path"),
            a_flag(set_attrs, "extract", "set_attrs"),
            numeric_owner=a_flag(numeric_owner, "extract", "numeric_owner"),
            filter=_extract_filter(filter, "extract"),
        )
        return none

    def extractall(
        self,
        path: object = ".",
        members: object = None,
        *,
        numeric_owner: Flag = False,
        filter: object = None,  # noqa: A002 — tarfile's own name
    ) -> NoneClass:
        answer(
            self._native.extractall,
            a_path(path, "extractall", "path"),
            _members(members, "extractall"),
            numeric_owner=a_flag(numeric_owner, "extractall", "numeric_owner"),
            filter=_extract_filter(filter, "extractall"),
        )
        return none

    # Writing.

    def add(
        self,
        name: object,
        arcname: object = None,
        recursive: Flag = True,
        *,
        filter: object = None,  # noqa: A002 — tarfile's own name
    ) -> NoneClass:
        answer(
            self._native.add,
            a_path(name, "add", "name"),
            None if _is_absent(arcname) else a_path(arcname, "add", "arcname"),
            a_flag(recursive, "add", "recursive"),
            filter=_add_filter(filter, "add"),
        )
        return none

    def addfile(self, tarinfo: TarInfo, fileobj: object = None) -> NoneClass:
        source = None
        if not _is_absent(fileobj):
            if not isinstance(fileobj, File):
                raise mirrors.TypeError(
                    "#addfile's fileobj must be a file, "
                    f"got {article(type(fileobj).__name__)}"
                )
            source = fileobj._file
        answer(self._native.addfile, _info(tarinfo, "addfile", "tarinfo"), source)
        return none

    def gettarinfo(
        self, name: object = None, arcname: object = None, fileobj: object = None
    ) -> TarInfo:
        source = None
        if not _is_absent(fileobj):
            if not isinstance(fileobj, File):
                raise mirrors.TypeError(
                    "#gettarinfo's fileobj must be a file, "
                    f"got {article(type(fileobj).__name__)}"
                )
            source = fileobj._file
        return TarInfo._of(
            answer(
                self._native.gettarinfo,
                None if _is_absent(name) else a_path(name, "gettarinfo", "name"),
                None
                if _is_absent(arcname)
                else a_path(arcname, "gettarinfo", "arcname"),
                source,
            )
        )

    def close(self) -> NoneClass:
        answer(self._native.close)
        return none

    @property
    def name(self) -> Str | NoneClass:
        name = self._native.name
        return none if name is None else Str(str(name))

    def __enter__(self) -> TarFile:
        return self

    def __exit__(self, *_exc: object) -> None:
        answer(self._native.close)

    def __str__(self) -> str:
        return f"<TarFile {self._native.name!r}>"


def _filtered(
    fn: Callable[[tarfile.TarInfo, str], tarfile.TarInfo | None],
    selector: str,
    member: object,
    dest_path: object,
) -> TarInfo | NoneClass:
    native = answer(
        fn, _info(member, selector, "member"), a_path(dest_path, selector, "dest_path")
    )
    return none if native is None else TarInfo._of(native)


@final
class Tarfile(Object, name="Tarfile"):
    """Python's `tarfile`, as a class: `Tarfile.open("a.tar.gz")`.

    Every name in Python 3.15's `tarfile.__all__`.
    `tests/test_types/test_tarfile.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    ENCODING = Str(tarfile.ENCODING)
    USTAR_FORMAT = Int(tarfile.USTAR_FORMAT)
    GNU_FORMAT = Int(tarfile.GNU_FORMAT)
    PAX_FORMAT = Int(tarfile.PAX_FORMAT)
    DEFAULT_FORMAT = Int(tarfile.DEFAULT_FORMAT)

    TarError = TarError
    ReadError = ReadError
    CompressionError = CompressionError
    StreamError = StreamError
    ExtractError = ExtractError
    HeaderError = HeaderError
    FilterError = FilterError
    AbsoluteLinkError = AbsoluteLinkError
    OutsideDestinationError = OutsideDestinationError
    SpecialFileError = SpecialFileError
    AbsolutePathError = AbsolutePathError
    LinkOutsideDestinationError = LinkOutsideDestinationError
    LinkFallbackError = LinkFallbackError

    TarFile = TarFile
    TarInfo = TarInfo

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Tarfile has no instances — send its functions to the class, "
            'as in Tarfile.open("a.tar.gz")'
        )

    @staticmethod
    def open(  # noqa: PLR0913 — tarfile's own parameters
        name: object = None,
        mode: Str | str = "r",
        fileobj: object = None,
        bufsize: Int | int = tarfile.RECORDSIZE,
        *,
        format: Number = None,  # noqa: A002 — tarfile's own name
        dereference: Flag | NoneClass | None = None,
        ignore_zeros: Flag | NoneClass | None = None,
        encoding: Text = None,
        errors: Text = None,
        compresslevel: Number = None,
        preset: Number = None,
    ) -> TarFile:
        return TarFile._of(
            _open(
                "open",
                name,
                mode,
                fileobj,
                bufsize,
                format=format,
                dereference=dereference,
                ignore_zeros=ignore_zeros,
                encoding=encoding,
                errors=errors,
                compresslevel=compresslevel,
                preset=preset,
            )
        )

    @staticmethod
    def is_tarfile(name: object) -> Boolean:
        return to_boolean(answer(tarfile.is_tarfile, archive(name, "is_tarfile")))

    @staticmethod
    def fully_trusted_filter(member: TarInfo, dest_path: object) -> TarInfo | NoneClass:
        return _filtered(
            tarfile.fully_trusted_filter, "fully_trusted_filter", member, dest_path
        )

    @staticmethod
    def tar_filter(member: TarInfo, dest_path: object) -> TarInfo | NoneClass:
        return _filtered(tarfile.tar_filter, "tar_filter", member, dest_path)

    @staticmethod
    def data_filter(member: TarInfo, dest_path: object) -> TarInfo | NoneClass:
        return _filtered(tarfile.data_filter, "data_filter", member, dest_path)
