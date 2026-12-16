"""`exit` and `quit`, the builtins Python's `site` adds, as POOP objects.

Called, each raises `SystemExit` with the code it is handed, as Python's do
(`doc/adr/0219-exit-and-quit-end-the-program-as-python-s-do.md`). Uncaught,
that ends the program with the code as its status; `except_(SystemExit, …)`
catches it. Printed, each says how it is used, as Python's do.
"""

import contextlib
import sys
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._bridge import to_python
from poop.types._cloak import cloak_callable
from poop.types._raised import reraise_programs_own
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable


@final
class Quitter(Object, name="Quitter"):
    """`exit` or `quit`: `exit()`, `exit(3)`, `quit("bye")`."""

    __slots__ = ("_code", "_name")

    _name: str
    _code: Callable[..., object]

    def __init__(self, name: str) -> None:
        self._name = name

        # What a call takes, under the quitter's own name, so a wrong count
        # reads `exit() takes from 0 to 1 positional arguments but 2 were
        # given` rather than naming `Quitter.__call__`.
        def code(code: object = None) -> object:
            return code

        cloak_callable(code, name)
        self._code = code

    def __call__(self, *args: object, **kwargs: object) -> Never:
        try:
            code = self._code(*args, **kwargs)
        except TypeError as exc:
            reraise_programs_own(exc)
            raise mirrors.TypeError(str(exc)) from None
        # Python's own first step: a shell that catches the `SystemExit`
        # still learns of the exit when its standard input closes.
        with contextlib.suppress(Exception):
            sys.stdin.close()
        # A POOP `Int` is no `int`, and Python's exit reads an `int` as the
        # status and prints anything else; the code crosses as its native.
        raise mirrors.SystemExit(to_python(code))

    def __str__(self) -> str:
        return f"Use {self._name}() or Ctrl-D (i.e. EOF) to exit"


exit = Quitter("exit")  # noqa: A001 — Python's own name
quit = Quitter("quit")  # noqa: A001 — Python's own name
