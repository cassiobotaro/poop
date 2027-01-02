"""The descriptor Python reads off an object that answers `fileno`."""

from typing import Any

from poop.types._bridge import to_python
from poop.types.object import Object


class _Watched:
    """What Python reads a descriptor off, for a POOP object that answers one."""

    __slots__ = ("_owner",)

    def __init__(self, owner: Any) -> None:  # noqa: ANN401 — any object that answers `fileno`
        self._owner = owner

    def fileno(self) -> object:
        return to_python(self._owner.fileno())


def descriptor(native: object) -> object:
    """`native`, its `fileno` readable by Python if it is a POOP object's."""
    answers = isinstance(native, Object) and hasattr(native, "fileno")
    return _Watched(native) if answers else native
