"""`Tarfile`, the injected class that mirrors Python's `tarfile` module.

Built as `Zipfile` is
(`doc/adr/0156-tarfile-is-an-injected-class-mirroring-the-tarfile-module.md`):
its constants and exceptions are attributes, its functions are messages of the
class, and `TarFile` and `TarInfo` are POOP types reached through it, which
answer the methods Python's have, Python's attributes being attributes
(ADR 114). An archive is a `str`, a `Path` or an open `File`, and a member
read is a `File`. The disk is reached with no sandbox (ADR 111).
"""

import io
import os
import tarfile
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import (
    a_block,
    a_collection,
    a_number,
    a_text,
    an_int,
    bytes_like,
)
from poop.types._bridge import to_poop, to_python
from poop.types._error_fields import python_s
from poop.types._field import field
from poop.types._filelike import filelike
from poop.types._hooked import begun, copied, crossing, past
from poop.types._iterable_mixin import _IterableMixin
from poop.types._live import lent, live
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._settings import Setting, opened
from poop.types._unwrap import _is_absent
from poop.types.block import Block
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
from poop.types.zipfile_ import a_file_name, a_flag, a_path, archive, named

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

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


def _refused(self: BaseException) -> object:
    """The member a filter refused; none on an error a program built."""
    native = vars(self).get("_tarinfo")
    return none if native is None else TarInfo._of(native)


FilterError = module_mirror(
    tarfile.FilterError, TarError, {"tarinfo": property(_refused)}
)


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
        raised = mirror(str(exc))
        if isinstance(exc, tarfile.FilterError):
            vars(raised)["_tarinfo"] = exc.tarinfo
        raise raised from None
    except KeyError as exc:
        reraise_programs_own(exc)
        raise mirrors.KeyError(exc.args[0] if exc.args else "") from None
    except EOFError as exc:
        reraise_programs_own(exc)
        raise mirrors.EOFError(str(exc)) from None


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

    # `extraction_filter` answers the block it was given.
    cast("Any", chosen).given = block
    return chosen


def _members(value: object, selector: str) -> list[tarfile.TarInfo] | None:
    if _is_absent(value):
        return None
    return [_info(m, selector, "members") for m in a_collection(value, selector)]


# What `TarInfo.replace` changes, as Python 3.15's does.
_REPLACEABLE = frozenset(
    {"name", "mtime", "mode", "linkname", "uid", "gid", "uname", "gname", "deep"}
)


def _headers(value: object, owner: str) -> Any:  # noqa: ANN401 — a mapping of `str`
    raw = to_python(value)
    if isinstance(raw, dict) and all(
        isinstance(part, str) for pair in raw.items() for part in pair
    ):
        return lent(value)
    raise mirrors.TypeError(
        f"#{owner}'s pax_headers must be a dict of strs, "
        f"got {article(type(value).__name__)}"
    )


_INFO_HOOKS = {
    name: crossing(name)
    for name in (
        "get_info",
        "tobuf",
        *(n for n in vars(tarfile.TarInfo) if n[:2] == "is"),
    )
}


