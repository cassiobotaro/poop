"""`Signal`, the injected class that mirrors Python's `signal` module.

Built as `Threading` is
(`doc/adr/0228-signal-runs-a-block-when-a-signal-arrives.md`): the module's
functions are messages of the class, its enums are POOP enums with the
members CPython's have, and its constants are those members. A handler is a
POOP block, called with the signal's number as an `Int` and `none` where
Python passes the frame the signal interrupted, an object of the
interpreter's that POOP does not hand out (ADR 190).
"""

import signal
from collections.abc import Iterable
from typing import TYPE_CHECKING, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_collection, an_int
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent, as_flag
from poop.types.block import Block
from poop.types.boolean import Boolean
from poop.types.enum_ import EnumType, IntEnum
from poop.types.exceptions import module_mirror
from poop.types.float import Float
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import answer
from poop.types.set import Set
from poop.types.string import Str
from poop.types.threading_ import a_wait
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import FrameType

    from poop.types.none import NoneClass


def _enum(
    name: str, native: type[signal.Signals | signal.Handlers | signal.Sigmasks]
) -> type:
    # Copied from CPython's enum, aliases included, as `Http` builds
    # `HTTPStatus`: the signals a platform has are the ones its Python lists.
    namespace = EnumType.__prepare__(name, (IntEnum,))
    namespace["__module__"] = "__main__"
    namespace["__qualname__"] = name
    namespace["__slots__"] = ()
    for key, member in native.__members__.items():
        namespace[key] = Int(int(member))
    return EnumType(name, (IntEnum,), namespace, name=name)


Signals = _enum("Signals", signal.Signals)
Handlers = _enum("Handlers", signal.Handlers)
Sigmasks = _enum("Sigmasks", signal.Sigmasks)

ItimerError = module_mirror(signal.ItimerError, "OSError")

# A number's member, the first name it has: `SIGCHLD` rather than `SIGCLD`.
_SIGNALS: dict[int, Object] = {}
for _member in vars(Signals)["_member_map_"].values():
    _SIGNALS.setdefault(int(_member), _member)


def _signal_of(number: int) -> Object:
    """`number` as Python's `signal` answers it: its `Signals` member, or an int."""
    return _SIGNALS.get(int(number), Int(number))


def _signals(numbers: Iterable[int]) -> Set:
    return Set(*(_signal_of(n) for n in numbers))


def _a_signal(value: object, selector: str) -> int:
    return an_int(value, selector, "signal number")


def _a_sigset(value: object, selector: str) -> list[int]:
    return [
        an_int(item, selector, "signal number")
        for item in a_collection(value, selector)
    ]


# --- handlers ----------------------------------------------------------------


@final
class _Installed:
    """The native handler standing for a POOP block.

    Python calls it with the number and the interrupted frame; the block gets
    the number as an `Int` and `none`. `getsignal` reads the block back off it.
    """

    __slots__ = ("handler",)

    def __init__(self, handler: Callable[..., object]) -> None:
        self.handler = handler

    def __call__(self, signalnum: int, _frame: FrameType | None) -> None:
        self.handler(Int(signalnum), none)


def _interrupt(_signalnum: object, _frame: object, /) -> Never:
    raise mirrors.KeyboardInterrupt


# `signal.default_int_handler`, as a block a program can hold, install, and
# send: installing it installs CPython's own, so `getsignal` answers it back.
default_int_handler = Block(_interrupt)


def _foreign(native: Callable[[int, FrameType | None], object]) -> Block[..., object]:
    """A handler Python code installed, as a block taking POOP's arguments."""

    def call(signalnum: object, _frame: object) -> NoneClass:
        native(_a_signal(signalnum, "signal"), None)
        return none

    return Block(call)


def _handler_of(native: object) -> object:
    """What `getsignal` answers for the handler CPython holds."""
    if native is None:
        return none
    if native is signal.default_int_handler:
        return default_int_handler
    if isinstance(native, signal.Handlers):
        return getattr(Handlers, native.name)
    if isinstance(native, _Installed):
        return native.handler
    return _foreign(cast("Callable[[int, FrameType | None], object]", native))


def _native_handler(value: object) -> object:
    """The handler CPython installs for `value`, or POOP's refusal."""
    if value is default_int_handler:
        return signal.default_int_handler
    raw = _faithful(value)
    # `SIG_DFL` and `SIG_IGN` are 0 and 1, and Python takes either int for them.
    if isinstance(raw, int) and raw in {0, 1}:
        return signal.Handlers(int(raw))
    if callable(value):
        return _Installed(value)
    raise mirrors.TypeError(
        "#signal's handler must be Signal.SIG_IGN, Signal.SIG_DFL or a block "
        "taking the signal number and the frame, got "
        f"{article(type(value).__name__)}"
    )


