"""`Grp`, the injected class that mirrors Python's `grp` module.

Built as `Pwd` is (`doc/adr/0354-grp-mirrors-python-s-grp-module.md`).
"""

import grp
from typing import TYPE_CHECKING, Any, Never, final

from poop.types._accounts import looked_up
from poop.types._bridge import to_python
from poop.types._network import refuse_instances
from poop.types._os_bridge import struct_type
from poop.types.list import List
from poop.types.object import Object

if TYPE_CHECKING:
    from poop.types.tuple import Tuple

_Entry: Any = struct_type(grp.struct_group, "grp")


class struct_group(_Entry, name="struct_group"):  # noqa: N801 — grp's own name
    """Python's `grp.struct_group`: a tuple whose fields read by name."""

    __slots__ = ()

    @property
    def gr_mem(self) -> object:
        # The list the tuple holds, which keeps what a program appends to it.
        return self._items[3]

    def __str__(self) -> str:
        return repr(grp.struct_group(to_python(self)))  # ty: ignore[invalid-argument-type] — the tuple behind it


@final
class Grp(Object, name="Grp"):
    """Python's `grp`, as a class: `Grp.getgrnam("staff").gr_mem`.

    `tests/test_types/test_grp.py` holds the class to every public name of
    Python's module.
    """

    __slots__ = ()

    struct_group = struct_group

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Grp", 'Grp.getgrnam("root")')

    @staticmethod
    def getgrnam(name: object) -> Tuple:
        return struct_group._of(looked_up("getgrnam", grp.getgrnam, name))

    @staticmethod
    def getgrgid(id: object) -> Tuple:  # noqa: A002 — Python's name
        return struct_group._of(looked_up("getgrgid", grp.getgrgid, id))

    @staticmethod
    def getgrall() -> List:
        return List(*map(struct_group._of, looked_up("getgrall", grp.getgrall)))
