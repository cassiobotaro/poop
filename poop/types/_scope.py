"""The names of the program whose message is running."""

import sys
from typing import Any

# What `_ALLOWED_BUILTINS` names the builtins a program's frame runs under.
_PROGRAM = "__poop__"


def program_namespace() -> dict[str, Any] | None:
    """The globals of the program whose message is running, found on the stack."""
    frame = sys._getframe(1)
    while frame is not None:
        builtins = frame.f_globals.get("__builtins__")
        if isinstance(builtins, dict) and builtins.get("__name__") == _PROGRAM:
            return frame.f_globals
        frame = frame.f_back
    return None
