# 354. Async holds asyncio's streams and servers

Date: 2026-12-13

## Status

Accepted

Amends [140. Async exposes tasks, primitives and queues](0140-async-exposes-tasks-primitives-and-queues.md)

## Context

ADR 140 left the streams and servers out of `Async` because they reach the network and a stream is read with `async for`, which was refused. ADR 328 found that the network reason no longer holds: `Socket`, `Http`, `Socketserver` and the mail clients reach the network with no sandbox. ADR 350 gives `async for` a POOP spelling, `.do(lambda value: …)` and `Async.for_each`. The owner asked that every restriction going past Python's be removed.

## Decision

- `Async.open_connection(host, port, *, limit, ssl)` and `Async.open_unix_connection(path, *, limit)` answer a coroutine of a `(reader, writer)` tuple.
- `Async.start_server(client_connected_cb, host, port, *, limit, ssl)` and `Async.start_unix_server(client_connected_cb, path, *, limit)` answer a coroutine of a `Server`. The block gets each client's reader and writer; when it answers a coroutine, `asyncio` runs it as a task, as it runs an async callback.
- `StreamReader` answers `read`, `readline`, `readexactly`, `readuntil` and `at_eof`, and walks its lines with `do`, `Async.for_each` or a program's own `__aiter__`.
- `StreamWriter` answers `write`, `writelines`, `drain`, `write_eof`, `can_write_eof`, `close`, `is_closing`, `wait_closed` and `get_extra_info`. `get_extra_info` answers the addresses and the peer's certificate, and refuses the transport's own objects (`socket`, `sslcontext`, `ssl_object`, `pipe`, `subprocess`), which belong to the event loop.
- `Server` answers `close`, `close_clients`, `abort_clients`, `is_serving`, `start_serving`, `serve_forever` and `wait_closed`, is entered with `AsyncWith`, and its `sockets` answers each socket's address, which is what a program reads from Python's sockets.
- `IncompleteReadError`, an `EOFError` with `partial` and `expected`, and `LimitOverrunError`, with `consumed`, are attributes of `Async`. An `OSError` is raised as its mirror, as `Path`'s are.
- `ssl` takes an `Ssl` context (ADR 276).
- The three classes have no constructor, as Python's are made by the functions above. The low-level transports and protocols stay hidden with the event loop under ADR 140.

## Consequences

- A Python program that serves or reads a TCP or Unix connection with `asyncio` has a POOP spelling.
- `asyncio`'s subprocesses are the part of ADR 140's list still left out.
