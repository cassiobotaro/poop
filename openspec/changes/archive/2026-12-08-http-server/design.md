# Design

The decision, its alternatives and its consequences are ADR 200
(`doc/adr/0200-http-server-serves-requests-through-a-program-s-handler-class.md`).
This file keeps what is specific to the change.

## 1. The native handler

`_native_handler(poop_class)` builds a subclass of the class's
`_native_base` (Python's `BaseHTTPRequestHandler` or
`SimpleHTTPRequestHandler`) with:

- the six class settings, read off the POOP class's MRO dicts, since a POOP
  class refuses an instance message sent to the class;
- an `__init__` that pairs the native handler with `poop_class._of(self)`
  before Python's `__init__` handles the request, passing `directory` to
  `SimpleHTTPRequestHandler`;
- one `do_*` per name the POOP class's MRO defines, sending it to the
  instance;
- `log_message`, `log_request`, `log_error` and `version_string` sent to the
  instance when the POOP class overrides them, with Python's own kept as
  `<name>_native` for the POOP base class to call.

## 2. Serving without threads

The tests build a server, send a request with `Http.client`, and call
`handle_request`: the request waits in the listening socket's queue. The
wording sweep never sends `serve_forever`, which blocks.
