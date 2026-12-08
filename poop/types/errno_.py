"""`Errno`, the injected class that mirrors Python's `errno` module.

Built as `Math` is
(`doc/adr/0268-errno-is-an-injected-class-mirroring-the-errno-module.md`):
every error code is an `Int` attribute of the class, as `errno.ENOENT` is, and
`errorcode` a `Dict` from each code to its name. The codes are the host's, so
the set is the one `errno` holds where the program runs.
"""

import errno
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._bridge import to_poop
from poop.types.int import Int
from poop.types.object import Object

if TYPE_CHECKING:
    from poop.types.dict import Dict


@final
class Errno(Object, name="Errno"):
    """Python's `errno`, as a class: `Errno.ENOENT`, `Errno.errorcode`.

    Every public name of the host's `errno`. `tests/test_types/test_errno.py`
    holds the class to `dir(errno)`, so a code a later Python or another
    system adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    errorcode: Dict = to_poop(dict(errno.errorcode))

    # The codes differ from one system to the next, so they are read from the
    # host's `errno` rather than spelled out: a class body's `vars()` is the
    # namespace the class is built from.
    vars().update(
        {name: Int(getattr(errno, name)) for name in dir(errno) if name.startswith("E")}
    )

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Errno has no instances — read its codes from the class, as in Errno.ENOENT"
        )
