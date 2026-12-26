# 175. Socketserver serves through a program's handler class

Date: 2026-12-08

## Status

Accepted

Amends [146. Http.server serves requests through a program's handler class](0146-http-server-serves-requests-through-a-program-s-handler-class.md)

Amended by [211. Shutdown is refused where it would wait forever](0211-shutdown-is-refused-where-it-would-wait-forever.md)

Amended by [224. Socketserver forks a child per request](0224-socketserver-forks-a-child-per-request.md)

Amended by [240. A server's hooks reach the program's overrides](0240-a-server-s-hooks-reach-the-program-s-overrides.md)

Amended by [255. Socket mirrors Python's socket module](0255-socket-mirrors-python-s-socket-module.md)

Amended by [316. A request handler's overrides are the ones the server calls](0316-a-request-handler-s-overrides-are-the-ones-the-server-calls.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

## Context

ADR 146 let a program serve HTTP by subclassing `Http.server.BaseHTTPRequestHandler`. A program that serves another protocol, over TCP, UDP or a Unix socket, reaches for `socketserver`, which `http.server` is built on, and `import socketserver` is refused (ADR 9). The project owner chose network access as in Python (ADR 139).

A Python program subclasses `BaseRequestHandler`, `StreamRequestHandler` or `DatagramRequestHandler` and defines `handle`, and sometimes `setup` and `finish`. A handler reads `self.request`: for a stream, the connected socket; for a datagram, a tuple of the data and the server's socket. POOP has no `socket` type, and a program cannot open a connection of its own.

`socketserver.__all__` also holds the forking servers, which start a process per request, and `ThreadingMixIn` and `ForkingMixIn`, which a Python class composes with a server by multiple inheritance. POOP starts no process. A server's settings, `allow_reuse_address`, `request_queue_size`, `daemon_threads` and the rest, are class attributes a Python program sets in a subclass.

## Decision

`Socketserver` is injected into every program beside the other injected classes. It has no instances.

- `TCPServer`, `UDPServer`, `ThreadingTCPServer`, `ThreadingUDPServer`, `UnixStreamServer`, `UnixDatagramServer`, `ThreadingUnixStreamServer` and `ThreadingUnixDatagramServer` take `(server_address, RequestHandlerClass, bind_and_activate=True)`, and listen as soon as they are built, as Python's do. An internet address is a `(str, int)` tuple; a Unix one is a `str`, a `bytes` or a `Path`. `BaseServer` is their parent and refuses to be built.
- A program's subclass of a server may set `allow_reuse_address`, `allow_reuse_port`, `request_queue_size`, `timeout`, `max_packet_size`, `daemon_threads` and `block_on_close`; the server copies them onto a subclass of Python's, as ADR 146 copies a handler's settings.
- A server answers `serve_forever`, `handle_request`, `shutdown`, `server_close`, `server_bind`, `server_activate` and `fileno`; `server_address` and `timeout` are attributes. `With` closes it.
- A program subclasses `BaseRequestHandler`, `StreamRequestHandler` or `DatagramRequestHandler`, and hands the class to a server, as ADR 146 has it for HTTP. The native handler sends `setup`, `handle` and `finish` to an instance of the program's class; the mirror's own `setup` and `finish` are Python's, so an override that does not call them leaves `rfile` and `wfile` unopened, as in Python.
- A handler reads `request`, `client_address` and `server` as attributes; a stream handler also `rfile`, `wfile` and `connection`, and a datagram handler `packet`, `socket`, `rfile` and `wfile`. A stream's `request` and `connection` are a `socket`, a POOP type a program cannot build, answering `recv`, `send`, `sendall`, `sendto`, `getpeername` and `getsockname`; a datagram's `request` is a `(bytes, socket)` tuple.

Left out: `ForkingMixIn` and the four forking servers, which start processes; `ThreadingMixIn`, whose servers are mirrored already composed; and a server's overridable hooks (`verify_request`, `process_request`, `handle_error`, `handle_timeout`, `service_actions`), which Python calls on the native server.

## Consequences

- `import socketserver` is answered with `import is forbidden — socketserver is already in scope as Socketserver, as in class Echo(Socketserver.StreamRequestHandler)`. The general sentence lists `Socketserver`.
- A POOP program serves any protocol, with no guard, on any address or path the user running it may bind.
- `socket` is a POOP type for a connection a server accepted; it is not the `socket` module, and opens nothing.
- An error raised inside `handle` is printed by the server to standard error, as in Python, and does not reach the program, as ADR 146 has it for HTTP.
- `tests/test_types/test_socketserver.py` holds `Socketserver` to `socketserver.__all__` less the forking servers and the mixins, and serves clients on the loopback address and on Unix sockets.
