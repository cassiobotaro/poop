"""`Uuid`, the injected class that mirrors Python's `uuid` module.

Built as `Re` is
(`doc/adr/0108-uuid-is-an-injected-class-mirroring-the-uuid-module.md`): its
constants are attributes and its functions are messages of the class, under
`uuid`'s names and with `uuid`'s parameters. What they answer is POOP's
`UUID`, which answers what Python's `uuid.UUID` answers, its attributes as
read-only attributes. `uuid1`, `uuid6` and `getnode` read the host's
hardware address, as Python's do.
"""

import uuid
from typing import TYPE_CHECKING, ClassVar, Never, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._hooked import hooked, past
from poop.types._message import article
from poop.types._ordered import _OrderedMixin
from poop.types._raw import BUFFERS, _faithful
from poop.types._taken import listed
from poop.types._unwrap import _is_absent
from poop.types._value_eq import _ValueEqMixin
from poop.types.bytes import Bytes
from poop.types.enum_ import Enum
from poop.types.exceptions import PoopExcMeta
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    import builtins
    from collections.abc import Callable

    from poop.types.byte_array import ByteArray
    from poop.types.memory_view import MemoryView
    from poop.types.none import NoneClass

    type Absent = NoneClass | None
    type Count = Int | int
    type Data = Bytes | ByteArray | MemoryView


