"""`Fnmatch`, the injected class that mirrors Python's `fnmatch` module.

Built as `Math` is
(`doc/adr/0126-fnmatch-is-an-injected-class-mirroring-the-fnmatch-module.md`):
its functions are messages of the class, under `fnmatch`'s names and with
`fnmatch`'s parameters. Python's `str` has no `fnmatch`, so none of them is a
message of the text.
"""

import fnmatch
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_collection
from poop.types._bridge import to_poop
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types.boolean import to_boolean
from poop.types.list import List
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.bytes import Bytes

# Gradual on purpose: typeshed's `fnmatch` takes a name and a pattern of one
# `AnyStr`, and which one a POOP value holds is known only when it runs. A
# `str` name against a `bytes` pattern is refused by `fnmatch` itself.
_fnmatch: Any = fnmatch


def _text(value: object, selector: str, role: str) -> str | bytes:
    """The raw `str` or `bytes` behind a name or a pattern, or POOP's refusal.

    Left to `fnmatch`, an `int` would answer `expected str, bytes or
    os.PathLike object, not int` — a protocol POOP has no word for.
    """
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a bytes, "
        f"got {article(type(value).__name__)}"
    )


def _named(value: object, selector: str, role: str) -> str | bytes:
    """`_text`, where Python normalizes the case and so takes a path as well."""
    path = pathed(value)
    return str(path) if isinstance(path, PurePath) else _text(value, selector, role)


def _names(value: object, selector: str) -> list[str | bytes]:
    return [_text(name, selector, "names") for name in a_collection(value, selector)]


def _answer[R](fn: Callable[..., R], *args: object) -> R:
    # `cannot use a bytes pattern on a string-like object` names nothing POOP
    # forbids, so only the class changes, to the mirror `except_` catches.
    try:
        return fn(*args)
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None


def _matched(names: list[str | bytes]) -> List:
    return List(*(cast("Str | Bytes", to_poop(name)) for name in names))


@final
class Fnmatch(Object, name="Fnmatch"):
    """Python's `fnmatch`, as a class: `Fnmatch.fnmatch("poop.py", "*.py")`.

    Every name in Python 3.15's `fnmatch.__all__`.
    `tests/test_types/test_fnmatch.py` holds the class to it, so a function a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Fnmatch has no instances — send its functions to the class, "
            'as in Fnmatch.fnmatch("poop.py", "*.py")'
        )

    @staticmethod
    def fnmatch(name: Str, pat: Str) -> Boolean:
        return to_boolean(
            _answer(
                _fnmatch.fnmatch,
                _named(name, "fnmatch", "name"),
                _named(pat, "fnmatch", "pattern"),
            )
        )

    @staticmethod
    def fnmatchcase(name: Str, pat: Str) -> Boolean:
        return to_boolean(
            _answer(
                _fnmatch.fnmatchcase,
                _text(name, "fnmatchcase", "name"),
                _text(pat, "fnmatchcase", "pattern"),
            )
        )

    @staticmethod
    def filter(names: Object, pat: Str) -> List:
        return _matched(
            _answer(
                _fnmatch.filter,
                _names(names, "filter"),
                _named(pat, "filter", "pattern"),
            )
        )

    @staticmethod
    def filterfalse(names: Object, pat: Str) -> List:
        return _matched(
            _answer(
                _fnmatch.filterfalse,
                _names(names, "filterfalse"),
                _named(pat, "filterfalse", "pattern"),
            )
        )

    @staticmethod
    def translate(pat: Str) -> Str:
        # `translate` builds a `re` pattern, which is text: Python's refuses a
        # `bytes` with a sentence about decoding, so POOP refuses it first.
        raw = _faithful(pat)
        if isinstance(raw, str):
            return Str(fnmatch.translate(raw))
        raise mirrors.TypeError(
            f"#translate's pattern must be a str, got {article(type(pat).__name__)}"
        )
