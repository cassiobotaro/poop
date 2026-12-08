"""`Mimetypes`, the injected class that mirrors Python's `mimetypes` module.

Built as `Math` is
(`doc/adr/0213-mimetypes-is-an-injected-class-mirroring-the-mimetypes-module.md`):
its functions are messages of the class, under `mimetypes`'s names and with
`mimetypes`'s parameters, and work on the one table the module keeps. A file
name is a `str` or a `Path`; `init` and `read_mime_types` read the files they
are given, as Python's do (ADR 111).
"""

import mimetypes
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import a_collection
from poop.types._bridge import to_poop
from poop.types._message import article
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import a_segment
from poop.types.path_ import answer as on_disk
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    import pathlib

    from poop.types.dict import Dict
    from poop.types.none import NoneClass
    from poop.types.path_ import PurePath

    type Flag = Boolean | bool
    type Name = Str | PurePath


def _text(value: object, selector: str, role: str) -> str:
    raw = getattr(value, "_value", value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, got {article(type(value).__name__)}"
    )


def _flag(value: object, selector: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, Boolean):
        return bool(value)
    raise mirrors.TypeError(
        f"#{selector}'s strict must be a bool, got {article(type(value).__name__)}"
    )


def _name(value: object, selector: str) -> str | pathlib.PurePath:
    return a_segment(value, selector)


def _maybe(value: str | None) -> Str | NoneClass:
    return none if value is None else Str(value)


@final
class Mimetypes(Object, name="Mimetypes"):
    """Python's `mimetypes`, as a class: `Mimetypes.guess_type("a.html")`.

    Every function of Python 3.15's `mimetypes.__all__`. The `MimeTypes`
    class and the module's tables and flags are left out (ADR 213);
    `tests/test_types/test_mimetypes.py` holds the class to the rest, so a
    function a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Mimetypes has no instances — send its functions to the class, "
            'as in Mimetypes.guess_type("page.html")'
        )

    @staticmethod
    def guess_type(url: Name, strict: Flag = True) -> Tuple:
        kind, encoding = mimetypes.guess_type(
            _name(url, "guess_type"), _flag(strict, "guess_type")
        )
        return Tuple(_maybe(kind), _maybe(encoding))

    @staticmethod
    def guess_file_type(path: Name, *, strict: Flag = True) -> Tuple:
        kind, encoding = mimetypes.guess_file_type(
            _name(path, "guess_file_type"), strict=_flag(strict, "guess_file_type")
        )
        return Tuple(_maybe(kind), _maybe(encoding))

    @staticmethod
    def guess_all_extensions(type: Str, strict: Flag = True) -> List:  # noqa: A002 — mimetypes's own name
        return List(
            *(
                Str(ext)
                for ext in mimetypes.guess_all_extensions(
                    _text(type, "guess_all_extensions", "type"),
                    _flag(strict, "guess_all_extensions"),
                )
            )
        )

    @staticmethod
    def guess_extension(type: Str, strict: Flag = True) -> Str | NoneClass:  # noqa: A002 — mimetypes's own name
        return _maybe(
            mimetypes.guess_extension(
                _text(type, "guess_extension", "type"), _flag(strict, "guess_extension")
            )
        )

    @staticmethod
    def add_type(type: Str, ext: Str, strict: Flag = True) -> NoneClass:  # noqa: A002 — mimetypes's own name
        mimetypes.add_type(
            _text(type, "add_type", "type"),
            _text(ext, "add_type", "ext"),
            _flag(strict, "add_type"),
        )
        return none

    @staticmethod
    def init(files: object = None) -> NoneClass:
        names = (
            None
            if _is_absent(files)
            else [_name(f, "init") for f in a_collection(files, "init")]
        )
        on_disk(mimetypes.init, names)
        return none

    @staticmethod
    def read_mime_types(file: Name) -> Dict | NoneClass:
        table = on_disk(mimetypes.read_mime_types, _name(file, "read_mime_types"))
        return none if table is None else to_poop(table)