_NATIVE_ERRORS: tuple[tuple[type[Exception], type[Exception]], ...] = (
    (TypeError, mirrors.TypeError),
    (ValueError, mirrors.ValueError),
)


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with a refusal of `uuid`'s raised as its mirror.

    `uuid`'s sentences name no construct POOP forbids (`badly formed
    hexadecimal UUID string`, `illegal version number`), so they pass
    through unchanged (ADR 38).
    """
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise
        for native, mirror in _NATIVE_ERRORS:
            if isinstance(exc, native):
                raise mirror(str(exc)) from None
        raise


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _text(value: object, selector: str, role: str) -> str:
    if isinstance(value, Str):
        return value._value
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _name(value: object, selector: str) -> str | bytes:
    # `uuid3` and `uuid5` hash a name given as text or as bytes, as Python's do.
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    if isinstance(raw, BUFFERS):
        return bytes(raw)
    raise mirrors.TypeError(
        f"#{selector}'s name must be a str or a bytes, got {_kind(value)}"
    )


def _sixteen(value: object, selector: str, role: str) -> bytes:
    raw = _faithful(value)
    if isinstance(raw, bytes | bytearray | memoryview):
        return bytes(raw)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bytes-like object, got {_kind(value)}"
    )


def _fields(value: object, selector: str) -> tuple[int, ...]:
    items = listed(value)
    if items is not None:
        return tuple(an_int(item, selector, "fields") for item in items)
    raise mirrors.TypeError(
        f"#{selector}'s fields must be a sequence of six ints, got {_kind(value)}"
    )


def _namespace(value: object, selector: str) -> uuid.UUID:
    if isinstance(value, UUID):
        return value._value
    raise mirrors.TypeError(
        f"#{selector}'s namespace must be a UUID, got {_kind(value)}"
    )


def _optional_int(value: object, selector: str, role: str) -> int | None:
    return an_int(value, selector, role, None)


class SafeUUID(Enum):
    """`uuid.SafeUUID`: whether the platform made a `uuid1` safely."""

    __slots__ = ()

    safe = Int(uuid.SafeUUID.safe.value)
    unsafe = Int(uuid.SafeUUID.unsafe.value)
    unknown = none


_SAFETY = {
    uuid.SafeUUID.safe: SafeUUID.safe,
    uuid.SafeUUID.unsafe: SafeUUID.unsafe,
    uuid.SafeUUID.unknown: SafeUUID.unknown,
}


# The text a program's class writes, which `urn` holds.
_HOOKS = {"__str__": str}


@final
class UUID(_OrderedMixin, _ValueEqMixin, Object, name="UUID"):
    """Python's `uuid.UUID`: `Uuid.UUID("12345678-1234-5678-1234-567812345678")`.

    Built with one of `hex`, `bytes`, `bytes_le`, `fields` or `int`, as
    Python's is. Its attributes are read-only attributes, as Python's are
    (`u.hex`, `u.version`, `u.bytes`), it prints as its canonical text, compares and orders by
    value, and `int(u)` is its 128-bit integer.
    """

    __slots__ = (
        "__weakref__",
        "_value",
    )

    _value: uuid.UUID
    _eq_attr: ClassVar[str] = "_value"
    _eq_group: ClassVar[str | None] = "UUID"
    _order_group: ClassVar[str | None] = "UUID"

    def __init__(  # noqa: PLR0913, PLR0917 — uuid.UUID's own parameters
        self,
        hex: Str | Absent = None,  # noqa: A002 — uuid.UUID's own name
        bytes: Data | Absent = None,  # noqa: A002 — uuid.UUID's own name
        bytes_le: Data | Absent = None,
        fields: Tuple | Absent = None,
        int: Count | Absent = None,  # noqa: A002 — uuid.UUID's own name
        version: Count | Absent = None,
    ) -> None:
        self._value = _answer(
            hooked(uuid.UUID, self, _HOOKS),
            None if _is_absent(hex) else _text(hex, "UUID", "hex"),
            None if _is_absent(bytes) else _sixteen(bytes, "UUID", "bytes"),
            None if _is_absent(bytes_le) else _sixteen(bytes_le, "UUID", "bytes_le"),
            None if _is_absent(fields) else _fields(fields, "UUID"),
            _optional_int(int, "UUID", "int"),
            _optional_int(version, "UUID", "version"),
        )

    @classmethod
    def _of(cls, native: uuid.UUID) -> UUID:
        made = object.__new__(cls)
        made._value = native
        return made

    @property
    def bytes(self) -> Bytes:
        return Bytes(self._value.bytes)

    @property
    def bytes_le(self) -> Bytes:
        return Bytes(self._value.bytes_le)

    @property
    def fields(self) -> Tuple:
        return Tuple(*(Int(f) for f in self._value.fields))

    @property
    def hex(self) -> Str:
        return Str(self._value.hex)

    @property
    def int(self) -> Int:
        return Int(self._value.int)

    @property
    def urn(self) -> Str:
        return Str(self._value.urn)

    @property
    def version(self) -> Int | NoneClass:
        version = self._value.version
        return none if version is None else Int(version)

    @property
    def variant(self) -> Str:
        return Str(self._value.variant)

    @property
    def time_low(self) -> Int:
        return Int(self._value.time_low)

    @property
    def time_mid(self) -> Int:
        return Int(self._value.time_mid)

    @property
    def time_hi_version(self) -> Int:
        return Int(self._value.time_hi_version)

    @property
    def clock_seq_hi_variant(self) -> Int:
        return Int(self._value.clock_seq_hi_variant)

    @property
    def clock_seq_low(self) -> Int:
        return Int(self._value.clock_seq_low)

    @property
    def node(self) -> Int:
        return Int(self._value.node)

    @property
    def time(self) -> Int:
        return Int(self._value.time)

    @property
    def clock_seq(self) -> Int:
        return Int(self._value.clock_seq)

    @property
    def is_safe(self) -> SafeUUID:
        return _SAFETY[self._value.is_safe]

    # `int` names the message above inside this class body.
    def __hash__(self) -> builtins.int:
        return hash(self._value)

    def __int__(self) -> builtins.int:
        return self._value.int

    def __str__(self) -> str:
        return past(self._value).__str__()

    def __repr__(self) -> str:
        return f"{type(self).__name__}({str(self)!r})"


@final
class Uuid(Object, name="Uuid"):
    """Python's `uuid`, as a class: `Uuid.uuid4()`, `Uuid.NAMESPACE_DNS`.

    Every documented name of Python 3.15's `uuid`; `uuid1`, `uuid6` and
    `getnode` read the host's hardware address, as Python's do. `tests/test_types/test_uuid.py` holds the class to
    `dir(uuid)`, so a name a later Python adds fails the suite instead of
    going unmirrored.
    """

    __slots__ = ()

    UUID = UUID
    SafeUUID = SafeUUID

    NAMESPACE_DNS = UUID._of(uuid.NAMESPACE_DNS)
    NAMESPACE_URL = UUID._of(uuid.NAMESPACE_URL)
    NAMESPACE_OID = UUID._of(uuid.NAMESPACE_OID)
    NAMESPACE_X500 = UUID._of(uuid.NAMESPACE_X500)
    NIL = UUID._of(uuid.NIL)
    MAX = UUID._of(uuid.MAX)

    RESERVED_NCS = Str(uuid.RESERVED_NCS)
    RFC_4122 = Str(uuid.RFC_4122)
    RESERVED_MICROSOFT = Str(uuid.RESERVED_MICROSOFT)
    RESERVED_FUTURE = Str(uuid.RESERVED_FUTURE)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Uuid has no instances — send its functions to the class, "
            "as in Uuid.uuid4()"
        )

    @staticmethod
    def getnode() -> Int:
        return Int(uuid.getnode())

    @staticmethod
    def uuid1(node: Count | Absent = None, clock_seq: Count | Absent = None) -> UUID:
        return UUID._of(
            _answer(
                uuid.uuid1,
                _optional_int(node, "uuid1", "node"),
                _optional_int(clock_seq, "uuid1", "clock_seq"),
            )
        )

    @staticmethod
    def uuid3(namespace: UUID, name: Str | Bytes) -> UUID:
        return UUID._of(
            uuid.uuid3(_namespace(namespace, "uuid3"), _name(name, "uuid3"))
        )

    @staticmethod
    def uuid4() -> UUID:
        return UUID._of(uuid.uuid4())

    @staticmethod
    def uuid5(namespace: UUID, name: Str | Bytes) -> UUID:
        return UUID._of(
            uuid.uuid5(_namespace(namespace, "uuid5"), _name(name, "uuid5"))
        )

    @staticmethod
    def uuid6(node: Count | Absent = None, clock_seq: Count | Absent = None) -> UUID:
        return UUID._of(
            _answer(
                uuid.uuid6,
                _optional_int(node, "uuid6", "node"),
                _optional_int(clock_seq, "uuid6", "clock_seq"),
            )
        )

    @staticmethod
    def uuid7() -> UUID:
        return UUID._of(uuid.uuid7())

    @staticmethod
    def uuid8(
        a: Count | Absent = None, b: Count | Absent = None, c: Count | Absent = None
    ) -> UUID:
        return UUID._of(
            _answer(
                uuid.uuid8,
                _optional_int(a, "uuid8", "a"),
                _optional_int(b, "uuid8", "b"),
                _optional_int(c, "uuid8", "c"),
            )
        )
