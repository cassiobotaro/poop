"""`Shutil`, the injected class that mirrors Python's `shutil` module.

Built as `Tempfile` is
(`doc/adr/0154-shutil-is-an-injected-class-mirroring-the-shutil-module.md`):
its functions are messages of the class, under `shutil`'s names and with
`shutil`'s parameters, and its three exceptions are attributes. A path is a
`str` or a `Path`, and a file is the `File` that `Path.open` answers. The disk
is reached with no sandbox, as `Path` reaches it (ADR 111).
"""

import os
import pathlib
import shutil
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, a_collection, a_text, an_int
from poop.types._bridge import to_poop
from poop.types._filelike import filelike
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent, as_flag
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.named_tuple import namedtuple
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import Path, PurePath, a_segment
from poop.types.path_ import answer as on_disk
from poop.types.set import Set
from poop.types.string import Str
lazy from poop.types.boolean import Boolean

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple

    type Flag = Boolean | bool
    type Name = Str | PurePath


Error = module_mirror(shutil.Error, "OSError")
SameFileError = module_mirror(shutil.SameFileError, Error)
SpecialFileError = module_mirror(shutil.SpecialFileError, "OSError")
# What `unpack_archive` raises for a file that is no archive of its kind, or of
# none it knows.
ReadError = module_mirror(shutil.ReadError, "OSError")

# What `get_terminal_size` and `disk_usage` answer: named tuples, as
# `os.terminal_size` and `shutil._ntuple_diskusage` are in Python.
_TerminalSize = namedtuple(Str("terminal_size"), Str("columns lines"))
_Usage = namedtuple(Str("usage"), Str("total used free"))


def _path(value: object, selector: str) -> str | pathlib.PurePath:
    return a_segment(value, selector)


def _word(value: object, selector: str) -> str | bytes | pathlib.PurePath:
    """A path a copy, a move or a removal takes: a `str`, a `bytes` or a path.

    `shutil` answers a `bytes` destination for a `bytes` source, as
    `shutil.copy(b"a", b"b")` does; `make_archive` and `unpack_archive` take
    no `bytes`, as Python's do not.
    """
    value = pathed(value)
    raw = _faithful(value)
    if isinstance(raw, bytes):
        return raw
    if isinstance(value, PurePath) or isinstance(raw, str):
        return a_segment(value, selector)
    raise mirrors.TypeError(
        f"#{selector} expects a str, a bytes or a path, "
        f"got {article(type(value).__name__)}"
    )


def _answered(native: object) -> object:
    """The destination `shutil` answers, as the kind the program gave."""
    if isinstance(native, pathlib.PurePath):
        return Path._of(pathlib.Path(native))
    return to_poop(native)


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _optional_text(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else a_text(value, selector, role, "")


def _owner(value: object, selector: str, role: str) -> str | int | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, (str, int)) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or an int, "
        f"got {article(type(value).__name__)}"
    )


def _file(value: object, selector: str, role: str) -> object:
    if isinstance(value, File):
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a file, got {article(type(value).__name__)}"
    )


def _copier(value: object, selector: str, spelt: str) -> Callable[[str, str], object]:
    block = a_block(
        value, selector, "a block over a source and a destination", spelt=spelt
    )

    def copy(src: str, dst: str) -> object:
        return block(Str(src), Str(dst))

    return copy


def _ignorer(
    value: object, selector: str
) -> Callable[[str, list[str]], set[str]] | None:
    if _is_absent(value):
        return None
    block = a_block(
        value,
        selector,
        "a block over a directory and its names",
        spelt="src, dst, ignore=lambda directory, names: …",
    )

    def ignore(directory: str, names: list[str]) -> set[str]:
        answer = block(Str(directory), List(*(Str(n) for n in names)))
        return {
            a_text(n, selector, "ignored name", "")
            for n in a_collection(answer, selector)
        }

    return ignore


def _copy(
    fn: Callable[..., Any], selector: str, src: object, dst: object, follow: object
) -> object:
    return _answered(
        on_disk(
            fn,
            _word(src, selector),
            _word(dst, selector),
            follow_symlinks=_flag(follow, selector, "follow_symlinks"),
        )
    )


