"""`Traceback`, the injected class that mirrors part of Python's `traceback` module.

Built as `Getpass` is
(`doc/adr/0190-traceback-is-an-injected-class-formatting-a-caught-error.md`):
`format_exception`, `format_exc` and `print_exc` are messages of the class,
under `traceback`'s names and with its parameters. A caught error is formatted
as the uncaught report prints it (ADR 93): the program's own frames, each
underlined, the chain in CPython's order, and POOP's sentence. No frame, stack
or traceback object reaches the program.
"""

import sys
from typing import TYPE_CHECKING, Never, cast, final

from poop.errors import ExecutionError, Link
from poop.executor import SOURCES, program_frames, program_stack
from poop.types import mirrors
from poop.types._filelike import filelike
from poop.types._internal import internal
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.boolean import Boolean
from poop.types.error import Error
from poop.types.exceptions import chain_links, describe, with_notes
from poop.types.file import File
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str

# It loads `rich`; a program that formats no traceback never pays.
lazy from poop.report import format_stack, format_traceback

if TYPE_CHECKING:
    import io
    from collections.abc import Mapping

    from poop.errors import Frame
    from poop.types.int import Int
    from poop.types.none import NoneClass

# What `format_exc` answers outside a handler: CPython's own line, and a true
# one in POOP, where `None.class_name()` answers `NoneType`.
_NOTHING_HANDLED = "NoneType: None\n"


def _caught(value: object) -> BaseException:
    if isinstance(value, Error):
        return value._exception
    if isinstance(value, BaseException):
        return value
    raise mirrors.TypeError(
        f"#format_exception's exc must be an error, got {article(type(value).__name__)}"
    )


def _limit(value: object, selector: str) -> int | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, int) and not isinstance(value, (Boolean, bool)):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s limit must be an int, got {article(type(value).__name__)}"
    )


def _file(value: object) -> io.IOBase | None:
    if _is_absent(value):
        return None
    if isinstance(value, File) and not value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        "#print_exc's file must be a file opened as text, "
        f"got {article(type(value).__name__)}"
    )


def _program_namespace() -> dict[str, object]:
    """The namespace of the program that sent the message.

    The nearest frame outward that is neither POOP's nor the standard
    library's is the program's: its module, a method or a block. Its globals
    are the namespace ADR 93 tells the program's frames apart by.
    """
    frame = sys._getframe(1)
    while frame.f_back is not None and internal(frame.f_code.co_filename):
        frame = frame.f_back
    return frame.f_globals


def _limited(frames: tuple[Frame, ...], limit: int | None) -> tuple[Frame, ...]:
    # CPython's rule: a positive limit keeps the outermost frames, a negative
    # one the innermost, and each exception of the chain is cut alike.
    if limit is None:
        return frames
    return frames[:limit] if limit >= 0 else frames[limit:]


def _failure(
    exc: BaseException, namespace: dict[str, object], limit: int | None, chain: bool
) -> ExecutionError:
    """`exc` as the uncaught report would carry it: its frames and its chain."""

    def frames(link: BaseException) -> tuple[Frame, ...]:
        return _limited(program_frames(link, namespace), limit)

    return ExecutionError(
        with_notes(describe(exc), exc),
        frames=frames(exc),
        links=tuple(
            Link(caused, with_notes(describe(link), link), frames(link))
            for caused, link in (chain_links(exc) if chain else [])
        ),
    )


def _raised_in(exc: BaseException) -> dict[str, object]:
    """The namespace of the program whose frames `exc` passed through.

    For an error no program frame is waiting on, as one a thread's `run`
    raised: the frames outward of it are POOP's and the standard library's,
    so the program is found in the error's own traceback instead, by the
    sources every program's namespace keeps.
    """
    tb = exc.__traceback__
    while tb is not None:
        if SOURCES in tb.tb_frame.f_globals:
            return tb.tb_frame.f_globals
        tb = tb.tb_next
    return {}


def report(exc: BaseException) -> str:
    """`exc` as the uncaught report prints it, ending in a newline.

    What a thread or a signal handler prints for an error nothing caught,
    as Python's own hooks print its traceback.
    """
    return "".join(_lines(exc, None, chain=True, namespace=_raised_in(exc)))


def of_a_program(exc: BaseException) -> bool:
    """Whether `exc` was raised by a program's line, or by what one sent."""
    return bool(_raised_in(exc))


def program_calls(skipping: int = 0) -> str:
    """The program's calls that led here, as a traceback lists them.

    `skipping` leaves out that many of the innermost, as `stacklevel` does.
    Empty where no program is waiting, as on a thread the standard library
    started for its own work.
    """
    namespace = _program_namespace()
    if SOURCES not in namespace:
        return ""
    sources = cast("Mapping[str, str]", namespace[SOURCES])
    frames = program_stack(sys._getframe(1), namespace)
    return format_stack(frames[: max(len(frames) - skipping, 1)], sources)


def _lines(
    exc: BaseException,
    limit: int | None,
    chain: bool,
    namespace: dict[str, object] | None = None,
) -> list[str]:
    """The traceback of `exc`, one line to an item, each ending in a newline."""
    if namespace is None:
        namespace = _program_namespace()
    sources = cast("Mapping[str, str]", namespace.get(SOURCES, {}))
    text = format_traceback(_failure(exc, namespace, limit, chain), sources)
    return (text + "\n").splitlines(keepends=True)


@final
class Traceback(Object, name="Traceback"):
    """Python's `traceback`, as a class: `Traceback.format_exception(e)`.

    Three of `traceback.__all__`'s names, the ones that format an exception
    without handing out a frame: ADR 190 says why the rest are left out.
    `tests/test_types/test_traceback.py` holds the class to that list.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Traceback has no instances — send its functions to the class, "
            "as in Traceback.format_exc()"
        )

    @staticmethod
    def format_exception(
        exc: object,
        /,
        *,
        limit: Int | int | NoneClass | None = None,
        chain: Boolean | bool = True,
    ) -> List:
        lines = _lines(
            _caught(exc),
            _limit(limit, "format_exception"),
            _unwrap_bool(chain, default=True),
        )
        return List(*(Str(line) for line in lines))

    @staticmethod
    def format_exc(
        limit: Int | int | NoneClass | None = None, chain: Boolean | bool = True
    ) -> Str:
        cut = _limit(limit, "format_exc")
        exc = sys.exception()
        if exc is None:
            return Str(_NOTHING_HANDLED)
        return Str("".join(_lines(exc, cut, _unwrap_bool(chain, default=True))))

    @staticmethod
    def print_exc(
        limit: Int | int | NoneClass | None = None,
        file: File | NoneClass | None = None,
        chain: Boolean | bool = True,
    ) -> NoneClass:
        cut = _limit(limit, "print_exc")
        out = _file(file)
        exc = sys.exception()
        text = (
            _NOTHING_HANDLED
            if exc is None
            else "".join(_lines(exc, cut, _unwrap_bool(chain, default=True)))
        )
        (sys.stderr if out is None else out).write(text)
        return none
