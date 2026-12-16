# 211. Shutdown is refused where it would wait forever

Date: 2026-12-12

## Status

Superseded by [231. Shutdown waits as Python's does](0231-shutdown-waits-as-python-s-does.md)

Amends [146. Http.server serves requests through a program's handler class](0146-http-server-serves-requests-through-a-program-s-handler-class.md)

Amends [175. Socketserver serves through a program's handler class](0175-socketserver-serves-through-a-program-s-handler-class.md)

Amends [176. Xmlrpc is an injected class holding client and server](0176-xmlrpc-is-an-injected-class-holding-client-and-server.md)

## Context

The servers of `Http.server`, `Socketserver` and `Xmlrpc.server` answer `shutdown` (ADRs 146, 175 and 176), and each sent it straight to Python's. `socketserver.BaseServer.shutdown` asks the `serve_forever` loop to stop and waits until it has. Python's documentation says it must be called while `serve_forever` runs in another thread, or it deadlocks.

POOP has no threads (ADR 128). A program can send `shutdown` in only two places, and Python's waits forever in both:

- With no `serve_forever` running: before it starts, after it ends, or around `handle_request`. Nothing will ever stop, so the wait never ends.
- From a handler, inside the `serve_forever` it waits on. The loop cannot stop while the handler waits.

A hang reports nothing: the program stops answering and has to be killed. `Queue`'s `join` refuses a wait that could only last forever (ADR 201).

## Decision

`shutdown` on any of the three servers is refused with a `RuntimeError` in both cases, where Python's would hang:

- `#shutdown would wait forever: serve_forever is not running, so there is nothing to stop — send server_close to release the server`
- `#shutdown would wait forever: it was sent from inside the serve_forever it waits on, which cannot stop while it waits`

Sent from another thread while `serve_forever` runs, which only Python code around POOP can do, it stops the loop as Python's does. Each server's `serve_forever` records the thread running it, in `poop/types/_network.py`, and `shutdown` reads that record.

## Consequences

- A program that sent `shutdown` to end a server now gets an error it can catch with `Try`, where it used to hang.
- A program still cannot stop its own `serve_forever`. It serves with `handle_request` when it needs to stop.
- `tests/test_types/test_http_server.py` holds the three servers to the first refusal, and `tests/test_types/test_xmlrpc.py` holds the second.
