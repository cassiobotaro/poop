"""The names of the program whose message is running."""

import sys
from types import LazyImportType
from typing import Any

from poop.types import mirrors
from poop.types._selectors import is_message
from poop.types._sentinel import MISSING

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


def resolved(text: str) -> object:
    """What `text` names among what the program has in scope.

    A module goes by Python's name or by POOP's, `logging.StreamHandler` or
    `Logging.StreamHandler`, so a file written for Python configures a POOP
    program, and `__main__` is the program itself.
    """
    first, *rest = text.split(".")
    names = program_namespace() or {}
    if first == "__main__" and rest:
        first, *rest = rest
    elif first not in names:
        first = first.capitalize()
    if first not in names or not is_message(first):
        missing = text.removeprefix("__main__.").partition(".")[0]
        raise mirrors.ValueError(
            f"Cannot resolve {text!r}: this program has no {missing} in scope"
        )
    found = names[first]
    if isinstance(found, LazyImportType):
        found = found.resolve()
    for name in rest:
        held = getattr(found, name, MISSING) if is_message(name) else MISSING
        if held is MISSING:
            raise mirrors.ValueError(f"Cannot resolve {text!r}: {first} has no {name}")
        found = held
    return found
