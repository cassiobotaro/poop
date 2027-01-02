"""`Plistlib`, the injected class that mirrors Python's `plistlib` module.

Built as `Json` is
(`doc/adr/0163-plistlib-is-an-injected-class-mirroring-the-plistlib-module.md`):
`load`, `loads`, `dump` and `dumps` are messages of the class, and a property
list crosses as POOP's own values, a `Dict`, a `list`, a `str`, an `int`, a
`float`, a `bool`, a `bytes` and a `DateTime`. `UID`, the two formats and
`InvalidFileException` are attributes. A file is a `File` opened as bytes.
"""

import plistlib
import re
from typing import TYPE_CHECKING, Any, ClassVar, Never, final

from poop.types import mirrors
from poop.types._argument import an_int, bytes_like
from poop.types._bridge import to_poop, to_python
from poop.types._filelike import filelike
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unwrap import _is_absent, as_flag
from poop.types._value_eq import _ValueEqMixin
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.dict import Dict
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.memory_view import MemoryView
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import _mirrored
from poop.types.tuple import Tuple
lazy from poop.types.boolean import Boolean

if TYPE_CHECKING:
    import io
    from collections.abc import Callable

    from poop.types.none import NoneClass

    type Flag = Boolean | bool


_CLASS = re.compile(r"<class '(?:[\w.]+\.)?(\w+)'>")

InvalidFileException = module_mirror(plistlib.InvalidFileException, "ValueError")


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — plistlib answers many kinds
    """`fn`'s answer, with a failure raised as its mirror.

    `plistlib`'s sentences name the file or the value, never a call
    (`Invalid file`), so they pass through, with a native class named as a
    program spells it. A failure of the file is worded as `Path`'s are.
    """
    try:
        return fn(*args, **kwargs)
    except plistlib.InvalidFileException as exc:
        reraise_programs_own(exc)
        raise InvalidFileException(str(exc)) from None
    except TypeError as exc:
        # `unsupported type: <class 'set'>` names a native class as Python
        # prints it; the class's own name is the one a program spells.
        reraise_programs_own(exc)
        raise mirrors.TypeError(_CLASS.sub(r"\1", str(exc))) from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None
    except OSError as exc:
        reraise_programs_own(exc)
        raise _mirrored(exc) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _native(
    value: object, made: dict[int, tuple[object, object]] | None = None
) -> object:
    """`value` as the Python value `plistlib` writes.

    A binary one writes a list once, however many times it is held, so each is
    `made` once; one that holds itself is found there too. It is kept beside
    its native, so an `id` names no other meanwhile.
    """
    made = {} if made is None else made
    if isinstance(value, UID):
        return value._native
    if (held := made.get(id(value))) is not None:
        return held[1]
    if isinstance(value, (List, Tuple)):
        items: list[object] = []
        made[id(value)] = (value, items)
        items.extend(_native(item, made) for item in value)
        return items
    if isinstance(value, Dict):
        mapping: dict[object, object] = {}
        made[id(value)] = (value, mapping)
        for key, item in value._data.items():
            mapping[to_python(key)] = _native(item, made)
        return mapping
    return to_python(value)


def _poop(value: object, made: dict[int, Any] | None = None) -> Any:  # noqa: ANN401 — a property list holds many kinds
    """What `plistlib` read, as POOP's values, each list and dict `made` once."""
    made = {} if made is None else made
    if (poop := made.get(id(value))) is not None:
        return poop
    if isinstance(value, plistlib.UID):
        return UID._of(value)
    if isinstance(value, list):
        made[id(value)] = items = List()
        for item in value:
            items.append(_poop(item, made))
        return items
    if isinstance(value, dict):
        made[id(value)] = mapping = Dict()
        for key, item in value.items():
            mapping.at_put(to_poop(key), _poop(item, made))
        return mapping
    return to_poop(value)


def _format(
    value: object, selector: str, *, optional: bool
) -> plistlib.PlistFormat | None:
    if optional and _is_absent(value):
        return None
    if isinstance(value, PlistFormat):
        return value._native
    raise mirrors.TypeError(
        f"#{selector}'s fmt must be Plistlib.FMT_XML or Plistlib.FMT_BINARY, "
        f"got {article(type(value).__name__)}"
    )


def _data(value: object, selector: str) -> bytes | str:
    if isinstance(value, (Bytes, ByteArray, MemoryView)):
        return bytes(bytes_like(value, selector))
    raw = to_python(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects bytes or a str, got {article(type(value).__name__)}"
    )


