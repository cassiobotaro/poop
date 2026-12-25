"""The threads a program starts, and the wait for them when it ends.

Apart from `threading_`, which builds the whole mirror of `threading`: the
executor waits at the end of every program, and most name no `Threading`
(`doc/adr/0325-a-mirrored-module-is-loaded-by-the-program-that-names-it.md`).
"""

import threading


class ProgramThread(threading.Thread):
    """A native thread a program started, told from the interpreter's own."""


def wait_for_threads() -> None:
    """Join every thread a program started that is not a daemon.

    A Python program ends when its last thread that is not a daemon ends, and
    the interpreter waits for them before it exits; the executor sends this
    when a program's own code is done, so those threads run under the
    program's recursion limit too. A thread may start another, so the list is
    read again until none is left.
    """
    current = threading.current_thread()
    while True:
        pending = [
            native
            for native in threading.enumerate()
            if isinstance(native, ProgramThread)
            and not native.daemon
            and native is not current
        ]
        if not pending:
            return
        for native in pending:
            native.join()
