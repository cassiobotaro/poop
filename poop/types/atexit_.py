"""`Atexit`, the injected class that mirrors Python's `atexit` module.

Built as `Keyword` is
(`doc/adr/0202-atexit-runs-a-program-s-handlers-when-the-interpreter-exits.md`):
`register` and `unregister` are messages of the class. The handlers are POOP's
own list, run last registered first by one hook POOP gives Python's `atexit`,
so they run when the interpreter exits, as in Python, and a handler that
fails is reported in POOP's words.
"""

import atexit
import sys
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import a_block
from poop.types.exceptions import describe
from poop.types.none import none
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass

    type Handler = tuple[Callable[..., object], tuple[object, ...], dict[str, object]]


_handlers: list[Handler] = []


def run_exit_handlers() -> None:
    """Run every handler, last registered first, and forget it.

    A handler that fails is reported on standard error, and the others still
    run, as Python's `atexit` does. That holds for `exit()` and Ctrl-C too:
    Python reports a `SystemExit` or a `KeyboardInterrupt` a handler raises,
    runs the rest, and leaves the program's status as it was
    (`doc/adr/0235-an-atexit-handler-s-exit-does-not-stop-the-others.md`).
    """
    while _handlers:
        func, args, kwargs = _handlers.pop()
        try:
            func(*args, **kwargs)
        except BaseException as exc:  # noqa: BLE001 — reported, as Python's atexit does
            print(  # noqa: T201 — the interpreter's own report, not a program's output
                f"Exception ignored in an Atexit handler: {describe(exc)}",
                file=sys.stderr,
            )


@final
class Atexit(Object, name="Atexit"):
    """Python's `atexit`, as a class: `Atexit.register(lambda: "bye".print())`.

    Every documented name of Python 3.15's `atexit`.
    `tests/test_types/test_atexit.py` holds the class to it.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Atexit has no instances — send its functions to the class, "
            'as in Atexit.register(lambda: "bye".print())'
        )

    @staticmethod
    def register[F](func: F, /, *args: object, **kwargs: object) -> F:
        if not _handlers:
            # With the first handler, not when this module loads: Python runs
            # what was registered last first, and a module this program loaded,
            # `logging` say, may have registered a hook of its own since.
            atexit.unregister(run_exit_handlers)
            atexit.register(run_exit_handlers)
        _handlers.append((a_block(func, "register", "a block", ""), args, kwargs))
        return func

    @staticmethod
    def unregister(func: object) -> NoneClass:
        _handlers[:] = [h for h in _handlers if h[0] != func]
        return none
