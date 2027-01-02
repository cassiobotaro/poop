"""`Tty`, the injected class that mirrors Python's `tty` module.

`tty` is four functions over `termios`, whose names it also answers, as
Python's does. `cfmakeraw` and `cfmakecbreak` change the `list` they are handed,
so they are handed a view of the program's own
(`doc/adr/0368-tty-mirrors-python-s-tty-module.md`).
"""

import termios
import tty
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._bridge import to_poop
from poop.types._live import lent
from poop.types._message import article
from poop.types._network import refuse_instances
from poop.types._raised import reraise_programs_own
from poop.types.none import none
from poop.types.object import Object
from poop.types.termios_ import names, terminal_sent

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.list import List
    from poop.types.none import NoneClass


def _changed(name: str, fn: Callable[[Any], None], mode: object) -> NoneClass:
    """`mode`, a terminal's attributes, changed in place by `fn`."""
    try:
        fn(lent(mode))
    except IndexError as exc:
        reraise_programs_own(exc)
        raise mirrors.IndexError(
            f"#{name}'s mode must hold the 7 attributes Termios.tcgetattr answers"
        ) from None
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(
            f"#{name}'s mode must be a list, as Termios.tcgetattr answers, "
            f"got {article(type(mode).__name__)}"
        ) from None
    return none


@final
class Tty(Object, name="Tty"):
    """Python's `tty`, as a class: `Tty.setcbreak(Sys.stdin)`.

    `tests/test_types/test_tty.py` holds the class to every public name of
    Python's module, `termios`'s among them.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Tty", "Tty.setcbreak(Sys.stdin)")

    locals().update(names("Tty"))

    # Where each attribute is in the `list`, `LFLAG` or `CC`.
    for _name in ("IFLAG", "OFLAG", "CFLAG", "LFLAG", "ISPEED", "OSPEED", "CC"):
        locals()[_name] = to_poop(getattr(tty, _name))
    del _name

    @staticmethod
    def cfmakeraw(mode: object) -> NoneClass:
        return _changed("cfmakeraw", tty.cfmakeraw, mode)

    @staticmethod
    def cfmakecbreak(mode: object) -> NoneClass:
        return _changed("cfmakecbreak", tty.cfmakecbreak, mode)

    @staticmethod
    def setraw(fd: object, when: object = termios.TCSAFLUSH) -> List:
        """The terminal made raw, and the attributes it had."""
        return terminal_sent("setraw", tty.setraw, "Tty", fd, when)

    @staticmethod
    def setcbreak(fd: object, when: object = termios.TCSAFLUSH) -> List:
        """The terminal's line buffer and echo turned off, and the attributes it had."""
        return terminal_sent("setcbreak", tty.setcbreak, "Tty", fd, when)
