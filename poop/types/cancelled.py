"""The mirror of `asyncio.CancelledError`, the one builtin mirror not built in.

A program writes `CancelledError` bare, as it writes `ValueError`
(`doc/adr/0081-cancellederror-is-mirrored-as-a-second-root.md`), but CPython
defines it in `asyncio`, which loads sockets, TLS and subprocesses. It is built
apart from `exceptions`, so a program that cancels nothing does not load them
(`doc/adr/0325-a-mirrored-module-is-loaded-by-the-program-that-names-it.md`).
"""

import asyncio

from poop.types.exceptions import module_mirror

# Under the root: CPython derives it from `BaseException`, not `Exception`, so
# `except_(Exception, …)` does not catch a cancellation. `Async.timeout` raises
# its `TimeoutError` from one, which is how it reaches a program, as the cause
# of the timeout.
CancelledError = module_mirror(asyncio.CancelledError, "BaseException")