@final
class TarInfo(Object, name="TarInfo"):
    """What an archive knows of one member: `Tarfile.TarInfo("a.txt")`.

    Its fields are attributes, read and assigned as Python's are (ADR 114):
    `info.size = 5` before `addfile`. `replace` answers a copy with some of
    them changed, as Python's does.
    """

    __slots__ = ("_native",)

    _native: tarfile.TarInfo

    def __init__(self, name: Str | str = "") -> None:
        begun(self, tarfile.TarInfo, _INFO_HOOKS)(a_text(name, "TarInfo", "name", ""))

    @classmethod
    def _of(cls, native: tarfile.TarInfo) -> TarInfo:
        info = object.__new__(cls)
        info._native = native
        return info

    @classmethod
    def frombuf(
        cls, buf: object, encoding: Str | str, errors: Str | str = "surrogateescape"
    ) -> TarInfo:
        """The member a header of 512 bytes describes, as `tobuf` writes it."""
        native = answer(
            tarfile.TarInfo.frombuf,
            bytes(bytes_like(buf, "frombuf")),
            a_text(encoding, "frombuf", "encoding", ""),
            a_text(errors, "frombuf", "errors", "surrogateescape"),
        )
        if cls.__module__ != "__main__":
            return cls._of(native)
        # Python calls the class with nothing, and fills in what it makes.
        info = cls()
        if not hasattr(info, "_native"):
            # Its `__init__` sent nothing up.
            info._native = native
        for name in tarfile.TarInfo.__slots__:
            if hasattr(native, name):
                setattr(info._native, name, getattr(native, name))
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
        changed = past(self._native).replace(**natives)
        return copied(self, changed, tarfile.TarInfo, _INFO_HOOKS)

    def get_info(self) -> Dict:
        return cast("Dict", to_poop(past(self._native).get_info()))

    def tobuf(
        self,
        format: Int | int = tarfile.DEFAULT_FORMAT,  # noqa: A002 — tarfile's own name
        encoding: Str | str = tarfile.ENCODING,
        errors: Str | str = "surrogateescape",
    ) -> Bytes:
        return Bytes(
            answer(
                past(self._native).tobuf,
                an_int(format, "tobuf", "format"),
                a_text(encoding, "tobuf", "encoding", tarfile.ENCODING),
                a_text(errors, "tobuf", "errors", "surrogateescape"),
            )
        )

    def isfile(self) -> Boolean:
        return to_boolean(past(self._native).isfile())

    def isreg(self) -> Boolean:
        return to_boolean(past(self._native).isreg())

    def isdir(self) -> Boolean:
        return to_boolean(past(self._native).isdir())

    def issym(self) -> Boolean:
        return to_boolean(past(self._native).issym())

    def islnk(self) -> Boolean:
        return to_boolean(past(self._native).islnk())

    def ischr(self) -> Boolean:
        return to_boolean(past(self._native).ischr())

    def isblk(self) -> Boolean:
        return to_boolean(past(self._native).isblk())

    def isfifo(self) -> Boolean:
        return to_boolean(past(self._native).isfifo())

    def isdev(self) -> Boolean:
        return to_boolean(past(self._native).isdev())

    def issparse(self) -> Boolean:
        return to_boolean(past(self._native).issparse())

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
        return live(self._native.pax_headers)

    @pax_headers.setter
    def pax_headers(self, value: object) -> None:
        self._native.pax_headers = _headers(value, "TarInfo")

    @property
    def sparse(self) -> object:
        """A sparse member's map, a `list` of `(offset, size)`, or `None`."""
        return to_poop(self._native.sparse)

    def __str__(self) -> str:
        # Python's repr carries the record's address, which no program reads.
        return f"<{type(self).__name__} {self._native.name!r}>"


def _source(
    selector: str, name: object, fileobj: object, mode: object
) -> tuple[Any, str, Any]:
    """The archive a program names or hands over, and the mode to open it in."""
    if _is_absent(name) and _is_absent(fileobj):
        raise mirrors.TypeError(f"#{selector} expects a name or a fileobj, got neither")
    return (
        None if _is_absent(name) else a_file_name(name, selector, "name"),
        a_text(mode, selector, "mode", "r"),
        None if _is_absent(fileobj) else archive(fileobj, selector),
    )


def _seen(native: object) -> object:
    """What an archive sends itself, as the program's override reads it."""
    if isinstance(native, tarfile.TarInfo):
        return TarInfo._of(native)
    if isinstance(native, io.IOBase):
        return File._of(cast("Any", native), binary=True)
    if callable(native):
        # The filter `add` hands on to itself, for the files of a directory.
        block = native
        return Block(lambda info: _seen(block(_sent(info))))
    return to_poop(native)


def _sent(value: object) -> object:
    """What the program's override answers, as `tarfile` takes it."""
    if isinstance(value, List):
        return [_sent(item) for item in value]
    if isinstance(value, TarInfo):
        return value._native
    return value._file if isinstance(value, File) else to_python(value)


_HOOKS = {
    name: crossing(name, _seen, _sent)
    for name in (
        "add",
        "addfile",
        "close",
        "getmember",
        "getmembers",
        "gettarinfo",
        "next",
    )
}

_OPTIONS: dict[str, Callable[[object, str, str], object]] = {
    "format": an_int,
    "dereference": a_flag,
    "ignore_zeros": a_flag,
    "encoding": lambda value, owner, name: a_text(value, owner, name, ""),
    "errors": lambda value, owner, name: a_text(value, owner, name, ""),
    "pax_headers": lambda value, owner, _name: _headers(value, owner),
    "debug": an_int,
    "errorlevel": an_int,
    "copybufsize": an_int,
    "stream": a_flag,
    "mtime": lambda value, owner, name: a_number(
        value, f"#{owner}'s {name}", real=True
    ),
    "compresslevel": an_int,
    "preset": an_int,
}


