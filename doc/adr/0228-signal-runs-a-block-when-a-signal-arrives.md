# 228. Signal runs a block when a signal arrives

Date: 2026-12-12

## Status

Accepted

Amends [205. numbers, threading, inspect, wsgiref and turtle stay out](0205-numbers-threading-inspect-wsgiref-and-turtle-stay-out.md)

Amended by [236. KeyboardInterrupt is mirrored and reported](0236-keyboardinterrupt-is-mirrored-and-reported.md)

Amended by [245. The thread and descriptor reasons no longer hold](0245-the-thread-and-descriptor-reasons-no-longer-hold.md)

Amended by [355. A descriptor goes where Python takes one](0355-a-descriptor-goes-where-python-takes-one.md)

## Context

ADR 205 left `signal` out of POOP with `threading` and `multiprocessing`, because "POOP runs one program on one thread". On 2026-12-12 the project owner set a new rule: POOP behaves like Python, with stronger object-oriented elements, and the only legitimate restrictions are on introspection and the interpreter's internals, and asked for every restriction beyond those to be removed. ADR 227 brought threads in. A signal handler is a function the interpreter calls between two steps of the main thread, which is neither introspection nor an internal of the interpreter.

Python calls a handler with two arguments, the signal's number and the frame the signal interrupted. The frame is the interpreter's own object, the one ADR 190 keeps out of reach: from it a program walks to every global and every caller.

`signal` has no `__all__`. On Linux, Python 3.15's module holds the signals and the three enums, `signal`, `getsignal`, `raise_signal`, `strsignal`, `valid_signals`, `alarm`, `pause`, the interval timers, the thread masks, the waits, `struct_siginfo`, `ItimerError`, `NSIG`, `default_int_handler`, `set_wakeup_fd` and `pidfd_send_signal`. The last two take a file descriptor: `set_wakeup_fd` the one Python writes the signal's number to, and answers the one it replaced; `pidfd_send_signal` a descriptor of a process. A POOP program holds no descriptor: files are objects (ADR 111) and `Os` hands out none (ADR 195).

## Decision

`Signal` is injected into every program beside the other injected classes. It has no instances, and it holds every public name of Python's `signal` on the platform it runs on but `set_wakeup_fd` and `pidfd_send_signal`, under Python's names and with Python's parameters.

- `Signal.signal(signalnum, handler)` installs `handler`, a block, and answers the handler it replaced. Python calls the block on the main thread, as it calls a function, with the signal's number as an `int` and `None` where Python passes the frame. The handler is still called with two arguments, so a Python program's `lambda signum, frame: …` reads the same in POOP.
- `SIG_DFL` and `SIG_IGN`, or `0` and `1`, install the default and ignore a signal, as in Python. `Signal.default_int_handler` is a block that raises `KeyboardInterrupt`; installing it installs Python's own.
- `getsignal` and `signal` answer what was installed: the program's block, `SIG_DFL` or `SIG_IGN`, `default_int_handler`, `None` for a handler installed outside Python, and, for one Python code installed, a block that calls it with the number and `None`.
- `Signals`, `Handlers` and `Sigmasks` are POOP `IntEnum`s with the members CPython's have on that platform, aliases included, and each member is also an attribute of `Signal` under its own name, as in Python: `Signal.SIGTERM is Signal.Signals.SIGTERM`.
- `raise_signal`, `strsignal`, `valid_signals`, `alarm`, `pause`, `setitimer`, `getitimer`, `siginterrupt`, `pthread_kill`, `pthread_sigmask`, `sigpending`, `sigwait`, `sigwaitinfo` and `sigtimedwait` are messages of the class. A set of signals is a `set` of `Signals` members, and an `int` for a number with no member, as Python answers. `sigwaitinfo` and `sigtimedwait` answer a `struct_siginfo`, a `tuple` of seven ints with each field an attribute, as `Time.struct_time` is (ADR 141).
- `ItimerError` is a module mirror under `OSError`. `NSIG` and the three `ITIMER_*` are `int`s.

A refusal Python raises is raised as its mirror, worded as `Path` words an `OSError` (ADR 111): `signal number out of range`, `Invalid argument` for a signal that cannot be caught, and `signal only works in main thread of the main interpreter`. A handler that is neither a block nor `SIG_DFL` or `SIG_IGN` is refused in POOP's words, naming the message.

An error a handler raises surfaces in the main thread where the signal arrived, as in Python, and ends the program with the uncaught report (ADR 93) unless a `Try` there catches it. `KeyboardInterrupt` stays unmirrored: it stops the program, as an interrupt does.

## Consequences

- `import signal` is answered with `import is forbidden — signal is already in scope as Signal, as in Signal.signal(Signal.SIGTERM, lambda signum, frame: "bye".print())`. The general sentence lists `Signal`.
- A program's own class named `Signal` is refused as a shadow of an injected name.
- A handler cannot see the frame it interrupted. A Python program that reads its `frame` argument has no POOP equivalent; one that ignores it, which is most of them, reads the same.
- The members a program sees depend on the platform, as in Python: `SIGRTMIN` exists on Linux, not on macOS.
- `tests/test_types/test_signal.py` holds `Signal` to the module's public names minus `set_wakeup_fd` and `pidfd_send_signal`, and restores every handler, the timer and the mask after each test.
