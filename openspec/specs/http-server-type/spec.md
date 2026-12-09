# http-server-type Specification

## Purpose

What `Http.server` answers: its servers, and the handler classes a program subclasses to answer requests.

## Requirements

### Requirement: Http.server is an attribute of Http
`Http.server` SHALL be an attribute of `Http`, a class with no instances,
holding `HTTPServer`, `ThreadingHTTPServer`, `HTTPSServer`,
`ThreadingHTTPSServer`, `BaseHTTPRequestHandler` and
`SimpleHTTPRequestHandler`.

#### Scenario: A name
- **WHEN** a program runs `Http.server.name().print()`
- **THEN** it prints `Http.server`

#### Scenario: Instantiating it
- **WHEN** a program runs `Http.server()`
- **THEN** a `TypeError` is raised whose sentence begins `Http.server has no instances`

### Requirement: A program's handler class answers requests
A server SHALL build, for each request, an instance of the program's
subclass of `BaseHTTPRequestHandler`, send it the `do_*` message the
request's command names, and answer `501` when the class lacks it.

#### Scenario: A GET
- **WHEN** a program's handler answers `do_GET` with `200` and the path, and the program serves a `GET /a` with `handle_request`
- **THEN** the response's status is `200` and its body is the path

#### Scenario: A method the handler lacks
- **WHEN** the program serves a `PUT` with a handler that defines only `do_GET`
- **THEN** the response's status is `501`

#### Scenario: A class setting
- **WHEN** the handler's class body sets `server_version = "Poop/1"`
- **THEN** the response's `Server` header begins `Poop/1`

#### Scenario: An overridden log
- **WHEN** the handler overrides `log_message(self, fmt, *args)` to print `args`
- **THEN** a served `GET /a` prints `('GET /a HTTP/1.1', '200', '-')`

### Requirement: A handler reads the request as Python's does
A handler SHALL answer `command`, `path`, `request_version`, `requestline`,
`headers`, `client_address`, `close_connection`, `rfile` and `wfile` as
attributes, and Python's handler methods as messages.

#### Scenario: A body
- **WHEN** a handler reads `self.rfile.read(int(self.headers.at("Content-Length")))` for a `POST` of `b"echo"`
- **THEN** it answers `b'echo'`

#### Scenario: No constructor
- **WHEN** a program runs `Http.server.BaseHTTPRequestHandler()`
- **THEN** a `TypeError` is raised whose sentence begins `BaseHTTPRequestHandler has no constructor`

### Requirement: A simple handler serves a directory
`SimpleHTTPRequestHandler` SHALL serve the files under its class attribute
`directory`, the working directory when it is none.

#### Scenario: A file
- **WHEN** a program's subclass sets `directory` to a folder holding `a.txt` and serves `GET /a.txt`
- **THEN** the response's body is the file's

### Requirement: An HTTPS server presents its certificate
`Http.server.HTTPSServer` and `ThreadingHTTPSServer` SHALL take Python's
parameters, `certfile` required, and serve a program's handler over TLS.

#### Scenario: A request over TLS
- **WHEN** a program serves `HTTPSServer(("127.0.0.1", port), Hello, certfile="localhost.pem", keyfile="localhost.key")` and a client trusting the certificate's authority sends `GET /`
- **THEN** the client reads what `Hello.do_GET` wrote

#### Scenario: No certificate
- **WHEN** a program runs `Http.server.HTTPSServer(("127.0.0.1", 0), Http.server.BaseHTTPRequestHandler)`
- **THEN** a `TypeError` is raised whose sentence begins `#HTTPSServer's certfile is required`
