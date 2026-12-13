# 355. Async holds asyncio's subprocesses

Date: 2026-12-13

## Status

Accepted

Amends [140. Async exposes tasks, primitives and queues](0140-async-exposes-tasks-primitives-and-queues.md)

## Context

ADR 140 left `asyncio`'s subprocesses out because they run other programs. ADR 328 found that this reason no longer holds: `Subprocess` and `Os` run other programs with no sandbox (ADRs 277, 305 and 306). ADR 354 mirrors the streams a subprocess's pipes are made of. The owner asked that every restriction going past Python's be removed.

## Decision

- `Async.create_subprocess_exec(program, *args, stdin, stdout, stderr, limit, **kwds)` and `Async.create_subprocess_shell(cmd, stdin, stdout, stderr, limit, **kwds)` answer a coroutine of a `Process`.
- `Popen`'s keywords are converted as `Subprocess`'s are. `text`, `universal_newlines`, `encoding`, `errors` and `bufsize` are refused with `ValueError` unless they keep the value `asyncio` requires, since the pipes carry bytes, and `shell` is refused, as `asyncio` refuses it.
- `Process` answers `pid`, `returncode`, `stdin` (a `StreamWriter`), `stdout` and `stderr` (`StreamReader`s), `wait`, `communicate(input)`, `send_signal`, `terminate` and `kill`, and has no constructor.
- `Async.subprocess` is `asyncio.subprocess`: `PIPE`, `STDOUT`, `DEVNULL` and `Process`.
- A program that cannot be found raises `FileNotFoundError`, as `Subprocess` does.

## Consequences

- Every part of `asyncio` that ADR 140 left out is now mirrored except the event loop, its policies, transports and protocols, the call graph and `timeout_at`, which hand out the loop or read its clock.
