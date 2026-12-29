"""`Select`, the injected class that mirrors Python's `select` module (ADR 256).

`select` answers the very objects a program passed in, as Python's does: a
`socket`, a `File` or a descriptor goes to the native as the object Python
reads a descriptor off, and what is ready comes back as the program's own.
`poll` and `epoll` are POOP classes over Python's, their messages sent
through the bridge `Socket` uses (ADR 255); the constants hold Python's
values, and `error` is `OSError`, as in Python.
"""

import select
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import a_collection
from poop.types._bridge import to_poop, to_python
from poop.types._message import article
from poop.types._network import refuse_instances
from poop.types._unequal import programs_own
from poop.types.list import List
from poop.types.object import Object
from poop.types.socket_ import bridge_native, bridge_sent
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable


class _Watched:
    """What Python reads a descriptor off, for an object of the program's own."""

    __slots__ = ("_owner",)

    def __init__(self, owner: Any) -> None:  # noqa: ANN401 — any object that answers `fileno`
        self._owner = owner

    def fileno(self) -> object:
        return to_python(self._owner.fileno())


def _descriptor(native: object) -> object:
    """`native`, its `fileno` readable by Python if the program wrote it one."""
    return _Watched(native) if programs_own(type(native), "fileno") else native


def _method(name: str, owner: str) -> Callable[..., object]:
    def send(self: Poll | Epoll, *args: object, **kwargs: Any) -> object:  # noqa: ANN401 — handed to the native
        def fn(*natives: object, **named: object) -> object:
            named = {key: _descriptor(value) for key, value in named.items()}
            return getattr(self._native, name)(*map(_descriptor, natives), **named)

        return bridge_sent(name, fn, *args, owner="Select", **kwargs)

    send.__name__ = name
    send.__qualname__ = f"{owner}.{name}"
    send.__doc__ = f"Python's `select.{owner}.{name}`, as Python's answers it."
    return send


@final
class Poll(Object, name="poll"):
    """Python's `select.poll()`: descriptors registered, and the ready ones polled."""

    __slots__ = ("_native",)

    _native: Any

    def __new__(cls) -> Self:
        made = object.__new__(cls)
        made._native = select.poll()
        return made

    for _name in ("register", "modify", "unregister", "poll"):
        locals()[_name] = _method(_name, "poll")
    del _name

    def __str__(self) -> str:
        return "<select.poll object>"


@final
class Epoll(Object, name="epoll"):
    """Python's `select.epoll()`: Linux's edge- and level-triggered polling."""

    __slots__ = ("_native",)

    _native: select.epoll

    def __new__(cls, *args: object, **kwargs: Any) -> Self:  # noqa: ANN401 — handed to the native
        return cls._of(
            bridge_sent(
                "epoll", select.epoll, *args, owner="Select", raw=True, **kwargs
            )
        )

    @classmethod
    def _of(cls, native: select.epoll) -> Self:
        made = object.__new__(cls)
        made._native = native
        return made

    @classmethod
    def fromfd(cls, fd: object) -> Self:
        native = bridge_sent(
            "fromfd", select.epoll.fromfd, fd, owner="Select", raw=True
        )
        return cls._of(native)

    for _name in ("register", "modify", "unregister", "poll", "close", "fileno"):
        locals()[_name] = _method(_name, "epoll")
    del _name

    @property
    def closed(self) -> object:
        return to_poop(self._native.closed)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self._native.close()

    def __str__(self) -> str:
        return "<select.epoll object>"


def _constants() -> dict[str, object]:
    """`select`'s constants, `POLLIN`, `EPOLLET`, `PIPE_BUF` and the rest, as Python's."""
    return {
        name: to_poop(getattr(select, name)) for name in dir(select) if name.isupper()
    }


@final
class Select(Object, name="Select"):
    """Python's `select`, as a class: `Select.select([sock], [], [], 1.0)`.

    `tests/test_types/test_select.py` holds the class to the names it mirrors.
    """

    __slots__ = ()

    poll = Poll
    epoll = Epoll
    error = mirrors.OSError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Select", "Select.select([sock], [], [], 1.0)")

    @staticmethod
    def select(
        rlist: object, wlist: object, xlist: object, timeout: object = None, /
    ) -> Tuple:
        """The program's objects that are ready, in the three lists Python answers."""
        programs: dict[int, object] = {}
        natives: list[list[Any]] = []
        for items in (rlist, wlist, xlist):
            row: list[Any] = []
            for item in a_collection(items, "select"):
                native = _descriptor(bridge_native(item))
                if not isinstance(native, int) and not hasattr(native, "fileno"):
                    raise mirrors.TypeError(
                        "#select's lists hold sockets, files and descriptors, "
                        f"got {article(type(item).__name__)}"
                    )
                programs[id(native)] = item
                row.append(native)
            natives.append(row)

        def call(seconds: float | None) -> object:
            return select.select(*natives, seconds)

        ready: Any = bridge_sent("select", call, timeout, owner="Select", raw=True)
        return Tuple(
            *(List(*(cast("Object", programs[id(n)]) for n in row)) for row in ready)
        )

    locals().update(_constants())
