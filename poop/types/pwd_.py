"""`Pwd`, the injected class that mirrors Python's `pwd` module.

The three functions are Python's own, sent through the bridge `Os` uses, and
an entry is a tuple whose fields read by name, as `Os.stat`'s answer is
(`doc/adr/0353-pwd-mirrors-python-s-pwd-module.md`).
"""

import pwd
from typing import TYPE_CHECKING, Never, final

from poop.types._accounts import looked_up
from poop.types._network import refuse_instances
from poop.types._os_bridge import struct_type
from poop.types.list import List
from poop.types.object import Object

if TYPE_CHECKING:
    from poop.types.tuple import Tuple

struct_passwd = struct_type(pwd.struct_passwd, "pwd")


@final
class Pwd(Object, name="Pwd"):
    """Python's `pwd`, as a class: `Pwd.getpwnam("root").pw_dir`.

    `tests/test_types/test_pwd.py` holds the class to every public name of
    Python's module.
    """

    __slots__ = ()

    struct_passwd = struct_passwd

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Pwd", 'Pwd.getpwnam("root")')

    @staticmethod
    def getpwnam(name: object, /) -> Tuple:
        return struct_passwd._of(looked_up("getpwnam", pwd.getpwnam, name))

    @staticmethod
    def getpwuid(uidobj: object, /) -> Tuple:
        return struct_passwd._of(looked_up("getpwuid", pwd.getpwuid, uidobj))

    @staticmethod
    def getpwall() -> List:
        return List(*map(struct_passwd._of, looked_up("getpwall", pwd.getpwall)))