# --- struct_siginfo ----------------------------------------------------------

_SIGINFO_FIELDS = (
    "si_signo",
    "si_code",
    "si_errno",
    "si_pid",
    "si_uid",
    "si_status",
    "si_band",
)


def _siginfo_field(name: str) -> property:
    def read(self: StructSiginfo) -> Int:
        return Int(getattr(self._native, name))

    read.__name__ = name
    return property(read)


@final
class StructSiginfo(Tuple, name="struct_siginfo"):
    """What `sigwaitinfo` answers: a tuple of seven ints, each a named field."""

    __slots__ = ("_native",)

    _native: signal.struct_siginfo

    n_fields = Int(signal.struct_siginfo.n_fields)
    n_sequence_fields = Int(signal.struct_siginfo.n_sequence_fields)
    n_unnamed_fields = Int(signal.struct_siginfo.n_unnamed_fields)

    si_signo = _siginfo_field("si_signo")
    si_code = _siginfo_field("si_code")
    si_errno = _siginfo_field("si_errno")
    si_pid = _siginfo_field("si_pid")
    si_uid = _siginfo_field("si_uid")
    si_status = _siginfo_field("si_status")
    si_band = _siginfo_field("si_band")

    def __init__(self, *args: object) -> None:
        sequence = args[0] if len(args) == 1 else None
        if not isinstance(sequence, Iterable) or isinstance(sequence, Str):
            raise mirrors.TypeError(
                "struct_siginfo expects a tuple of seven ints, "
                f"got {article(type(sequence).__name__)}"
            )
        fields = [an_int(item, "struct_siginfo", "field") for item in sequence]
        if len(fields) != len(_SIGINFO_FIELDS):
            raise mirrors.TypeError(
                f"struct_siginfo expects seven fields, got {len(fields)}"
            )
        self._native = signal.struct_siginfo(fields)
        Tuple.__init__(self, *(Int(field) for field in fields))

    @classmethod
    def _of(cls, native: signal.struct_siginfo) -> StructSiginfo:
        info = object.__new__(cls)
        info._native = native
        Tuple.__init__(info, *(Int(field) for field in native))
        return info

    def __str__(self) -> str:
        fields = ", ".join(
            f"{name}={getattr(self._native, name)}" for name in _SIGINFO_FIELDS
        )
        return f"struct_siginfo({fields})"


# --- the module --------------------------------------------------------------


def _timer(answered: tuple[float, float]) -> Tuple:
    return Tuple(Float(answered[0]), Float(answered[1]))


