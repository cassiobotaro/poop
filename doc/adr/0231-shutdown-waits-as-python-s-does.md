# 231. Shutdown waits as Python's does

Date: 2026-12-12

## Status

Accepted

Supersedes [211. Shutdown is refused where it would wait forever](0211-shutdown-is-refused-where-it-would-wait-forever.md)

## Context

ADR 211 refused `shutdown` on the servers of `Http.server`, `Socketserver` and `Xmlrpc.server` in the two places where Python's waits forever: with no `serve_forever` running, and from a handler inside the `serve_forever` it waits on. The reason was that POOP had no threads (ADR 128), so those were the only two places a program could send it, and a program could never stop its own `serve_forever`.

On 2026-12-12 the project owner set a new rule: POOP behaves like Python, with stronger object-oriented elements, and the only legitimate restrictions are on introspection and the interpreter's internals, and asked for every restriction beyond those to be removed. ADR 227 brought threads in through `Threading`. A program can now run `serve_forever` on a `Threading.Thread` and send `shutdown` from another, which is the use Python's documentation gives. The refusal also turned away a `shutdown` sent just before the serving thread's loop had started, which Python's answers once that loop starts and stops.

## Decision

`shutdown` on any of the three servers is Python's: it asks the `serve_forever` loop to stop and waits until it has. Both `RuntimeError`s of ADR 211 are removed, and so is the record of which thread serves which server in `poop/types/_network.py`.

As in Python, `shutdown` sent with no `serve_forever` to stop, or from a handler inside the loop it waits on, waits forever.

The `Threading` servers (`ThreadingTCPServer`, `ThreadingUDPServer`, the two `ThreadingUnix` servers, `ThreadingHTTPServer` and `ThreadingHTTPSServer`) answer each request on a thread of their own, as Python's do, and stop the same way.

## Consequences

- A program serves on a thread and stops its server with `shutdown`, as a Python program does.
- A program that sends `shutdown` where nothing can stop hangs, where it used to get an error it could catch.
- `tests/test_types/test_http_server.py` holds every kind of server to stopping when a `Threading.Thread` serves it, and a `ThreadingHTTPServer` to answering requests made at the same time; `tests/test_types/test_socketserver.py` and `tests/test_types/test_xmlrpc.py` hold the `ThreadingTCPServer` and `SimpleXMLRPCServer` to serving until shut down.
