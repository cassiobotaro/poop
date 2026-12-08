"""Assignable fields of a mirrored record, such as a `ZipInfo` or a `TarInfo`.

ADR 115: a Python attribute is an attribute, assignable where Python assigns
it. An archive's member record is built and then filled in, `info.size = 5`
before `addfile`, so its fields are read and assigned on the native it wraps,
each checked for its kind as the constructor checks its arguments.
"""

from typing import TYPE_CHECKING, Any

from poop.types._argument import a_collection, a_number, a_text, an_int, bytes_like
from poop.types._bridge import to_poop
from poop.types.bytes import Bytes
from poop.types.int import Int
from poop.types.none import none
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable


def _int(
    owner: str, name: str
) -> tuple[Callable[[Any], object], Callable[[object], object]]:
    return Int, lambda value: an_int(value, owner, name)


def _text(
    owner: str, name: str
) -> tuple[Callable[[Any], object], Callable[[object], object]]:
    return Str, lambda value: a_text(value, owner, name, "")


def _bytes(
    owner: str, name: str
) -> tuple[Callable[[Any], object], Callable[[object], object]]:
    return Bytes, lambda value: bytes(bytes_like(value, f"{owner}'s {name}"))


def _ints(
    owner: str, name: str
) -> tuple[Callable[[Any], object], Callable[[object], object]]:
    def read(native: tuple[int, ...]) -> Tuple:
        return Tuple(*(Int(part) for part in native))

    def write(value: object) -> tuple[int, ...]:
        return tuple(an_int(part, owner, name) for part in a_collection(value, owner))

    return read, write


def _number(
    owner: str, name: str
) -> tuple[Callable[[Any], object], Callable[[object], object]]:
    return to_poop, lambda value: a_number(value, f"{owner}'s {name}", real=True)


def _maybe_int(
    owner: str, name: str
) -> tuple[Callable[[Any], object], Callable[[object], object]]:
    def read(native: int | None) -> object:
        return none if native is None else Int(native)

    return read, lambda value: an_int(value, owner, name, None)


KINDS = {
    "int": _int,
    "str": _text,
    "bytes": _bytes,
    "ints": _ints,
    "number": _number,
    "int?": _maybe_int,
}


def field(owner: str, name: str, kind: str) -> property:
    """`name` of the native behind `_native`, read and assigned as `kind`."""
    read, write = KINDS[kind](owner, name)

    def get(self: Any) -> object:  # noqa: ANN401 — the record's own receiver
        native = getattr(self._native, name, None)
        return none if native is None else read(native)

    def put(self: Any, value: object) -> None:  # noqa: ANN401 — the record's own receiver
        setattr(self._native, name, write(value))

    get.__name__ = put.__name__ = name
    return property(get, put)
