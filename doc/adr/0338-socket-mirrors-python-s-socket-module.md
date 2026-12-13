# 338. Socket mirrors Python's socket module

Date: 2026-12-13

## Status

Accepted

Amends [255. Socketserver serves through a program's handler class](0255-socketserver-serves-through-a-program-s-handler-class.md)

## Context

A POOP program reached the network only through the protocols mirrored on top of it, `Urllib`, `Http`, `Smtplib` and the rest, and served it only through `Socketserver`, whose handler was handed a `socket` that answered six messages and could not be built. A Python program that opens a connection of its own, speaks a protocol none of those mirrors, or sends a datagram had no POOP form: `import socket` was refused with the general sentence.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

`Socket` is an injected class mirroring `socket`, built as `Os`'s rest is (ADR 331), and `import socket` is refused in favour of it.

- Every function in the module's `__all__` is Python's own, sent through one bridge: a POOP argument is handed to the native as the value it wraps, the answer comes back as the POOP value for it, an `OSError` is raised as its mirror, and a kind the native refuses is refused in POOP's words, naming the message and what it was sent.
- `AddressFamily`, `SocketKind`, `MsgFlag` and `AddressInfo` are POOP enums with CPython's members, and each constant that is one of their members is that member; the other constants hold Python's values.
- `Socket.socket` is the class `Socketserver` hands a handler, which a program now also builds, as Python's `socket.socket` is built. It answers every message Python's socket answers through the same bridge, keeps the six written by hand with their refusals, answers `makefile` with a `File`, fills a program's `bytearray` in `recv_into`, prints as Python's prints, and is closed by `With`.
- `error` and `timeout` are the `OSError` and `TimeoutError` mirrors, as Python's are those classes, and `gaierror` and `herror` are mirrors of their own.
- `CAPI`, the capsule C extensions read, stays out with the interpreter's other internals.

## Consequences

A Python client, server or datagram program carries over to POOP with `Socket`. A `Socketserver` handler's `request` answers every message of a socket. A socket prints as Python's, `<socket.socket fd=… family=… …>`, in place of the `<socket>` it printed before.
