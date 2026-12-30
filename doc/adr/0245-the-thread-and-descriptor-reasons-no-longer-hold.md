# 245. The thread and descriptor reasons no longer hold

Date: 2026-12-13

## Status

Accepted

Amends [128. Async exposes tasks, primitives and queues](0128-async-exposes-tasks-primitives-and-queues.md)

Amends [204. Mmap maps a file opened as bytes](0204-mmap-maps-a-file-opened-as-bytes.md)

Amends [228. Signal runs a block when a signal arrives](0228-signal-runs-a-block-when-a-signal-arrives.md)

Amends [229. Multiprocessing runs a block in a forked process](0229-multiprocessing-runs-a-block-in-a-forked-process.md)

Amended by [355. A descriptor goes where Python takes one](0355-a-descriptor-goes-where-python-takes-one.md)

## Context

Four ADRs left names out for reasons that later ADRs made untrue.

- ADR 128 left out `to_thread`, `run_coroutine_threadsafe` and `wrap_future` because the interpreter kept no per-thread state, and the streams, servers and subprocesses because they reach the network and other programs. ADR 227 runs a program's blocks on threads, and ADRs 194, 223 and 224 run other programs and serve the network.
- ADRs 204, 228 and 229 left out `mmap`'s descriptor argument, `set_wakeup_fd`, `pidfd_send_signal`, a connection's `fileno` and a process's `sentinel` because a POOP program holds no file descriptor. ADR 218's `Tempfile.mkstemp` and ADR 223's `Os.open`, `Os.pipe` and `Os.fdopen` hand one out.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. A name left out for a reason that no longer holds reads as a decision when it is a gap.

## Decision

- The reasons above no longer hold. The names they covered stay unmirrored for now, as gaps that a later ADR may fill, not as decisions.
- The reasons that still hold stand: `TaskGroup` raises an `ExceptionGroup`, which POOP does not mirror, and `except*` is refused (ADR 9); the event loop and the call graph hand out the loop and the frames of running coroutines (ADR 76).
- MIGRATION.md says these names are not mirrored yet, without the old reasons.

## Consequences

- Nothing a program can do changes.
- Mirroring `to_thread`, the streams, the descriptor calls of `Signal` and `Multiprocessing`, or `Mmap.mmap` from a descriptor is open work under the owner's rule.
