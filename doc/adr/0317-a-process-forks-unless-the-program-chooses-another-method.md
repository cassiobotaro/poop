# 317. A process forks unless the program chooses another method

Date: 2026-12-13

## Status

Accepted

Amends [312. Multiprocessing runs a block in a forked process](0312-multiprocessing-runs-a-block-in-a-forked-process.md)

## Context

ADR 312 kept Python's default start method: "forkserver" on Linux since Python 3.14, and "spawn" on macOS. Both send the child its target pickled, and a block does not pickle, so a program that never named a method could not start a process at all. `Multiprocessing.Process(target=lambda: "hi".print()).start()` failed with `PicklingError` on every platform POOP runs on, where the same program in Python, with a function in place of the block, runs its target in a child.

The project's rule is that POOP behaves like Python. A Python program that starts a process without choosing a method works, so the POOP program should too. The default method is a means to that end in Python, not an answer programs rely on.

## Decision

When the program has chosen no start method, POOP fixes "fork" at the moments Python fixes its platform's default: when a `Multiprocessing.Process` starts, when a queue, pipe or lock is built in the default context, and when `get_context()` or `get_start_method()` is sent with no method. A method the program set with `set_start_method` is kept, and a "spawn" or "forkserver" process still refuses a block as ADR 312 says. Where the system has no "fork", as on Windows, the platform's default is kept.

`get_start_method(allow_none=True)` answers none until a method is fixed, as Python's does.

## Consequences

- A program that never names a method runs its blocks in child processes.
- `Multiprocessing.get_start_method()` answers `fork` where Python answers `forkserver` or `spawn`. That one answer differs from Python's so that every program that starts a process can run.
- A `set_start_method` without `force` after the first use raises `context has already been set`, as Python's does after its default is fixed.
- Python warns that forking a process that runs threads can deadlock the child, and macOS's own libraries are not safe across a fork. Both hold for a POOP program, since its fork is Python's.