def _options(given: dict[str, object], selector: str) -> dict[str, object]:
    """The options a program passed, as `tarfile` takes them."""
    unknown = sorted(set(given) - set(_OPTIONS))
    if unknown:
        raise mirrors.TypeError(f"#{selector} has no option {unknown[0]!r}")
    return {
        name: _OPTIONS[name](value, selector, name)
        for name, value in given.items()
        if not _is_absent(value)
    }


def _optional(name: str) -> Setting:
    """An option a program reads and assigns, and may write in a class's body."""
    default = getattr(tarfile.TarFile, name)

    def crossed(value: object, name: str) -> object:
        return None if _is_absent(value) else _OPTIONS[name](value, "TarFile", name)

    return Setting(name, crossed, to_poop(default))


def _kept_filter(native: object) -> object:
    return getattr(native, "given", None) or to_poop(native)


@final
class TarFile(_IterableMixin[TarInfo], Object, name="TarFile"):
    """An archive opened to read or write: `Tarfile.open("a.tar.gz")`.

    A context manager for `With`, which closes it, and a collection of its
    members, walked by `do`. What Python keeps on the class, `dereference` and
    `errorlevel` among them, a program may write in the body of its own.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: tarfile.TarFile

    def __init__(
        self,
        name: object = None,
        mode: Str | str = "r",
        fileobj: object = None,
        format: Number = None,  # noqa: A002 — tarfile's own name
        **options: object,
    ) -> None:
        raw_mode = a_text(mode, "TarFile", "mode", "r")
        if raw_mode not in {"r", "a", "w", "x"}:
            raise mirrors.ValueError(
                "#TarFile's mode must be 'r', 'a', 'w' or 'x' — "
                f"a compressed archive is opened by Tarfile.open, got {raw_mode!r}"
            )
        answer(
            opened(self, tarfile.TarFile, _HOOKS),
            *_source("TarFile", name, fileobj, raw_mode),
            **_options({"format": format, **options}, "TarFile"),
        )

    @classmethod
    def _of(cls, native: tarfile.TarFile) -> TarFile:
        archive = object.__new__(cls)
        archive._native = native
        return archive

    @classmethod
    def open(
        cls,
        name: object = None,
        mode: Str | str = "r",
        fileobj: object = None,
        bufsize: Int | int = tarfile.RECORDSIZE,
        **options: object,
    ) -> TarFile:
        """`Tarfile.open`, answering an archive of the class it is sent to."""
        native: type[tarfile.TarFile] = tarfile.TarFile
        made: list[TarFile] = []
        if cls is not TarFile:

            def build(
                _class: type,
                path: Any = None,  # noqa: ANN401 — a path `tarfile` hands on
                mode: str = "r",
                fileobj: Any = None,  # noqa: ANN401 — any file `tarfile` opened
                **more: object,
            ) -> tarfile.TarFile:
                file = none if fileobj is None else File._of(fileobj, binary=True)
                at = none if path is None else Str(os.fspath(path))
                given = {key: to_poop(value) for key, value in more.items()}
                try:
                    made.append(cls(at, Str(mode), file, **given))
                except TarError as exc:
                    # `tarfile` tries one compression after another, and reads
                    # why each did not open.
                    reraise_programs_own(exc)
                    raise python_s(cast("Any", type(exc))._native, exc) from None
                return made[-1]._native

            # What `tarfile` builds the archive with, once it has opened the
            # compressed file under it.
            native = type("TarFile", (tarfile.TarFile,), {"__new__": build})
        path, raw_mode, source = _source("open", name, fileobj, mode)
        archive = answer(
            native.open,
            path,
            raw_mode,
            source,
            an_int(bufsize, "open", "bufsize"),
            **_options(options, "open"),
        )
        return made[-1] if made else TarFile._of(archive)

    # Reading.

    def __iter__(self) -> Iterator[TarInfo]:
        members = answer(iter, self._native)
        while (member := answer(next, members, None)) is not None:
            yield TarInfo._of(member)

    def getmember(self, name: Str) -> TarInfo:
        return TarInfo._of(
            answer(past(self._native).getmember, a_text(name, "getmember", "name", ""))
        )

    def getmembers(self) -> List:
        return List(*(TarInfo._of(m) for m in answer(past(self._native).getmembers)))

    def getnames(self) -> List:
        return List(*(Str(n) for n in answer(past(self._native).getnames)))

    def next(self) -> TarInfo | NoneClass:
        member = answer(past(self._native).next)
        return none if member is None else TarInfo._of(member)

    def list(self, verbose: Flag = True, *, members: object = None) -> NoneClass:
        answer(
            past(self._native).list,
            a_flag(verbose, "list", "verbose"),
            members=_members(members, "list"),
        )
        return none

    def extractfile(self, member: object) -> File | NoneClass:
        native = answer(past(self._native).extractfile, _member(member, "extractfile"))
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
            past(self._native).extract,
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
            past(self._native).extractall,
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
            past(self._native).add,
            a_file_name(name, "add", "name"),
            None if _is_absent(arcname) else a_path(arcname, "add", "arcname"),
            a_flag(recursive, "add", "recursive"),
            filter=_add_filter(filter, "add"),
        )
        return none

    def addfile(self, tarinfo: TarInfo, fileobj: object = None) -> NoneClass:
        source = None
        if not _is_absent(fileobj):
            source = (
                fileobj._file
                if isinstance(fileobj, File)
                else filelike(fileobj, "read")
            )
            if source is None:
                raise mirrors.TypeError(
                    "#addfile's fileobj must be a file, "
                    f"got {article(type(fileobj).__name__)}"
                )
        answer(past(self._native).addfile, _info(tarinfo, "addfile", "tarinfo"), source)
        return none

    def gettarinfo(
        self, name: object = None, arcname: object = None, fileobj: object = None
    ) -> TarInfo:
        source = None
        if not _is_absent(fileobj):
            source = (
                fileobj._file
                if isinstance(fileobj, File)
                else filelike(fileobj, "fileno")
            )
            if source is None:
                raise mirrors.TypeError(
                    "#gettarinfo's fileobj must be a file, "
                    f"got {article(type(fileobj).__name__)}"
                )
        return TarInfo._of(
            answer(
                past(self._native).gettarinfo,
                None if _is_absent(name) else a_path(name, "gettarinfo", "name"),
                None
                if _is_absent(arcname)
                else a_path(arcname, "gettarinfo", "arcname"),
                source,
            )
        )

    def close(self) -> NoneClass:
        answer(past(self._native).close)
        return none

    format = _optional("format")
    dereference = _optional("dereference")
    ignore_zeros = _optional("ignore_zeros")
    encoding = _optional("encoding")
    errors = _optional("errors")
    debug = _optional("debug")
    errorlevel = _optional("errorlevel")
    extraction_filter = Setting(
        "extraction_filter", _extract_filter, none, read=_kept_filter
    )

    @property
    def mode(self) -> Str:
        return Str(self._native.mode)

    @property
    def pax_headers(self) -> Dict:
        """The headers the archive holds for all of its members."""
        return live(self._native.pax_headers)

    @pax_headers.setter
    def pax_headers(self, value: object) -> None:
        self._native.pax_headers = _headers(value, "TarFile")

    @property
    def name(self) -> Str | NoneClass:
        name = self._native.name
        return none if name is None else Str(str(name))

    def __enter__(self) -> TarFile:
        # A closed archive refuses: only the native knows that it is one.
        answer(self._native.__enter__)
        return self

    def __exit__(self, kind: object, *_rest: object) -> None:
        # A body that failed leaves no end-of-archive block, as in Python: what
        # it wrote reads as cut short, not as whole.
        failed = None if _is_absent(kind) else Exception
        answer(self._native.__exit__, failed, None, None)

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native.name!r}>"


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

    # The values of `TarInfo.type`.
    REGTYPE = Bytes(tarfile.REGTYPE)
    AREGTYPE = Bytes(tarfile.AREGTYPE)
    LNKTYPE = Bytes(tarfile.LNKTYPE)
    SYMTYPE = Bytes(tarfile.SYMTYPE)
    CHRTYPE = Bytes(tarfile.CHRTYPE)
    BLKTYPE = Bytes(tarfile.BLKTYPE)
    DIRTYPE = Bytes(tarfile.DIRTYPE)
    FIFOTYPE = Bytes(tarfile.FIFOTYPE)
    CONTTYPE = Bytes(tarfile.CONTTYPE)
    GNUTYPE_LONGNAME = Bytes(tarfile.GNUTYPE_LONGNAME)
    GNUTYPE_LONGLINK = Bytes(tarfile.GNUTYPE_LONGLINK)
    GNUTYPE_SPARSE = Bytes(tarfile.GNUTYPE_SPARSE)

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
    def open(
        name: object = None,
        mode: Str | str = "r",
        fileobj: object = None,
        bufsize: Int | int = tarfile.RECORDSIZE,
        **options: object,
    ) -> TarFile:
        return TarFile.open(name, mode, fileobj, bufsize, **options)

    @staticmethod
    def is_tarfile(name: object) -> Boolean:
        return to_boolean(answer(tarfile.is_tarfile, named(name, "is_tarfile")))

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
