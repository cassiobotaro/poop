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
from typing import TYPE_CHECKING, Any, Self, cast, final
from weakref import WeakKeyDictionary, WeakValueDictionary

from poop.types import mirrors
from poop.types._argument import a_collection
from poop.types._filelike import filelike
from poop.types._hooked import crossing, hooked
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._taken import walked
from poop.types._unwrap import _is_absent
from poop.types._value_first import passes_up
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


# What Python's `datetime` asks of a zone.
_ASKED = {name: crossing(name) for name in ("utcoffset", "dst", "tzname", "fromutc")}

# The zones a class of the program's has built, by key, as Python keeps them.
_ZONES: WeakKeyDictionary[type, WeakValueDictionary[str, ZoneInfo]] = (
    WeakKeyDictionary()
)


def _programs(cls: type) -> bool:
    return cls.__module__ == "__main__"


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

    _found_again = True

    def __new__(cls, key: object = MISSING, *more: object, **named: object) -> Self:
        # Python answers the zone it already built for this key, so two
        # `ZoneInfo("UTC")` are the same zone. A class of the program's has
        # zones of its own.
        if key is not MISSING and not more and not named:
            name = _key(key, "ZoneInfo")
            if not _programs(cls):
                return cls._of(_found(zoneinfo.ZoneInfo, name))
            zones = _ZONES.setdefault(cls, WeakValueDictionary())
            if (zone := zones.get(name)) is None:
                zone = zones.setdefault(name, cls._made("no_cache", name))
            return cast("Self", zone)
        made = object.__new__(cls)
        if _programs(cls) and not passes_up(cls):
            ZoneInfo.__init__(made, *(() if key is MISSING else (key,)), *more, **named)  # ty: ignore[invalid-argument-type] — refused by its signature
        return made

    def __init__(self, key: Str) -> None:
        # Filled already, but for an `__init__` of the program's that takes
        # more than the key and passes the key up.
        if not hasattr(self, "_value"):
            self._value = _found(self._kind(), _key(key, "ZoneInfo"))

    def _kind(self) -> type[zoneinfo.ZoneInfo]:
        """The native class, asking `self` for what its own class overrides."""
        return hooked(zoneinfo.ZoneInfo, self, _ASKED)

    def _asking(self) -> zoneinfo.ZoneInfo:
        # Made to ask already, and its state is not what its class takes.
        return self._value

    @classmethod
    def _made(cls, how: str, *args: object, **kwargs: object) -> Self:
        """The zone Python's class message `how` answers for `cls`."""
        if not _programs(cls):
            return cls._of(_found(getattr(zoneinfo.ZoneInfo, how), *args, **kwargs))
        made = object.__new__(cls)
        made._value = _found(getattr(made._kind(), how), *args, **kwargs)
        return made

    # Unchanging, so a copy is the zone itself, as Python's is.

    def __copy__(self) -> Self:
        return self

    def __deepcopy__(self, memo: dict[int, Any]) -> Self:
        return self

    @property
    def key(self) -> Str | NoneClass:
        key = self._value.key
        return none if key is None else Str(key)

    def __str__(self) -> str:
        # `str` is the key, or the `repr` of a zone read from a file with none.
        return str(self._value) if self._value.key is not None else repr(self)

    @classmethod
    def no_cache(cls, key: Str) -> Self:
        return cls._made("no_cache", _key(key, "no_cache"))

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
        return cls._made("from_file", native, key=name)

    @classmethod
    def clear_cache(cls, *, only_keys: Any = None) -> NoneClass:  # noqa: ANN401 — any collection of keys
        if _is_absent(only_keys):
            if _programs(cls):
                _ZONES.pop(cls, None)
            else:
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
        if _programs(cls):
            for key in keys:
                _ZONES.get(cls, {}).pop(key, None)
        else:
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
