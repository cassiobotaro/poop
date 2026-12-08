# xmlrpc-type Specification

## Purpose

Xmlrpc, the injected class holding Python's xmlrpc.client and xmlrpc.server.

## Requirements

### Requirement: Xmlrpc is reachable and has no instances
`Xmlrpc` SHALL be in scope in every program with no import, SHALL answer
`Xmlrpc` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Xmlrpc.name().print()`
- **THEN** it prints `Xmlrpc`

#### Scenario: Instantiating it
- **WHEN** a program runs `Xmlrpc()`
- **THEN** a `TypeError` is raised reading `Xmlrpc has no instances — send its modules' classes messages, as in Xmlrpc.client.ServerProxy("http://localhost:8000")`

### Requirement: A proxy calls remote methods by message
A `Xmlrpc.client.ServerProxy` SHALL answer a message it does not understand with
a remote method of that name, and calling it SHALL call the server.

#### Scenario: Adding remotely
- **WHEN** a program runs `Xmlrpc.client.ServerProxy(uri).add(2, 3).print()` against a server whose `add` adds
- **THEN** `5` is printed

### Requirement: A server answers with a program's blocks and methods
A `Xmlrpc.server.SimpleXMLRPCServer` SHALL call a registered block, and the
public methods of a registered instance's class, and no other.

#### Scenario: A private method
- **WHEN** a client calls `_secret` on a server whose registered instance defines `_secret`
- **THEN** the client receives a `Fault` reading `method "_secret" is not supported`

#### Scenario: A lambda without a name
- **WHEN** a program runs `server.register_function(lambda a: a)`
- **THEN** a `TypeError` is raised reading `#register_function's name must be given for a lambda`
