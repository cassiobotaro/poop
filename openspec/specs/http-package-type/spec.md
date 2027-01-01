# http-package-type Specification

## Purpose

What `Http`, `Http.client` and `Http.cookies` answer: Python's `http` package as an injected class, its connections, its exceptions and its cookie jars.

## Requirements

### Requirement: Http holds http's modules and enums
`Http` SHALL be injected into every program as a class with no instances,
whose attributes `client`, `cookies`, `HTTPStatus` and `HTTPMethod` are
`http.client`, `http.cookies` and the two enums.

#### Scenario: A name
- **WHEN** a program runs `Http.client.name().print()`
- **THEN** it prints `Http.client`

#### Scenario: An enum
- **WHEN** a program runs `Http.HTTPStatus.NOT_FOUND.phrase.print()`
- **THEN** it prints `Not Found`

#### Scenario: Instantiating one
- **WHEN** a program runs `Http()`
- **THEN** a `TypeError` is raised whose sentence begins `Http has no instances`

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

### Requirement: http.client's exceptions are mirrored
`HTTPException` and its subclasses SHALL be attributes of `Http.client`, in
Python's tree, raised with CPython's sentences and fields, by `Http.client`
and by `Urllib.request`.

#### Scenario: A bad port
- **WHEN** a program catches `Http.client.InvalidURL` around `Http.client.HTTPConnection("x.org:port")` and prints its message
- **THEN** it prints `nonnumeric port: 'port'`

#### Scenario: A short body
- **WHEN** a server promises ten bytes and sends two, and a program catches `Http.client.IncompleteRead` around `read()`
- **THEN** its message is `IncompleteRead(2 bytes read, 8 more expected)` and its `partial` is `b'ab'`

#### Scenario: A closed connection
- **WHEN** a server closes the connection without answering
- **THEN** `getresponse` raises `RemoteDisconnected`, which a handler for `Http.client.BadStatusLine` catches

### Requirement: Cookie jars and morsels map as Python's do
`Http.cookies.SimpleCookie` and `BaseCookie` SHALL map names to `Morsel`s
with `at` and `at_put`, and a `Morsel` SHALL map its attributes the same
way, with `key`, `value` and `coded_value` as attributes; every other method
of Python's, but `js_output`, SHALL be a message.

#### Scenario: Parsing a header
- **WHEN** a program runs `Http.cookies.SimpleCookie("a=\"x y\"").at("a").value.print()`
- **THEN** it prints `x y`

#### Scenario: Writing a header
- **WHEN** a program sets `path` to `/` on the morsel `a` of `Http.cookies.SimpleCookie("a=1")` and prints `output()`
- **THEN** it prints `Set-Cookie: a=1; Path=/`

#### Scenario: An illegal key
- **WHEN** a program catches `Http.cookies.CookieError` around `jar.at_put("a b", "1")`
- **THEN** its message is `Illegal key 'a b'`

### Requirement: Http.cookiejar keeps the cookies of requests
`Http.cookiejar` SHALL answer every name of `http.cookiejar.__all__`. A jar
SHALL be a collection of cookies, SHALL keep and send back what its policy
allows, and SHALL ask the program's class what it overrides. `Http.cookiejar`
SHALL refuse to be instantiated.

#### Scenario: A cookie sent back
- **WHEN** a server sets `theme=dark` and a program opens the page twice with an opener of `HTTPCookieProcessor(jar)`
- **THEN** the second request carries `Cookie: theme=dark`, and `jar.len()` answers `1`

#### Scenario: A file of another format
- **WHEN** a program loads into an `LWPCookieJar` a file that is not one
- **THEN** a `Http.cookiejar.LoadError` is raised reading `… does not look like a Set-Cookie3 (LWP) format file`

#### Scenario: What is no policy
- **WHEN** a program runs `Http.cookiejar.CookieJar(3)`
- **THEN** a `TypeError` is raised reading `#CookieJar's policy must be a CookiePolicy, got an int`
