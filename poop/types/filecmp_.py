"""`Filecmp`, the injected class that mirrors Python's `filecmp` module.

Built as `Shutil` is
(`doc/adr/0160-filecmp-is-an-injected-class-mirroring-the-filecmp-module.md`):
`cmp`, `cmpfiles` and `clear_cache` are messages of the class, `dircmp` is a
POOP type reached through it whose fields are attributes, and
`DEFAULT_IGNORES` is a `list`. A file or a directory is a `str` or a `Path`,
and the disk is reached with no sandbox (ADR 111).
"""

import filecmp
import pathlib
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_collection
from poop.types._hooked import begun, crossing, past, stands_for
from poop.types._live import Crossing, lent, live
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import Boolean, to_boolean
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import Path, a_file_name, a_segment
from poop.types.path_ import answer as on_disk
from poop.types.string import Str
from poop.types.tuple import Tuple
lazy from poop.types.dict import Dict

if TYPE_CHECKING:
    import os
    from collections.abc import Iterable

    from poop.types.none import NoneClass

    type Flag = Boolean | bool


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _names(value: object, selector: str, role: str) -> list[str] | None:
    """A `list` of `str`s, or `None` for `filecmp`'s own default."""
    if _is_absent(value):
        return None
    names = []
    for item in a_collection(value, selector):
        raw = _faithful(item)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                f"#{selector}'s {role} must hold strs, "
                f"got {article(type(item).__name__)}"
            )
        names.append(raw)
    return lent(value) if isinstance(value, List) else names


def _texts(natives: Iterable[str]) -> List:
    return List(*(Str(n) for n in natives))


def _side(native: str | os.PathLike[str]) -> Str | Path:
    """A side of a comparison, as the kind the program gave it."""
    return Str(native) if isinstance(native, str) else Path._of(pathlib.Path(native))


def _another(
    poop: Any,  # noqa: ANN401 — a comparison of the program's
    *given: Any,  # noqa: ANN401 — two directories' paths and two lists of names
    shallow: bool = True,
) -> object:
    """The comparison of a subdirectory, which Python makes of the same class."""
    if not given:
        # `copy`, which fills in what it makes.
        return object.__new__(type(poop._native))
    a, b, ignore, hide = given
    sides = (_side(a), _side(b), live(ignore), live(hide))
    return type(poop)(*sides, shallow=to_boolean(shallow))._native


# The two longer reports each make the plain one, of every directory.
_HOOKS = {"report": crossing("report")}


@final
class dircmp(Object, name="dircmp"):  # noqa: N801 — filecmp's own name
    """Two directories compared: `Filecmp.dircmp("a", "b")`.

    Its fields are attributes, computed on first read as Python's are;
    `report`, `report_partial_closure` and `report_full_closure` print.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: filecmp.dircmp[str]

    def __init__(
        self,
        a: object,
        b: object,
        ignore: object = None,
        hide: object = None,
        *,
        shallow: Flag = True,
    ) -> None:
        selector = "dircmp"
        on_disk(
            begun(self, filecmp.dircmp, _HOOKS, {"__new__": _another}),
            a_segment(a, selector),
            a_segment(b, selector),
            _names(ignore, selector, "ignore"),
            _names(hide, selector, "hide"),
            shallow=_flag(shallow, selector, "shallow"),
        )

    @classmethod
    def _of(cls, native: filecmp.dircmp[str]) -> dircmp:
        if (own := stands_for(native)) is not None:
            return own
        compared = object.__new__(cls)
        compared._native = native
        return compared

    def _list(self, name: str) -> List:
        return live(on_disk(getattr, self._native, name))

    @property
    def left(self) -> Str | Path:
        return _side(self._native.left)

    @property
    def right(self) -> Str | Path:
        return _side(self._native.right)

    @property
    def ignore(self) -> List:
        return live(self._native.ignore)

    @property
    def hide(self) -> List:
        return live(self._native.hide)

    @property
    def left_list(self) -> List:
        return self._list("left_list")

    @property
    def right_list(self) -> List:
        return self._list("right_list")

    @property
    def common(self) -> List:
        return self._list("common")

    @property
    def left_only(self) -> List:
        return self._list("left_only")

    @property
    def right_only(self) -> List:
        return self._list("right_only")

    @property
    def common_dirs(self) -> List:
        return self._list("common_dirs")

    @property
    def common_files(self) -> List:
        return self._list("common_files")

    @property
    def common_funny(self) -> List:
        return self._list("common_funny")

    @property
    def same_files(self) -> List:
        return self._list("same_files")

    @property
    def diff_files(self) -> List:
        return self._list("diff_files")

    @property
    def funny_files(self) -> List:
        return self._list("funny_files")

    @property
    def subdirs(self) -> Dict:
        return live(on_disk(getattr, self._native, "subdirs"), _SUBDIRS)

    def report(self) -> NoneClass:
        on_disk(past(self._native).report)
        return none

    def report_partial_closure(self) -> NoneClass:
        on_disk(past(self._native).report_partial_closure)
        return none

    def report_full_closure(self) -> NoneClass:
        on_disk(past(self._native).report_full_closure)
        return none

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native.left!s} {self._native.right!s}>"


# The comparisons of the subdirectories both sides have.
_SUBDIRS = Crossing(dircmp._of, lambda compared: compared._native)


@final
class Filecmp(Object, name="Filecmp"):
    """Python's `filecmp`, as a class: `Filecmp.cmp("a.txt", "b.txt")`.

    Every name in Python 3.15's `filecmp.__all__`.
    `tests/test_types/test_filecmp.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    DEFAULT_IGNORES = _texts(filecmp.DEFAULT_IGNORES)

    dircmp = dircmp

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Filecmp has no instances — send its functions to the class, "
            'as in Filecmp.cmp("a.txt", "b.txt")'
        )

    @staticmethod
    def cmp(f1: object, f2: object, shallow: Flag = True) -> Boolean:
        return to_boolean(
            on_disk(
                filecmp.cmp,
                a_file_name(f1, "cmp"),
                a_file_name(f2, "cmp"),
                _flag(shallow, "cmp", "shallow"),
            )
        )

    @staticmethod
    def cmpfiles(
        a: object,
        b: object,
        common: object,
        shallow: Flag = True,
    ) -> Tuple:
        names = _names(common, "cmpfiles", "common")
        if names is None:
            raise mirrors.TypeError(
                "#cmpfiles's common must be a collection of strs, got None"
            )
        match, mismatch, errors = on_disk(
            filecmp.cmpfiles,
            a_segment(a, "cmpfiles"),
            a_segment(b, "cmpfiles"),
            names,
            _flag(shallow, "cmpfiles", "shallow"),
        )
        return Tuple(_texts(match), _texts(mismatch), _texts(errors))

    @staticmethod
    def clear_cache() -> NoneClass:
        filecmp.clear_cache()
        return none
