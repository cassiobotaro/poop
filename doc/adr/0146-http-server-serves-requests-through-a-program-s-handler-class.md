# 146. Http.server serves requests through a program's handler class

Date: 2026-12-08

## Status

Accepted

Amends [139. Urllib.request reaches the network as Python does](0139-urllib-request-reaches-the-network-as-python-does.md)

Amends [140. Http is an injected class holding client and cookies](0140-http-is-an-injected-class-holding-client-and-cookies.md)

Amended by [175. Socketserver serves through a program's handler class](0175-socketserver-serves-through-a-program-s-handler-class.md)

Amended by [193. Ssl is an injected class mirroring the verifying part of ssl](0193-ssl-is-an-injected-class-mirroring-the-verifying-part-of-ssl.md)

Amended by [211. Shutdown is refused where it would wait forever](0211-shutdown-is-refused-where-it-would-wait-forever.md)

Amended by [316. A request handler's overrides are the ones the server calls](0316-a-request-handler-s-overrides-are-the-ones-the-server-calls.md)

## Context

ADR 139 let a program reach the network and serve nothing; ADR 140 left `http.server` to a decision of its own. The project owner asked for every module not yet requested, with network access as in Python.

A Python program serves requests by subclassing `BaseHTTPRequestHandler` and defining `do_GET`, `do_POST` and their siblings. The server builds one handler per request, passing it the socket, the client's address and itself, and calls the `do_*` method named by the request's command. The handler reads the request off attributes Python sets as it parses (`path`, `headers`, `rfile`) and reads its settings off its own class (`server_version`, `protocol_version`). A POOP class cannot be handed to the native server as it is: its instances wrap POOP values, and Python's handler is a native object reading raw ones.

`HTTPSServer` and `ThreadingHTTPSServer` take an `ssl` context, which POOP does not mirror. A program cannot start a thread either (ADR 128), so a program that serves forever serves only.

## Decision

`Http.server` is an attribute of `Http`, a class with no instances, holding `HTTPServer`, `ThreadingHTTPServer`, `BaseHTTPRequestHandler` and `SimpleHTTPRequestHandler`.

A program subclasses `BaseHTTPRequestHandler` or `SimpleHTTPRequestHandler` as in Python, and hands the class to a server. The server builds, once per class, a subclass of Python's handler that copies the class's settings, and builds a native handler per request as Python does; each native handler is paired with an instance of the program's class, made without a constructor, and every `do_*` method the class answers is sent to that instance. `log_message`, `log_request`, `log_error` and `version_string` overridden in the class are the ones the server calls. The instance reads the request as attributes (ADR 114): `command`, `path`, `request_version`, `requestline`, `headers` (an `HTTPMessage`), `client_address`, `close_connection`, and `rfile` and `wfile`, binary `File`s. Its methods are Python's, under their names.

A handler class cannot be built by a program: `BaseHTTPRequestHandler()` is refused, since only a server holds a request. `SimpleHTTPRequestHandler` serves its class attribute `directory`, as Python's takes it through `functools.partial`.

A server listens as soon as it is built, as Python's does, and answers `serve_forever`, `handle_request`, `shutdown`, `server_close`, `fileno` and its address as attributes. `HTTPSServer` and `ThreadingHTTPSServer` are not mirrored.

## Consequences

- A POOP program serves HTTP, with no guard, on any address the user running it may bind.
- A program can answer its own request: a client's request waits in the socket's queue until `handle_request` serves it, which is how the tests run with no thread.
- Python's default `log_message` formats its arguments with `%`, which POOP's `str` does not answer; an override reads its `args` as a `tuple`.
- An error raised inside `do_GET` is printed by the server to standard error and the connection is closed, as in Python; it does not reach the program.
- `Http.server` holds no HTTPS server until `ssl` is mirrored.
