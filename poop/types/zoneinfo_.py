"""`ZoneInfo`: Python's `zoneinfo`, a named zone from the tz database.

A `ZoneInfo` is a `tzinfo` as `TimeZone` is, so `DateTime.now(ZoneInfo(
"America/Sao_Paulo"))` follows the zone's daylight saving rules where a
`TimeZone` holds one fixed offset
(`doc/adr/0131-zoneinfo-is-the-zoneinfo-type-and-carries-the-zoneinfo-module.md`).
The name is the type and holds what Python keeps beside it in the module, as
`Decimal` does: `ZoneInfo.available_timezones()`, `ZoneInfo.reset_tzpath()`,
`ZoneInfo.TZPATH`, `ZoneInfo.ZoneInfoNotFoundError` and
`ZoneInfo.InvalidTZPathWarning`.
"""

import zoneinfo
from typing import TYPE_CHECKING, Any, Self, final

from poop.types import mirrors
from poop.types._argument import a_collection
from poop.types._filelike import filelike
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._taken import walked
from poop.types._unwrap import _is_absent
from poop.types.datetime_ import _answer, _text, _Zone
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.set import Set
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass


ZoneInfoNotFoundError = module_mirror(zoneinfo.ZoneInfoNotFoundError, "KeyError")
InvalidTZPathWarning = module_mirror(zoneinfo.InvalidTZPathWarning, "RuntimeWarning")


def _found[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with a key the tz database lacks raised as the mirror."""
    try:
        return _answer(fn, *args, **kwargs)
    except zoneinfo.ZoneInfoNotFoundError as exc:
        reraise_programs_own(exc)
        raise ZoneInfoNotFoundError(*exc.args) from None


def _key(value: object, selector: str) -> str:
    return _text(value, selector, "key")


def _directory(value: object) -> str:
    """One entry of `reset_tzpath`'s `to`: a `str` or a `Path`."""
    value = pathed(value)
    if isinstance(value, PurePath):
        return str(value._native)
    return _text(value, "reset_tzpath", "to's entries")


def _tzpath() -> Tuple:
    return Tuple(*(Str(path) for path in zoneinfo.TZPATH))


@final
class ZoneInfo(_Zone, Object, name="ZoneInfo"):
    """Python's `zoneinfo.ZoneInfo`: `ZoneInfo("America/Sao_Paulo")`."""

    __slots__ = (
        "__weakref__",
        "_value",
    )

    _native = zoneinfo.ZoneInfo

    TZPATH: Tuple
    ZoneInfoNotFoundError = ZoneInfoNotFoundError
    InvalidTZPathWarning = InvalidTZPathWarning

    def __init__(self, key: Str) -> None:
        # Python answers the zone it already built for this key, so two
        # `ZoneInfo("UTC")` are the same zone and compare equal.
        self._value = _found(zoneinfo.ZoneInfo, _key(key, "ZoneInfo"))
        self._held()

    @property
    def key(self) -> Str | NoneClass:
        key = self._value.key
        return none if key is None else Str(key)

    def __str__(self) -> str:
        # `str` is the key, or the `repr` of a zone read from a file with none.
        return str(self._value) if self._value.key is not None else repr(self)

    @classmethod
    def no_cache(cls, key: Str) -> Self:
        return cls._of(_found(zoneinfo.ZoneInfo.no_cache, _key(key, "no_cache")))

    @classmethod
    def from_file(cls, file_obj: File, /, key: Str | NoneClass | None = None) -> Self:
        native: Any = filelike(file_obj, "read")
        if isinstance(file_obj, File) and file_obj._binary:
            native = file_obj._file
        if native is None:
            raise mirrors.TypeError(
                "#from_file's file_obj must be a file opened as bytes, "
                f'as in Path("UTC").open("rb"), got {_describe(file_obj)}'
            )
        name = None if _is_absent(key) else _key(key, "from_file")
        return cls._of(_answer(zoneinfo.ZoneInfo.from_file, native, key=name))

    @classmethod
    def clear_cache(cls, *, only_keys: Any = None) -> NoneClass:  # noqa: ANN401 — any collection of keys
        if _is_absent(only_keys):
            zoneinfo.ZoneInfo.clear_cache()
            return none
        if isinstance(only_keys, Str):
            # Python walks a str as its characters, keys of one letter each.
            raise mirrors.TypeError(
                "#clear_cache's only_keys must be a collection of keys, got a str"
            )
        keys = [
            _key(key, "clear_cache") for key in a_collection(only_keys, "clear_cache")
        ]
        zoneinfo.ZoneInfo.clear_cache(only_keys=keys)
        return none

    # `zoneinfo`'s module functions, class-side as `Decimal.getcontext()` is.

    @staticmethod
    def available_timezones() -> Set:
        return Set(*(Str(key) for key in zoneinfo.available_timezones()))

    @staticmethod
    def reset_tzpath(to: Any = None) -> NoneClass:  # noqa: ANN401 — any sequence of directories
        if _is_absent(to):
            _answer(zoneinfo.reset_tzpath)
        else:
            if walked(to) is None:
                raise mirrors.TypeError(
                    "#reset_tzpath's to must be a list or a tuple of directories, "
                    f"got {_describe(to)}"
                )
            _answer(zoneinfo.reset_tzpath, [_directory(entry) for entry in to])
        # `zoneinfo.TZPATH` is rebound by `reset_tzpath`, and so is this one.
        type.__setattr__(ZoneInfo, "TZPATH", _tzpath())
        return none


def _describe(value: object) -> str:
    if isinstance(value, File):
        return "a file opened as text"
    return article(type(value).__name__)


type.__setattr__(ZoneInfo, "TZPATH", _tzpath())
