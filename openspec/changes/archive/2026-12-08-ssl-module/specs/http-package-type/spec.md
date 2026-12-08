## MODIFIED Requirements

### Requirement: A connection sends a request as Python's does
`Http.client.HTTPConnection` and `HTTPSConnection` SHALL take Python's
parameters, reach the network with no restriction, answer Python's methods
as messages and its fields as attributes, and `getresponse` SHALL answer an
`HTTPResponse`.

#### Scenario: A request
- **WHEN** a program sends `GET /` to a server that answers `200 OK` and reads `conn.getresponse()`
- **THEN** the response's `status` is `200` and its `reason` is `OK`

#### Scenario: A port
- **WHEN** a program runs `Http.client.HTTPConnection("x.org:8080").port.print()`
- **THEN** it prints `8080`

#### Scenario: Bytes on the socket
- **WHEN** a program runs `Http.client.HTTPConnection("x.org").send("a")`
- **THEN** a `TypeError` is raised reading `#send's data must be a bytes, got a str`

#### Scenario: An ssl context
- **WHEN** a program runs `Http.client.HTTPSConnection("x.org", context=1)`
- **THEN** a `TypeError` is raised whose sentence begins `#HTTPSConnection's context must be an SSLContext or none, got an int`

#### Scenario: A context trusting a private authority
- **WHEN** a program connects with `Http.client.HTTPSConnection("localhost", port, context=Ssl.create_default_context(cafile="ca.pem"))` to a server whose certificate `ca.pem` signed, and sends `GET /`
- **THEN** it reads the server's response
