"""A program's own object where Python takes any file.

Python's libraries ask a file for the messages they need and never for its
class: `pickle.dump` writes to whatever answers `write`. A `File` hands over
the native one it holds; an object of a program's class is put behind a
`Filelike`, which sends it each message the library asks
(`doc/adr/0350-a-program-s-own-object-goes-where-python-asks-only-for-messages.md`).
"""

from typing import Any, cast
lazy from collections.abc import Iterator

from poop.types._bridge import to_poop, to_python
from poop.types._selectors import is_message
from poop.types.bytes import Bytes
from poop.types.memory_view import MemoryView


class Filelike:
    """The file a library sees, sending `poop` what the library asks."""

    __slots__ = ("_poop",)

    def __init__(self, poop: object) -> None:
        self._poop = poop

    def __getattr__(self, name: str) -> Any:  # noqa: ANN401 — whatever the program's object answers
        if not is_message(name):
            raise AttributeError(name)
        held = getattr(self._poop, name)
        if not callable(held):
            return to_python(held)

        def send(*args: object, **kwargs: object) -> object:
            given = {key: _seen(name, value) for key, value in kwargs.items()}
            return to_python(held(*(_seen(name, arg) for arg in args), **given))

        return send

    def __iter__(self) -> Iterator[object]:
        return map(to_python, iter(cast("Any", self._poop)))

    def __repr__(self) -> str:
        return repr(self._poop)


def _seen(name: str, value: object) -> object:
    """What the library sent: bytes to write, or the buffer `readinto` fills."""
    if isinstance(value, memoryview | bytearray):
        return Bytes(bytes(value)) if name == "write" else MemoryView(memoryview(value))
    return to_poop(value)


def filelike(value: object, *messages: str) -> Any:  # noqa: ANN401 — a file to the library
    """`value` as a file, when a program's class answers one of `messages`, or `None`."""
    if type(value).__module__ != "__main__":
        return None
    if any(hasattr(value, name) for name in messages or ("read", "write")):
        return Filelike(value)
    return None
