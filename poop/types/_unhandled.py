"""The errors Python reports itself, as no program's line is waiting for them.

A `__del__`, a callback, a task nobody awaited: Python prints the traceback
whole, POOP's own frames and the standard library's included. Here it is
printed as the uncaught report is, with the program's lines alone. An error
that passed through no program is left to Python.
"""

import atexit
import re
import sys
from typing import TYPE_CHECKING

# A program that leaves no error behind never pays for the report.
lazy from poop.types.traceback_ import of_a_program, report

if TYPE_CHECKING:
    import logging
    from collections.abc import Callable
    from types import TracebackType

# A function within one of a mirror's own, which names nothing of the program's.
_OF_A_MIRROR = re.compile(r" <function \S*<locals>\S* at 0x[0-9a-f]+>")

# The hooks these stand in front of, which are told of every other error.
_BEFORE: dict[str, Callable[..., object]] = {
    "unraisable": sys.__unraisablehook__,
    "uncaught": sys.__excepthook__,
}


def unraisable(args: sys.UnraisableHookArgs) -> None:
    """`sys.unraisablehook`, for a program."""
    if args.exc_value is None or not of_a_program(args.exc_value):
        _BEFORE["unraisable"](args)
        return
    told = args.err_msg or "Exception ignored in"
    if args.object is not None:
        told = f"{told}: {args.object!r}"
    _write(f"{_OF_A_MIRROR.sub('', told)}:\n{report(args.exc_value)}")


def uncaught(
    kind: type[BaseException], exc: BaseException, tb: TracebackType | None
) -> None:
    """`sys.excepthook`, which `weakref` sends what fails in a block at the exit."""
    if of_a_program(exc):
        _write(report(exc))
    else:
        _BEFORE["uncaught"](kind, exc, tb)


def _write(text: str) -> None:
    sys.stderr.write(text)
    sys.stderr.flush()


def handle_unhandled() -> None:
    """Report what fails with no line of the program's waiting, to the very end."""
    if sys.unraisablehook is not unraisable:
        _BEFORE["unraisable"] = sys.unraisablehook
        sys.unraisablehook = unraisable
    if sys.excepthook is not uncaught:
        _BEFORE["uncaught"] = sys.excepthook
        sys.excepthook = uncaught
    atexit.register(_ready)


def _ready() -> None:
    """Load what a report takes: the last objects go once nothing can be loaded."""
    missed = Exception()
    if not of_a_program(missed):
        report(missed)


def worded(record: logging.LogRecord) -> bool:
    """A filter of the loggers Python's own modules report a program's error to."""
    exc = record.exc_info[1] if record.exc_info else None
    if exc is not None and of_a_program(exc):
        # What a formatter prints in place of a traceback of its own.
        record.exc_text = report(exc).removesuffix("\n")
    return True
