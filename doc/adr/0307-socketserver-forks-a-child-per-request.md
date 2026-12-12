# 307. Socketserver forks a child per request

Date: 2026-12-12

## Status

Accepted

Amends [255. Socketserver serves through a program's handler class](0255-socketserver-serves-through-a-program-s-handler-class.md)

## Context

`Socketserver` left out `ForkingMixIn` and the four forking servers, `ForkingTCPServer`, `ForkingUDPServer`, `ForkingUnixStreamServer` and `ForkingUnixDatagramServer`, because they start a process per request and POOP started no process (ADR 255).

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. POOP starts processes now, through `Subprocess` and `Os.fork` (ADRs 305 and 306), and a child that handles one request reaches nothing a thread does not.

## Decision

`Socketserver` answers `ForkingMixIn`, `ForkingTCPServer`, `ForkingUDPServer`, `ForkingUnixStreamServer` and `ForkingUnixDatagramServer`.

- The four servers take `(server_address, RequestHandlerClass, bind_and_activate=True)` and answer what every server answers (ADR 255). Each is a subclass of `ForkingMixIn` and of the server it forks for, as in Python.
- A program composes `ForkingMixIn` with a server by inheritance, `class S(Socketserver.ForkingMixIn, Socketserver.TCPServer)`. The server builds Python's class with `socketserver.ForkingMixIn` in front of it, so `socketserver` forks a child per request, runs the program's handler there, and ends the child when the handler returns, as in Python.
- `max_children` joins the settings a program's server class may set, beside `block_on_close`, which makes `server_close` wait for the children.

`ThreadingMixIn` stays out, as ADR 255 has it: the threading servers are mirrored already composed.

## Consequences

- What a handler prints in a forked child goes to the process's standard output, as in Python; a test reads the client's reply instead.
- A program whose own threads are running when the server forks gets Python's `DeprecationWarning` about forking a multi-threaded process.
- `tests/test_types/test_socketserver.py` holds `Socketserver` to `socketserver.__all__` less `ThreadingMixIn`, and serves a request in a child on the loopback address and on a Unix socket.
