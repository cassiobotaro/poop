"""Letting the program's own error through a wrapper that words Python's.

A wrapper catches what a native call raised and raises it again as its mirror,
worded as POOP words it. Code of the program's runs inside such a call too: a
block the call takes, a method Python's protocol reaches, a signal handler that
fires while the call waits. What that code raised is already POOP's, with its
class, its words and its cause, so it goes on as raised, as Python's would.
"""

# `exceptions` imports modules whose handlers call this one, and `executor`
# imports `exceptions`, so both are read when an error is first caught.
lazy from poop.executor import SOURCES
lazy from poop.types import mirrors
lazy from poop.types.exceptions import PoopExcMeta


def reraise_programs_own(exc: BaseException) -> None:
    """Raise `exc` again, as it is, when the program raised it.

    Called first in a wrapper's handler. An error is the program's when its
    class is POOP's and a frame of the program's is between the handler and
    the raise: the program's frames run in its namespace, which holds its
    sources. A POOP error raised by POOP's own code under the call — a nested
    wrapper's mirror, say — has no such frame and falls through to the
    handler's wording, as a native one does. `raise exc` keeps the cause the
    program gave it.
    """
    if not isinstance(type(exc), PoopExcMeta):
        return
    tb = exc.__traceback__
    while tb is not None:
        if SOURCES in tb.tb_frame.f_globals:
            raise exc
        tb = tb.tb_next


def mirrored_value_error(exc: ValueError) -> Exception:
    """POOP's `ValueError` with the native one's sentence.

    Text no encoding carries is a `UnicodeError`, a kind of `ValueError` with
    a sentence and a mirror of its own, so it goes on as it is: a program
    catches `except_(UnicodeDecodeError, …)` around a read as around `decode`
    (`doc/adr/0302-text-a-file-cannot-code-is-a-unicodeerror.md`).
    """
    return exc if isinstance(exc, UnicodeError) else mirrors.ValueError(str(exc))
