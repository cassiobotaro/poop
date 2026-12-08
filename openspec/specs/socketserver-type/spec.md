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