@final
class SignalModule(Object, name="Signal"):
    """Python's `signal`, as a class: `Signal.signal(Signal.SIGTERM, handler)`.

    Every public name of Python 3.15's `signal` on the platform POOP runs on.
    `tests/test_types/test_signal.py` holds the class to it.
    """

    __slots__ = ()

    Signals = Signals
    Handlers = Handlers
    Sigmasks = Sigmasks
    ItimerError = ItimerError
    struct_siginfo = StructSiginfo
    default_int_handler = default_int_handler

    NSIG = Int(signal.NSIG)
    ITIMER_REAL = Int(signal.ITIMER_REAL)
    ITIMER_VIRTUAL = Int(signal.ITIMER_VIRTUAL)
    ITIMER_PROF = Int(signal.ITIMER_PROF)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Signal has no instances — send its functions to the class, as in "
            'Signal.signal(Signal.SIGTERM, lambda signum, frame: "bye".print())'
        )

    @staticmethod
    def signal(signalnum: object = MISSING, handler: object = MISSING) -> object:
        number = _a_signal(signalnum, "signal")
        native = _native_handler(handler)
        return _handler_of(answer(signal.signal, number, native))

    @staticmethod
    def getsignal(signalnum: object = MISSING) -> object:
        return _handler_of(answer(signal.getsignal, _a_signal(signalnum, "getsignal")))

    @staticmethod
    def raise_signal(signalnum: object = MISSING) -> NoneClass:
        answer(signal.raise_signal, _a_signal(signalnum, "raise_signal"))
        return none

    @staticmethod
    def strsignal(signalnum: object = MISSING) -> object:
        text = answer(signal.strsignal, _a_signal(signalnum, "strsignal"))
        return none if text is None else Str(text)

    @staticmethod
    def valid_signals() -> Set:
        return _signals(signal.valid_signals())

    @staticmethod
    def alarm(seconds: object = MISSING) -> Int:
        return Int(answer(signal.alarm, an_int(seconds, "alarm", "seconds")))

    @staticmethod
    def pause() -> NoneClass:
        signal.pause()
        return none

    @staticmethod
    def setitimer(
        which: object = MISSING, seconds: object = MISSING, interval: object = MISSING
    ) -> Tuple:
        kind = an_int(which, "setitimer", "which")
        delay = a_wait(seconds, "setitimer")
        every = 0.0 if interval is MISSING else a_wait(interval, "setitimer")
        return _timer(answer(signal.setitimer, kind, delay, every))

    @staticmethod
    def getitimer(which: object = MISSING) -> Tuple:
        return _timer(answer(signal.getitimer, an_int(which, "getitimer", "which")))

    @staticmethod
    def siginterrupt(signalnum: object = MISSING, flag: object = MISSING) -> NoneClass:
        number = _a_signal(signalnum, "siginterrupt")
        raw = _faithful(flag)
        if not isinstance(raw, int) and not isinstance(flag, Boolean):
            raise mirrors.TypeError(
                "#siginterrupt's flag must be true, false or an int, "
                f"got {article(type(flag).__name__)}"
            )
        answer(signal.siginterrupt, number, bool(raw))
        return none

    @staticmethod
    def set_wakeup_fd(fd: object, /, *, warn_on_full_buffer: object = True) -> Int:
        number = an_int(fd, "set_wakeup_fd", "fd")
        warns = as_flag(warn_on_full_buffer)
        if warns is None:
            raise mirrors.TypeError(
                "#set_wakeup_fd's warn_on_full_buffer must be a bool, "
                f"got {article(type(warn_on_full_buffer).__name__)}"
            )
        return Int(answer(signal.set_wakeup_fd, number, warn_on_full_buffer=warns))

    @staticmethod
    def pidfd_send_signal(
        pidfd: object,
        signalnum: object,
        siginfo: object = None,
        flags: object = 0,
        /,
    ) -> NoneClass:
        selector = "pidfd_send_signal"
        process = an_int(pidfd, selector, "pidfd")
        number = _a_signal(signalnum, selector)
        if not _is_absent(siginfo):
            raise mirrors.TypeError(
                f"#{selector}'s siginfo must be none, "
                f"got {article(type(siginfo).__name__)}"
            )
        options = an_int(flags, selector, "flags")
        answer(signal.pidfd_send_signal, process, number, None, options)
        return none

    @staticmethod
    def pthread_kill(
        thread_id: object = MISSING, signalnum: object = MISSING
    ) -> NoneClass:
        ident = an_int(thread_id, "pthread_kill", "thread id")
        answer(signal.pthread_kill, ident, _a_signal(signalnum, "pthread_kill"))
        return none

    @staticmethod
    def pthread_sigmask(how: object = MISSING, mask: object = MISSING) -> Set:
        kind = an_int(how, "pthread_sigmask", "how")
        numbers = _a_sigset(mask, "pthread_sigmask")
        return _signals(answer(signal.pthread_sigmask, kind, numbers))

    @staticmethod
    def sigpending() -> Set:
        return _signals(signal.sigpending())

    @staticmethod
    def sigwait(sigset: object = MISSING) -> Object:
        return _signal_of(answer(signal.sigwait, _a_sigset(sigset, "sigwait")))

    @staticmethod
    def sigwaitinfo(sigset: object = MISSING) -> StructSiginfo:
        native = answer(signal.sigwaitinfo, _a_sigset(sigset, "sigwaitinfo"))
        return StructSiginfo._of(native)

    @staticmethod
    def sigtimedwait(sigset: object = MISSING, timeout: object = MISSING) -> object:
        numbers = _a_sigset(sigset, "sigtimedwait")
        seconds = a_wait(timeout, "sigtimedwait")
        native = answer(signal.sigtimedwait, numbers, seconds)
        return none if native is None else StructSiginfo._of(native)


# Each signal, `SIG_DFL` and `SIG_IGN`, and `SIG_BLOCK`, `SIG_UNBLOCK` and
# `SIG_SETMASK` are the members Python's module holds under the same names.
# Set past the class's own guard, which refuses a program's assignment to a
# builtin class.
for _enum_class in (Signals, Handlers, Sigmasks):
    for _name, _member in vars(_enum_class)["_member_map_"].items():
        type.__setattr__(SignalModule, _name, _member)
