"""`Glob`, the injected class that mirrors Python's `glob` module.

Built as `Math` is
(`doc/adr/0127-glob-is-an-injected-class-mirroring-the-glob-module.md`):
its functions are messages of the class, under `glob`'s names and with
`glob`'s parameters. `glob` and `iglob` read the disk as `Path` does (ADR
111): nothing confines them.
"""

import glob
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.list import List
from poop.types.object import Object
from poop.types.path_ import PurePath, answer
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types.boolean import Boolean
    from poop.types.bytes import Bytes
    from poop.types.none import NoneClass

    type Flag = Boolean | NoneClass | None

# Gradual on purpose: typeshed's `glob` takes a pattern and a `root_dir` of one
# `AnyStr`, and which one a POOP value holds is known only when it runs.
_glob: Any = glob


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _pattern(value: object, selector: str) -> str | bytes:
    """The raw `str` or `bytes` behind a pattern, or POOP's refusal.

    Python's `glob` slices its pattern, so a path is refused there with `'PosixPath'
    object is not subscriptable`; POOP refuses it first, and a path's `str()`
    is the pattern to write.
    """
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s pattern must be a str or a bytes, got {_kind(value)}"
    )


def _root(value: object, selector: str) -> object:
    """`root_dir` as `glob` takes it: absent, a `str`, a `bytes` or a path."""
    value = pathed(value)
    if _is_absent(value):
        return None
    if isinstance(value, PurePath):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s root_dir must be a str, a bytes or a path, got {_kind(value)}"
    )


def _seps(value: object) -> str | list[str] | None:
    """`translate`'s separators: absent, a `str`, or a collection of `str`."""
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    if isinstance(value, Iterable):
        seps = [_faithful(sep) for sep in value]
        if all(isinstance(sep, str) for sep in seps):
            return cast("list[str]", seps)
    raise mirrors.TypeError(
        "#translate's seps must be a str or a collection of str, got " + _kind(value)
    )


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    # `cannot use a string pattern on a bytes-like object` names nothing POOP
    # forbids, so only the class changes, to the mirror `except_` catches. A
    # failure on the disk is `Path`'s to word.
    try:
        return answer(fn, *args, **kwargs)
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None


def _text(native: str | bytes) -> Str | Bytes:
    return cast("Str | Bytes", to_poop(native))


def _found(natives: Iterable[str | bytes]) -> Iterator[Str | Bytes]:
    return (_text(native) for native in natives)


@final
class GlobIterator(_IteratorBase[Any], name="glob_iterator"):
    """What `iglob` answers: the matching names, one at a time."""

    __slots__ = ()


@final
class Glob(Object, name="Glob"):
    """Python's `glob`, as a class: `Glob.glob("*.txt")`.

    Every name in Python 3.15's `glob.__all__`.
    `tests/test_types/test_glob.py` holds the class to it, so a function a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Glob has no instances — send its functions to the class, "
            'as in Glob.glob("*.txt")'
        )

    @staticmethod
    def glob(
        pathname: Str,
        *,
        root_dir: object = None,
        dir_fd: object = None,
        recursive: Flag = None,
        include_hidden: Flag = None,
    ) -> List:
        natives = _answer(
            _glob.glob,
            _pattern(pathname, "glob"),
            root_dir=_root(root_dir, "glob"),
            dir_fd=an_int(dir_fd, "glob", "dir_fd", None),
            recursive=_unwrap_bool(recursive, False),
            include_hidden=_unwrap_bool(include_hidden, False),
        )
        return List(*_found(natives))

    @staticmethod
    def iglob(
        pathname: Str,
        *,
        root_dir: object = None,
        dir_fd: object = None,
        recursive: Flag = None,
        include_hidden: Flag = None,
    ) -> GlobIterator:
        natives = _answer(
            _glob.iglob,
            _pattern(pathname, "iglob"),
            root_dir=_root(root_dir, "iglob"),
            dir_fd=an_int(dir_fd, "iglob", "dir_fd", None),
            recursive=_unwrap_bool(recursive, False),
            include_hidden=_unwrap_bool(include_hidden, False),
        )
        return GlobIterator(_found(natives))

    @staticmethod
    def escape(pathname: Str | PurePath) -> Str | Bytes:
        # The one that takes a path: it reads `os.fspath` and slices nothing.
        path = pathed(pathname)
        if isinstance(path, PurePath):
            return Str(_glob.escape(str(path)))
        return _text(_glob.escape(_pattern(path, "escape")))

    @staticmethod
    def translate(
        pat: Str,
        *,
        recursive: Flag = None,
        include_hidden: Flag = None,
        seps: object = None,
    ) -> Str:
        # `translate` builds a `re` pattern from text: Python's refuses a
        # `bytes` with a sentence about `str` methods, so POOP refuses it first.
        raw = _faithful(pat)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                f"#translate's pattern must be a str, got {_kind(pat)}"
            )
        return Str(
            glob.translate(
                raw,
                recursive=_unwrap_bool(recursive, False),
                include_hidden=_unwrap_bool(include_hidden, False),
                seps=_seps(seps),
            )
        )
