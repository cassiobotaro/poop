# 328. The thread and descriptor reasons no longer hold

Date: 2026-12-13

## Status

Accepted

Amends [140. Async exposes tasks, primitives and queues](0140-async-exposes-tasks-primitives-and-queues.md)

Amends [287. Mmap maps a file opened as bytes](0287-mmap-maps-a-file-opened-as-bytes.md)

Amends [311. Signal runs a block when a signal arrives](0311-signal-runs-a-block-when-a-signal-arrives.md)

Amends [312. Multiprocessing runs a block in a forked process](0312-multiprocessing-runs-a-block-in-a-forked-process.md)

## Context

Four ADRs left names out for reasons that later ADRs made untrue.

- ADR 140 left out `to_thread`, `run_coroutine_threadsafe` and `wrap_future` because the interpreter kept no per-thread state, and the streams, servers and subprocesses because they reach the network and other programs. ADR 310 runs a program's blocks on threads, and ADRs 277, 306 and 307 run other programs and serve the network.
- ADRs 287, 311 and 312 left out `mmap`'s descriptor argument, `set_wakeup_fd`, `pidfd_send_signal`, a connection's `fileno` and a process's `sentinel` because a POOP program holds no file descriptor. ADR 301's `Tempfile.mkstemp` and ADR 306's `Os.open`, `Os.pipe` and `Os.fdopen` hand one out.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. A name left out for a reason that no longer holds reads as a decision when it is a gap.

## Decision

- The reasons above no longer hold. The names they covered stay unmirrored for now, as gaps that a later ADR may fill, not as decisions.
- The reasons that still hold stand: `TaskGroup` raises an `ExceptionGroup`, which POOP does not mirror, and `except*` is refused (ADR 9); the event loop and the call graph hand out the loop and the frames of running coroutines (ADR 76).
- MIGRATION.md says these names are not mirrored yet, without the old reasons.

## Consequences

- Nothing a program can do changes.
- Mirroring `to_thread`, the streams, the descriptor calls of `Signal` and `Multiprocessing`, or `Mmap.mmap` from a descriptor is open work under the owner's rule.
