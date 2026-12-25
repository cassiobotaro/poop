# 316. A request handler's overrides are the ones the server calls

Date: 2026-12-25

## Status

Accepted

Amends [146. Http.server serves requests through a program's handler class](0146-http-server-serves-requests-through-a-program-s-handler-class.md)

Amends [175. Socketserver serves through a program's handler class](0175-socketserver-serves-through-a-program-s-handler-class.md)

## Context

ADR 146 sends a program's handler the `do_*` messages and the logging ones it overrides, and nothing else. Python's handler sends itself everything it does: `do_GET` asks `send_head`, which asks `translate_path`, `list_directory` and `guess_type`, and every response ends in `end_headers`. An override of any of these was accepted and never ran. A handler whose `list_directory` refuses the listing served it, and one whose `end_headers` adds a security header sent none.

ADR 146 also wrote its server and its handler beside `Socketserver`'s, which ADR 175 mirrored later. Python's are subclasses: `HTTPServer` is a `TCPServer` and `BaseHTTPRequestHandler` a `StreamRequestHandler`. So the hooks of ADR 240 (`verify_request`, `handle_error` and the rest) did not reach a program's web server either, a handler had no `server`, and its `timeout` was ignored.

## Decision

- `Http.server.HTTPServer` is a `Socketserver.TCPServer`, and `BaseHTTPRequestHandler` a `Socketserver.StreamRequestHandler`, with what each holds. Either server takes either kind of handler, as in Python.
- Every message a native handler sends itself reaches the program's override: the steps of a request, the response's, the logs', and `SimpleHTTPRequestHandler`'s `send_head`, `list_directory`, `translate_path`, `copyfile` and `guess_type`. The mirror's own method is Python's, so `super()` works as it does there.
- `setup`, `handle`, `finish`, `handle_one_request`, `parse_request`, `send_head`, `list_directory` and `copyfile` are messages a handler answers, as Python's are. `index_pages`, `extensions_map` and `default_content_type` are read off the class.
- `command`, `path`, `request_version` and `requestline` may be assigned, so a handler rewrites `path` before it lets `super().do_GET()` serve it.

## Consequences

- A handler written for Python's `http.server` runs unchanged.
- An override that never ran now does. A program that carries one sees its server change.
- `MessageClass` stays out.
