## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: An HTTPS server presents its certificate
`Http.server.HTTPSServer` and `ThreadingHTTPSServer` SHALL take Python's
parameters, `certfile` required, and serve a program's handler over TLS.

#### Scenario: A request over TLS
- **WHEN** a program serves `HTTPSServer(("127.0.0.1", port), Hello, certfile="localhost.pem", keyfile="localhost.key")` and a client trusting the certificate's authority sends `GET /`
- **THEN** the client reads what `Hello.do_GET` wrote

#### Scenario: No certificate
- **WHEN** a program runs `Http.server.HTTPSServer(("127.0.0.1", 0), Http.server.BaseHTTPRequestHandler)`
- **THEN** a `TypeError` is raised whose sentence begins `#HTTPSServer's certfile is required`
