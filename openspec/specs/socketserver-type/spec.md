# socketserver-type Specification

## Purpose

`Socketserver`, the injected class that mirrors Python's `socketserver` module: what it answers and what it refuses.

## Requirements

### Requirement: Socketserver is reachable and has no instances
`Socketserver` SHALL be in scope in every program with no import, SHALL answer
`Socketserver` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Socketserver.name().print()`
- **THEN** it prints `Socketserver`

#### Scenario: Instantiating it
- **WHEN** a program runs `Socketserver()`
- **THEN** a `TypeError` is raised reading `Socketserver has no instances — send its functions to the class, as in class Echo(Socketserver.StreamRequestHandler)`

### Requirement: A server answers through the program's handler
A `Socketserver` server SHALL build an instance of the program's handler
class per request and send it `handle`.

#### Scenario: An echo server
- **WHEN** a program defines `class Echo(Socketserver.StreamRequestHandler)` whose `handle` writes `self.rfile.readline().upper()` to `self.wfile`, and runs `Socketserver.TCPServer(("127.0.0.1", port), Echo).handle_request()` while a client sends `hello`
- **THEN** the client reads `HELLO`

#### Scenario: A wrong handler
- **WHEN** a program runs `Socketserver.TCPServer(("127.0.0.1", 0), 5)`
- **THEN** a `TypeError` is raised reading `#TCPServer's RequestHandlerClass must be a subclass of BaseRequestHandler, got an int`

### Requirement: A forking server handles each request in a child
`Socketserver` SHALL answer `ForkingMixIn`, `ForkingTCPServer`,
`ForkingUDPServer`, `ForkingUnixStreamServer` and `ForkingUnixDatagramServer`,
and a server whose class puts `ForkingMixIn` before a server class SHALL
handle each request in a child process, as Python's does.

#### Scenario: A forking echo server
- **WHEN** a program runs `Socketserver.ForkingTCPServer(("127.0.0.1", port), Echo).handle_request()` while a client sends `hello`
- **THEN** the client reads `HELLO`, written by a child process

### Requirement: A server's hooks reach the program's overrides
A server SHALL send each hook Python's server calls on itself
(`server_bind`, `server_activate`, `verify_request`, `process_request`,
`finish_request`, `handle_error`, `shutdown_request`, `close_request`,
`handle_timeout`, `service_actions`) to the program's override, handing it a
request and a client address as a handler reads them, and `super()` SHALL
reach Python's hook.

#### Scenario: A refused client
- **WHEN** a program's server class answers `verify_request` with `False` and runs `handle_request()` while a client connects
- **THEN** the program's handler is never sent `handle`

#### Scenario: A handler's error
- **WHEN** a program's handler divides by zero and its server class overrides `handle_error`
- **THEN** the override runs with the client's address
