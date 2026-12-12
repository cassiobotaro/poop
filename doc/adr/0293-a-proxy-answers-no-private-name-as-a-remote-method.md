# 293. A proxy answers no private name as a remote method

Date: 2026-12-12

## Status

Accepted

Amends [256. Xmlrpc is an injected class holding client and server](0256-xmlrpc-is-an-injected-class-holding-client-and-server.md)

## Context

A `ServerProxy`, a remote method and a `MultiCall` answer a message they do not understand by naming the server's method (ADR 256). Each does it in `does_not_understand`, which reads the name off the native proxy with `getattr`.

`does_not_understand` is a public message. A program can send it with any string, and a string reaches no validator: `no_private_attribute` refuses `._x` and `no_dunder_attribute` refuses `.__x__`, but neither reads a `Str` argument. `Object.__getattr__` keeps dunders from the hook, but a direct send never goes through `__getattr__`. So `proxy.does_not_understand("__init__")` answered the native proxy's bound `__init__`, a second send its `__globals__`, and a call on that `get` any module `xmlrpc.client` imports. `gzip` holds `os`, and `os.system` ran a shell command. That is the `open`, `os.system` and `__import__` ADR 40 and ADR 278 keep out.

Python's own `SimpleXMLRPCServer` dispatches no method whose name starts with `_` (`resolve_dotted_attribute`), so no server POOP talks to through `xmlrpc.server` answers one.

## Decision

`does_not_understand` on a `ServerProxy`, a remote method and a `MultiCall` refuses a name that starts with `_`, as `Object` refuses a message it does not understand: `ServerProxy does not understand #__init__`. Every other name is still the server's method.

## Consequences

- A program cannot reach the native proxy's attributes through the hook.
- A remote method whose name starts with `_` cannot be called through a proxy. Python's server would refuse it anyway.
- `tests/test_types/test_xmlrpc.py` holds the three receivers to the refusal.