@final
class Shutil(Object, name="Shutil"):
    """Python's `shutil`, as a class: `Shutil.copy("a.txt", "b.txt")`.

    Every name in Python 3.15's `shutil.__all__` but the four that register
    and unregister archive formats (ADR 154). `tests/test_types/
    test_shutil.py` holds the class to the rest, so a name a later Python
    adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    Error = Error
    SameFileError = SameFileError
    SpecialFileError = SpecialFileError
    ReadError = ReadError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Shutil has no instances — send its functions to the class, "
            'as in Shutil.copy("a.txt", "b.txt")'
        )

    # Files.

    @staticmethod
    def copyfileobj(fsrc: File, fdst: File, length: Int | int = 0) -> NoneClass:
        on_disk(
            shutil.copyfileobj,
            _file(fsrc, "copyfileobj", "fsrc"),
            _file(fdst, "copyfileobj", "fdst"),
            an_int(length, "copyfileobj", "length"),
        )
        return none

    @staticmethod
    def copyfile(src: Name, dst: Name, *, follow_symlinks: Flag = True) -> object:
        return _copy(shutil.copyfile, "copyfile", src, dst, follow_symlinks)

    @staticmethod
    def copymode(src: Name, dst: Name, *, follow_symlinks: Flag = True) -> NoneClass:
        _copy(shutil.copymode, "copymode", src, dst, follow_symlinks)
        return none

    @staticmethod
    def copystat(src: Name, dst: Name, *, follow_symlinks: Flag = True) -> NoneClass:
        _copy(shutil.copystat, "copystat", src, dst, follow_symlinks)
        return none

    @staticmethod
    def copy(src: Name, dst: Name, *, follow_symlinks: Flag = True) -> object:
        return _copy(shutil.copy, "copy", src, dst, follow_symlinks)

    @staticmethod
    def copy2(src: Name, dst: Name, *, follow_symlinks: Flag = True) -> object:
        return _copy(shutil.copy2, "copy2", src, dst, follow_symlinks)

    # Trees.

    @staticmethod
    def ignore_patterns(*patterns: Str) -> Callable[[Str, List], Set]:
        natives = [a_text(p, "ignore_patterns", "pattern", "") for p in patterns]
        ignore = shutil.ignore_patterns(*natives)

        def ignored(directory: Str, names: List) -> Set:
            raw = [
                a_text(n, "ignore_patterns", "name", "")
                for n in a_collection(names, "ignore_patterns")
            ]
            return Set(*(Str(n) for n in ignore(_faithful(directory), raw)))

        return ignored

    @staticmethod
    def copytree(  # noqa: PLR0913, PLR0917 — shutil's own parameters
        src: Name,
        dst: Name,
        symlinks: Flag = False,
        ignore: object = None,
        copy_function: object = None,
        ignore_dangling_symlinks: Flag = False,
        dirs_exist_ok: Flag = False,
    ) -> object:
        selector = "copytree"
        return _answered(
            on_disk(
                shutil.copytree,
                _word(src, selector),
                _word(dst, selector),
                symlinks=_flag(symlinks, selector, "symlinks"),
                ignore=_ignorer(ignore, selector),
                copy_function=(
                    shutil.copy2
                    if _is_absent(copy_function)
                    else _copier(
                        copy_function,
                        selector,
                        "src, dst, copy_function=lambda src, dst: …",
                    )
                ),
                ignore_dangling_symlinks=_flag(
                    ignore_dangling_symlinks, selector, "ignore_dangling_symlinks"
                ),
                dirs_exist_ok=_flag(dirs_exist_ok, selector, "dirs_exist_ok"),
            )
        )

    @staticmethod
    def rmtree(
        path: Name, ignore_errors: Flag = False, *, dir_fd: object = None
    ) -> NoneClass:
        on_disk(
            shutil.rmtree,
            _word(path, "rmtree"),
            ignore_errors=_flag(ignore_errors, "rmtree", "ignore_errors"),
            dir_fd=an_int(dir_fd, "rmtree", "dir_fd", None),
        )
        return none

    @staticmethod
    def move(src: Name, dst: Name, copy_function: object = None) -> object:
        return _answered(
            on_disk(
                shutil.move,
                _word(src, "move"),
                _word(dst, "move"),
                copy_function=(
                    shutil.copy2
                    if _is_absent(copy_function)
                    else _copier(copy_function, "move", "src, dst, lambda src, dst: …")
                ),
            )
        )

    # Archives.

    @staticmethod
    def make_archive(  # noqa: PLR0913, PLR0917 — shutil's own parameters
        base_name: Name,
        format: Str,  # noqa: A002 — shutil's own name
        root_dir: Name | NoneClass | None = None,
        base_dir: Name | NoneClass | None = None,
        verbose: Int | int = 0,
        dry_run: Flag = False,
        owner: Str | NoneClass | None = None,
        group: Str | NoneClass | None = None,
    ) -> Str:
        selector = "make_archive"
        return Str(
            on_disk(
                shutil.make_archive,
                _path(base_name, selector),
                a_text(format, selector, "format", ""),
                root_dir=None if _is_absent(root_dir) else _path(root_dir, selector),
                base_dir=None if _is_absent(base_dir) else _path(base_dir, selector),
                verbose=an_int(verbose, selector, "verbose"),
                dry_run=_flag(dry_run, selector, "dry_run"),
                owner=_optional_text(owner, selector, "owner"),
                group=_optional_text(group, selector, "group"),
            )
        )

    @staticmethod
    def get_archive_formats() -> List:
        return to_poop(shutil.get_archive_formats())

    @staticmethod
    def get_unpack_formats() -> List:
        return to_poop(shutil.get_unpack_formats())

    @staticmethod
    def unpack_archive(
        filename: Name,
        extract_dir: Name | NoneClass | None = None,
        format: Str | NoneClass | None = None,  # noqa: A002 — shutil's own name
        *,
        filter: Str | NoneClass | None = None,  # noqa: A002 — shutil's own name
    ) -> NoneClass:
        selector = "unpack_archive"
        on_disk(
            shutil.unpack_archive,
            _path(filename, selector),
            None if _is_absent(extract_dir) else _path(extract_dir, selector),
            _optional_text(format, selector, "format"),
            filter=_optional_text(filter, selector, "filter"),
        )
        return none

    # The system.

    @staticmethod
    def chown(
        path: Name,
        user: Str | Int | NoneClass | None = None,
        group: Str | Int | NoneClass | None = None,
        *,
        dir_fd: object = None,
        follow_symlinks: Flag = True,
    ) -> NoneClass:
        on_disk(
            shutil.chown,
            _word(path, "chown"),
            _owner(user, "chown", "user"),
            _owner(group, "chown", "group"),
            dir_fd=an_int(dir_fd, "chown", "dir_fd", None),
            follow_symlinks=_flag(follow_symlinks, "chown", "follow_symlinks"),
        )
        return none

    @staticmethod
    def which(
        cmd: Name,
        mode: Int | int = os.F_OK | os.X_OK,
        path: Str | NoneClass | None = None,
    ) -> object:
        found = shutil.which(
            _word(cmd, "which"),
            an_int(mode, "which", "mode"),
            cast("Any", None if _is_absent(path) else _word(path, "which")),
        )
        return none if found is None else to_poop(found)

    @staticmethod
    def get_terminal_size(fallback: object = None) -> Tuple:
        if _is_absent(fallback):
            size = shutil.get_terminal_size()
        else:
            columns, lines = (
                an_int(n, "get_terminal_size", "fallback")
                for n in a_collection(fallback, "get_terminal_size")
            )
            size = shutil.get_terminal_size((columns, lines))
        return _TerminalSize(Int(size.columns), Int(size.lines))

    @staticmethod
    def disk_usage(path: Name) -> Tuple:
        usage = on_disk(shutil.disk_usage, _word(path, "disk_usage"))
        return _Usage(Int(usage.total), Int(usage.used), Int(usage.free))
