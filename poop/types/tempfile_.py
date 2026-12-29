"""`Tempfile`, the injected class that mirrors Python's `tempfile` module.

Built as `Gzip` is
(`doc/adr/0153-tempfile-is-an-injected-class-mirroring-the-tempfile-module.md`):
its functions are messages of the class, under `tempfile`'s names and with
`tempfile`'s parameters. A temporary file is the `File` that `Path.open`
answers, and a temporary directory a `TemporaryDirectory` that `With` cleans
up. The disk is reached with no sandbox, as `Path` reaches it (ADR 111).
"""

import tempfile
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._bridge import to_poop
from poop.types._hooked import begun, crossing, past
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._unwrap import _is_absent, as_flag
from poop.types.bytes import Bytes
from poop.types.file import File
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.path_ import answer as on_disk
from poop.types.string import Str
from poop.types.tuple import Tuple
lazy from poop.types.boolean import Boolean

if TYPE_CHECKING:
    import pathlib

    from poop.types.none import NoneClass

    type Text = Str | NoneClass | None
    type Flag = Boolean | bool


def _text(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else a_text(value, selector, role, "")


def _dir(value: object, selector: str) -> str | pathlib.PurePath | None:
    value = pathed(value)
    if _is_absent(value):
        return None
    if isinstance(value, PurePath):
        return value._native
    raw = getattr(value, "_value", value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s dir must be a str or a path, got {article(type(value).__name__)}"
    )


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _place(
    selector: str, suffix: object, prefix: object, directory: object
) -> dict[str, Any]:
    return {
        "suffix": _text(suffix, selector, "suffix"),
        "prefix": _text(prefix, selector, "prefix"),
        "dir": _dir(directory, selector),
    }


def _opened(  # noqa: PLR0913, PLR0917 — open's own parameters
    selector: str,
    mode: object,
    buffering: object,
    encoding: object,
    newline: object,
    errors: object,
) -> tuple[str, dict[str, Any]]:
    raw_mode = a_text(mode, selector, "mode", "w+b")
    return raw_mode, {
        "mode": raw_mode,
        "buffering": an_int(buffering, selector, "buffering"),
        "encoding": _text(encoding, selector, "encoding"),
        "newline": _text(newline, selector, "newline"),
        "errors": _text(errors, selector, "errors"),
    }


# Leaving `With` cleans up.
_HOOKS = {"cleanup": crossing("cleanup")}


@final
class TemporaryDirectory(Object, name="TemporaryDirectory"):
    """A directory removed with all it holds: `Tempfile.TemporaryDirectory()`.

    `With` hands its body the directory's name, as Python's `with` binds it,
    and removes the directory when the body ends.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: tempfile.TemporaryDirectory[Any]

    def __init__(
        self,
        suffix: Text = None,
        prefix: Text = None,
        dir: Text | PurePath = None,  # noqa: A002 — tempfile's own name
        ignore_cleanup_errors: Flag = False,
        *,
        delete: Flag = True,
    ) -> None:
        selector = "TemporaryDirectory"
        on_disk(
            begun(self, tempfile.TemporaryDirectory, _HOOKS),
            **_place(selector, suffix, prefix, dir),
            ignore_cleanup_errors=_flag(
                ignore_cleanup_errors, selector, "ignore_cleanup_errors"
            ),
            delete=_flag(delete, selector, "delete"),
        )

    @property
    def name(self) -> Str:
        return Str(self._native.name)

    def cleanup(self) -> NoneClass:
        on_disk(past(self._native).cleanup)
        return none

    def __enter__(self) -> Str:
        return self.name

    def __exit__(self, *_exc: object) -> None:
        on_disk(self._native.__exit__, None, None, None)

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native.name!r}>"


class SpooledFile(File, name="SpooledTemporaryFile"):
    """A temporary file kept in memory until it grows, or is told to move."""

    __slots__ = ()

    @property
    def name(self) -> Any:  # noqa: ANN401 — none while the file is in memory
        native = cast("Any", self._file).name
        return none if native is None else to_poop(native)

    def rollover(self) -> NoneClass:
        """Moves what is in memory to a file on the disk."""
        on_disk(cast("Any", self._file).rollover)
        return none


@final
class Tempfile(Object, name="Tempfile"):
    """Python's `tempfile`, as a class: `Tempfile.TemporaryFile()`.

    Every name in Python 3.15's `tempfile.__all__` but `tempdir`, the
    module's setting that `gettempdir` reads (ADR 153). `tests/test_types/
    test_tempfile.py` holds the class to the rest, so a name a later Python
    adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    TMP_MAX = Int(tempfile.TMP_MAX)

    TemporaryDirectory = TemporaryDirectory

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Tempfile has no instances — send its functions to the class, "
            "as in Tempfile.TemporaryFile()"
        )

    @staticmethod
    def TemporaryFile(  # noqa: PLR0913, PLR0917 — tempfile's own name and parameters
        mode: Text = None,
        buffering: Int | int = -1,
        encoding: Text = None,
        newline: Text = None,
        suffix: Text = None,
        prefix: Text = None,
        dir: Text | PurePath = None,  # noqa: A002 — tempfile's own name
        *,
        errors: Text = None,
    ) -> File:
        selector = "TemporaryFile"
        raw_mode, opened = _opened(selector, mode, buffering, encoding, newline, errors)
        native = on_disk(
            tempfile.TemporaryFile, **opened, **_place(selector, suffix, prefix, dir)
        )
        return File._of(native, binary="b" in raw_mode)

    @staticmethod
    def NamedTemporaryFile(  # noqa: PLR0913, PLR0917 — tempfile's own name and parameters
        mode: Text = None,
        buffering: Int | int = -1,
        encoding: Text = None,
        newline: Text = None,
        suffix: Text = None,
        prefix: Text = None,
        dir: Text | PurePath = None,  # noqa: A002 — tempfile's own name
        delete: Flag = True,
        *,
        errors: Text = None,
        delete_on_close: Flag = True,
    ) -> File:
        selector = "NamedTemporaryFile"
        raw_mode, opened = _opened(selector, mode, buffering, encoding, newline, errors)
        native = on_disk(
            tempfile.NamedTemporaryFile,
            **opened,
            **_place(selector, suffix, prefix, dir),
            delete=_flag(delete, selector, "delete"),
            delete_on_close=_flag(delete_on_close, selector, "delete_on_close"),
        )
        return File._of(native, binary="b" in raw_mode)

    @staticmethod
    def SpooledTemporaryFile(  # noqa: PLR0913, PLR0917 — tempfile's own name and parameters
        max_size: Int | int = 0,
        mode: Text = None,
        buffering: Int | int = -1,
        encoding: Text = None,
        newline: Text = None,
        suffix: Text = None,
        prefix: Text = None,
        dir: Text | PurePath = None,  # noqa: A002 — tempfile's own name
        *,
        errors: Text = None,
    ) -> File:
        selector = "SpooledTemporaryFile"
        raw_mode, opened = _opened(selector, mode, buffering, encoding, newline, errors)
        native = on_disk(
            tempfile.SpooledTemporaryFile,
            an_int(max_size, selector, "max_size"),
            **opened,
            **_place(selector, suffix, prefix, dir),
        )
        return SpooledFile._of(native, binary="b" in raw_mode)

    @staticmethod
    def mkstemp(
        suffix: Text = None,
        prefix: Text = None,
        dir: Text | PurePath = None,  # noqa: A002 — tempfile's own name
        text: Flag = False,
    ) -> Tuple:
        """The open descriptor and the path of a new file, as Python's answers them.

        The descriptor is an `int`, the file open for reading and writing
        until it is closed, as in Python
        (`doc/adr/0218-tempfile-mkstemp-answers-a-descriptor-and-a-path.md`).
        """
        descriptor, path = on_disk(
            tempfile.mkstemp,
            **_place("mkstemp", suffix, prefix, dir),
            text=_flag(text, "mkstemp", "text"),
        )
        return Tuple(Int(descriptor), Str(path))

    @staticmethod
    def mkdtemp(
        suffix: Text = None,
        prefix: Text = None,
        dir: Text | PurePath = None,  # noqa: A002 — tempfile's own name
    ) -> Str:
        return Str(on_disk(tempfile.mkdtemp, **_place("mkdtemp", suffix, prefix, dir)))

    @staticmethod
    def mktemp(
        suffix: Str | str = "",
        prefix: Str | str = "tmp",
        dir: Text | PurePath = None,  # noqa: A002 — tempfile's own name
    ) -> Str:
        return Str(
            # Python's own, deprecated as it is; `NamedTemporaryFile` is the
            # safe spelling, and the docs say so.
            tempfile.mktemp(  # noqa: S306  # ty: ignore[deprecated]
                a_text(suffix, "mktemp", "suffix", ""),
                a_text(prefix, "mktemp", "prefix", "tmp"),
                _dir(dir, "mktemp"),
            )
        )

    @staticmethod
    def gettempdir() -> Str:
        return Str(on_disk(tempfile.gettempdir))

    @staticmethod
    def gettempdirb() -> Bytes:
        return Bytes(on_disk(tempfile.gettempdirb))

    @staticmethod
    def gettempprefix() -> Str:
        return Str(tempfile.gettempprefix())

    @staticmethod
    def gettempprefixb() -> Bytes:
        return Bytes(tempfile.gettempprefixb())
