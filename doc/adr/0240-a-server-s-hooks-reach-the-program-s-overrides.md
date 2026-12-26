# 240. A server's hooks reach the program's overrides

Date: 2026-12-13

## Status

Accepted

Amends [175. Socketserver serves through a program's handler class](0175-socketserver-serves-through-a-program-s-handler-class.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

## Context

ADR 175 left out a server's overridable hooks, `verify_request`, `process_request`, `handle_error`, `handle_timeout` and `service_actions`, because Python calls them on the native server. A POOP program could still define them in its subclass of a server, and nothing refused the definition: the native server called its own hook, and the program's was never run. A `verify_request` that returned `False` let every client through, and a `handle_error` never saw an error.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. A Python server's subclass overrides these hooks to filter clients, log errors and act between requests.

## Decision

A native server sends each hook that the program's server class overrides to the program's server: `server_bind`, `server_activate`, `verify_request`, `process_request`, `finish_request`, `handle_error`, `shutdown_request`, `close_request`, `handle_timeout` and `service_actions`.

- The server builds its native class with a method for each hook a class of the program defines, not a mirror. That method hands the hook a request as a handler reads one, a `socket` or a `(bytes, socket)` tuple, and a client address as a handler reads one. `verify_request`'s answer goes back to the native server as a `bool`.
- The mirror's own hooks are Python's, run past the program's overrides, so `super().verify_request(request, client_address)` does what Python's does. A hook refuses a request that is not one the server handed.
- A server binds and activates itself once its native server knows the program's server, so an override of `server_bind` or `server_activate` is the one that runs. When either fails, the server closes itself through `server_close`, as Python's `__init__` does, and `With` closes it the same way, so an override of `server_close` runs too.

## Consequences

- A program's `verify_request`, `handle_error` and the other hooks run when Python's would, with POOP values.
- A server's native class is always a class of its own, even with no mixin and no setting.
- `tests/test_types/test_socketserver.py` serves clients through overridden hooks, a refused request, a handler's error reaching `handle_error`, a timeout reaching `handle_timeout`, and a failed bind that closes the server.