def _binary(value: object, selector: str) -> io.IOBase:
    if isinstance(value, File) and value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        f"#{selector}'s fp must be a file opened as bytes, "
        f"got {article(type(value).__name__)}"
    )


@final
class PlistFormat(Object, name="PlistFormat"):
    """One of the two formats a property list is written in."""

    __slots__ = ("_native",)

    _native: plistlib.PlistFormat

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "PlistFormat has no constructor — its two formats are "
            "Plistlib.FMT_XML and Plistlib.FMT_BINARY"
        )

    @classmethod
    def _of(cls, native: plistlib.PlistFormat) -> PlistFormat:
        fmt = object.__new__(cls)
        fmt._native = native
        return fmt

    @property
    def value(self) -> Int:
        return Int(self._native.value)

    def __str__(self) -> str:
        return str(self._native)


@final
class UID(_ValueEqMixin, Object, name="UID"):
    """A keyed archive's reference, as `plistlib.UID` is: `Plistlib.UID(1)`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: plistlib.UID
    _eq_attr: ClassVar[str] = "_native"
    _eq_group: ClassVar[str | None] = "UID"
    # `int(uid)` and `float(uid)` ask its `__index__`, as they do in Python.
    _converts: ClassVar[bool] = True

    def __init__(self, data: Int | int) -> None:
        try:
            self._native = plistlib.UID(an_int(data, "UID", "data"))
        except (ValueError, OverflowError) as exc:
            reraise_programs_own(exc)
            raise mirrors.ValueError(str(exc)) from None

    @classmethod
    def _of(cls, native: plistlib.UID) -> UID:
        uid = object.__new__(cls)
        uid._native = native
        return uid

    @property
    def data(self) -> Int:
        return Int(self._native.data)

    def __hash__(self) -> int:
        return hash(self._native)

    def __index__(self) -> int:
        return self._native.data

    def __str__(self) -> str:
        return f"{type(self).__name__}({self._native.data})"


_XML = PlistFormat._of(plistlib.FMT_XML)
_BINARY = PlistFormat._of(plistlib.FMT_BINARY)


@final
class Plistlib(Object, name="Plistlib"):
    """Python's `plistlib`, as a class: `Plistlib.loads(data)`.

    Every name in Python 3.15's `plistlib.__all__`.
    `tests/test_types/test_plistlib.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    FMT_XML = _XML
    FMT_BINARY = _BINARY

    InvalidFileException = InvalidFileException
    UID = UID

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Plistlib has no instances — send its functions to the class, "
            "as in Plistlib.loads(data)"
        )

    @staticmethod
    def loads(
        value: object, *, fmt: object = None, aware_datetime: Flag = False
    ) -> object:
        return _poop(
            _answer(
                plistlib.loads,
                _data(value, "loads"),
                fmt=_format(fmt, "loads", optional=True),
                aware_datetime=_flag(aware_datetime, "loads", "aware_datetime"),
            )
        )

    @staticmethod
    def load(fp: object, *, fmt: object = None, aware_datetime: Flag = False) -> object:
        return _poop(
            _answer(
                plistlib.load,
                _binary(fp, "load"),
                fmt=_format(fmt, "load", optional=True),
                aware_datetime=_flag(aware_datetime, "load", "aware_datetime"),
            )
        )

    @staticmethod
    def dumps(
        value: object,
        *,
        fmt: object = _XML,
        sort_keys: Flag = True,
        skipkeys: Flag = False,
        aware_datetime: Flag = False,
    ) -> Bytes:
        return Bytes(
            _answer(
                plistlib.dumps,
                _native(value),
                fmt=_format(fmt, "dumps", optional=False),
                sort_keys=_flag(sort_keys, "dumps", "sort_keys"),
                skipkeys=_flag(skipkeys, "dumps", "skipkeys"),
                aware_datetime=_flag(aware_datetime, "dumps", "aware_datetime"),
            )
        )

    @staticmethod
    def dump(  # noqa: PLR0913 — plistlib's own parameters
        value: object,
        fp: object,
        *,
        fmt: object = _XML,
        sort_keys: Flag = True,
        skipkeys: Flag = False,
        aware_datetime: Flag = False,
    ) -> NoneClass:
        _answer(
            plistlib.dump,
            _native(value),
            _binary(fp, "dump"),
            fmt=_format(fmt, "dump", optional=False),
            sort_keys=_flag(sort_keys, "dump", "sort_keys"),
            skipkeys=_flag(skipkeys, "dump", "skipkeys"),
            aware_datetime=_flag(aware_datetime, "dump", "aware_datetime"),
        )
        return none
