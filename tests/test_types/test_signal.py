import signal
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, Interrupted, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.int import Int
from poop.types.signal_ import SignalModule, StructSiginfo

if TYPE_CHECKING:
    from collections.abc import Iterator

_TOUCHED = (signal.SIGUSR1, signal.SIGUSR2, signal.SIGALRM, signal.SIGINT)


@pytest.fixture(autouse=True)
def _handlers() -> Iterator[None]:
    """Each test leaves the process's handlers, timer and mask as it found them."""
    saved = {number: signal.getsignal(number) for number in _TOUCHED}
    mask = signal.pthread_sigmask(signal.SIG_BLOCK, [])
    yield
    signal.setitimer(signal.ITIMER_REAL, 0)
    signal.pthread_sigmask(signal.SIG_SETMASK, mask)
    for number, handler in saved.items():
        signal.signal(number, handler)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_signal_mirrors_signal_s_names() -> None:
    mirrored = {name for name in vars(SignalModule) if is_message(name)}
    public = {name for name in vars(signal) if not name.startswith("_")}
    assert mirrored == public


def test_signal_is_named_signal(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Signal.name().print()
Signal.SIGINT.class_name().print()
Signal.SIG_IGN.class_name().print()
Signal.SIG_BLOCK.class_name().print()
"""
    assert _printed(source, capsys) == "Signal\nSignals\nHandlers\nSigmasks\n"


def test_signal_has_no_instances() -> None:
    assert (
        "TypeError: Signal has no instances — send its functions to the class, "
        'as in Signal.signal(Signal.SIGTERM, lambda signum, frame: "bye".print())'
    ) in _refusal("Signal()")


def test_signal_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Signal = 1")


def test_a_handler_gets_the_number_and_none_for_the_frame(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
got = []
Signal.signal(Signal.SIGUSR1, lambda signum, frame: got.append([signum, frame])).print()
Signal.raise_signal(Signal.SIGUSR1)
got.print()
got.at(0).at(0).class_name().print()
Signal.getsignal(Signal.SIGUSR1).is_identical(Signal.signal(Signal.SIGUSR1, Signal.SIG_DFL)).print()
"""
    assert _printed(source, capsys) == "0\n[10, None]\nint\nTrue\n"


def test_the_handlers_and_their_members_answer_as_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
(Signal.SIG_DFL == 0).print()
Signal.Handlers.SIG_IGN.print()
Signal.SIGINT.print()
Signal.Signals.SIGTERM.name.print()
Signal.SIGCLD.is_identical(Signal.SIGCHLD).print()
Signal.Signals(15).name.print()
Signal.NSIG.class_name().print()
"""
    assert _printed(source, capsys) == "True\n1\n2\nSIGTERM\nTrue\nSIGTERM\nint\n"


def test_sig_ign_and_sig_dfl_install_as_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Signal.signal(Signal.SIGUSR1, Signal.SIG_IGN)
Signal.raise_signal(Signal.SIGUSR1)
Signal.getsignal(Signal.SIGUSR1).is_identical(Signal.SIG_IGN).print()
Signal.signal(Signal.SIGUSR1, 0)
Signal.getsignal(Signal.SIGUSR1).is_identical(Signal.SIG_DFL).print()
"""
    assert _printed(source, capsys) == "True\nTrue\n"


def test_default_int_handler_raises_an_interrupt() -> None:
    source = """
Signal.getsignal(Signal.SIGINT).is_identical(Signal.default_int_handler).print()
Signal.default_int_handler(2, None)
"""
    with pytest.raises(Interrupted, match="KeyboardInterrupt"):
        Interpreter().run_source(source)
    assert signal.getsignal(signal.SIGINT) is signal.default_int_handler


def test_installing_default_int_handler_installs_python_s() -> None:
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    Interpreter().run_source("Signal.signal(Signal.SIGINT, Signal.default_int_handler)")
    assert signal.getsignal(signal.SIGINT) is signal.default_int_handler


def test_a_handler_python_installed_is_answered_as_a_block(
    capsys: pytest.CaptureFixture[str],
) -> None:
    seen: list[object] = []
    signal.signal(signal.SIGUSR2, lambda number, frame: seen.append((number, frame)))
    source = """
h = Signal.getsignal(Signal.SIGUSR2)
h.class_name().print()
h(Signal.SIGUSR2, None)
Signal.signal(Signal.SIGUSR2, h)
Signal.raise_signal(Signal.SIGUSR2)
"""
    assert _printed(source, capsys) == "block\n"
    assert seen == [(signal.SIGUSR2, None), (signal.SIGUSR2, None)]


def test_a_handler_that_fails_fails_the_program() -> None:
    source = """
Signal.signal(Signal.SIGUSR1, lambda signum, frame: ValueError("boom").raise_())
Signal.raise_signal(Signal.SIGUSR1)
"""
    assert "ValueError: boom" in _refusal(source)


@pytest.mark.parametrize("base", ["PermissionError", "ValueError", "TypeError"])
@pytest.mark.parametrize(
    "call",
    [
        "Time.sleep(3)",
        "Os.read(Os.pipe().at(0), 10)",
        'Subprocess.run(["sleep", "3"])',
    ],
)
def test_a_handler_s_error_reaches_the_program_as_raised(
    call: str, base: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # The call underneath catches Python's errors to word them as POOP does;
    # the program's own, raised by its handler, keeps its class and its cause.
    source = f"""
class Denied({base}):
    pass

Signal.signal(
    Signal.SIGALRM,
    lambda signum, frame: Denied("from handler").raise_from(KeyError("why")),
)
Signal.setitimer(Signal.ITIMER_REAL, 0.05)
Try(lambda: {call}).except_(
    Exception, lambda e: [e.kind().name(), e.message(), e.cause().message()].print()
).run()
"""
    assert _printed(source, capsys) == "Denied from handler why\n"


def test_a_timer_wakes_pause(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Signal.signal(Signal.SIGALRM, lambda signum, frame: "alarm".print())
Signal.setitimer(Signal.ITIMER_REAL, 0.01).class_name().print()
Signal.pause()
Signal.getitimer(Signal.ITIMER_REAL).at(0).print()
Signal.alarm(0).print()
"""
    assert _printed(source, capsys) == "tuple\nalarm\n0.0\n0\n"


def test_the_set_functions_answer_signals(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Signal.valid_signals().includes(Signal.SIGINT).print()
Signal.valid_signals().includes(Signal.SIGRTMAX).print()
Signal.pthread_sigmask(Signal.SIG_BLOCK, [Signal.SIGUSR1]).len().print()
Signal.raise_signal(Signal.SIGUSR1)
Signal.sigpending().includes(Signal.SIGUSR1).print()
Signal.sigwait([Signal.SIGUSR1]).print()
Signal.sigtimedwait([Signal.SIGUSR1], 0).print()
Signal.pthread_kill(Threading.get_ident(), Signal.SIGUSR1)
info = Signal.sigwaitinfo([Signal.SIGUSR1])
[[info.si_signo, info.class_name(), info.len()]].print()
Signal.pthread_sigmask(Signal.SIG_UNBLOCK, [Signal.SIGUSR1]).includes(Signal.SIGUSR1).print()
"""
    assert _printed(source, capsys) == (
        "True\nTrue\n0\nTrue\n10\nNone\n[10, 'struct_siginfo', 7]\nTrue\n"
    )


def test_strsignal_and_siginterrupt(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Signal.strsignal(Signal.SIGTERM).print()
Signal.strsignal(64).print()
Signal.siginterrupt(Signal.SIGUSR1, True).print()
Signal.siginterrupt(Signal.SIGUSR1, 0).print()
"""
    assert _printed(source, capsys) == ("Terminated\nReal-time signal 30\nNone\nNone\n")


def test_a_struct_siginfo_is_a_tuple_with_named_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
info = Signal.struct_siginfo([1, 2, 3, 4, 5, 6, 7])
[info].print()
[[info.si_signo, info.si_code, info.si_errno, info.si_pid]].print()
[[info.si_uid, info.si_status, info.si_band, info.at(0)]].print()
[[Signal.struct_siginfo.n_fields, info.n_sequence_fields, info.n_unnamed_fields]].print()
"""
    assert _printed(source, capsys) == (
        "struct_siginfo(si_signo=1, si_code=2, si_errno=3, si_pid=4, si_uid=5, "
        "si_status=6, si_band=7)\n[1, 2, 3, 4]\n[5, 6, 7, 1]\n[7, 7, 0]\n"
    )
    assert StructSiginfo._of(
        signal.struct_siginfo((1, 2, 3, 4, 5, 6, 7))
    ) == StructSiginfo(*[[Int(n) for n in range(1, 8)]])


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("Signal.signal(Signal.SIGKILL, Signal.SIG_IGN)", "OSError: Invalid argument"),
        (
            "Signal.signal(99999, Signal.SIG_IGN)",
            "ValueError: signal number out of range",
        ),
        ("Signal.getitimer(99)", "ItimerError: Invalid argument"),
        (
            "Signal.signal(Signal.SIGUSR1, 5)",
            "TypeError: #signal's handler must be Signal.SIG_IGN, Signal.SIG_DFL "
            "or a block taking the signal number and the frame, got an int",
        ),
        (
            "Signal.signal('x', 0)",
            "TypeError: #signal's signal number must be an int, got a str",
        ),
        (
            "Signal.set_wakeup_fd('x')",
            "TypeError: #set_wakeup_fd's fd must be an int, got a str",
        ),
        (
            "Signal.set_wakeup_fd(-1, warn_on_full_buffer='x')",
            "TypeError: #set_wakeup_fd's warn_on_full_buffer must be a bool, got a str",
        ),
        (
            "Signal.pidfd_send_signal(3, 0, 5)",
            "TypeError: #pidfd_send_signal's siginfo must be none, got an int",
        ),
        (
            "Signal.alarm(1.5)",
            "TypeError: #alarm's seconds must be an int, got a float",
        ),
        (
            "Signal.setitimer(0, 'x')",
            "TypeError: #setitimer expects a real number, got a str",
        ),
        (
            "Signal.siginterrupt(10, 'x')",
            "TypeError: #siginterrupt's flag must be true, false or an int, got a str",
        ),
        ("Signal.sigwait(5)", "TypeError: #sigwait expects a collection, got an int"),
        (
            "Signal.struct_siginfo(5)",
            "TypeError: struct_siginfo expects a tuple of seven ints, got an int",
        ),
        (
            "Signal.struct_siginfo([1])",
            "TypeError: struct_siginfo expects seven fields, got 1",
        ),
    ],
)
def test_refusals_are_poop_s(source: str, message: str) -> None:
    assert message in _refusal(source)


def test_a_handler_is_installed_from_the_main_thread_only(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
t = Threading.Thread(target=lambda: Try(lambda: Signal.signal(Signal.SIGUSR1, 0)).except_(ValueError, lambda e: e.print()).run())
t.start()
t.join()
"""
    assert _printed(source, capsys) == (
        "ValueError: signal only works in main thread of the main interpreter\n"
    )


def test_importing_signal_names_signal() -> None:
    with pytest.raises(ValidationError, match="signal is already in scope as Signal"):
        Interpreter().run_source("import signal")


def test_a_handler_installed_outside_python_is_none(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # CPython answers `None` for a handler C code installed; no signal is
    # certain to hold one, so the answer is stood in for.
    monkeypatch.setattr(signal, "getsignal", lambda _number: None)
    assert _printed("Signal.getsignal(Signal.SIGUSR1).print()", capsys) == "None\n"
