# urllib-request-type Specification

## Purpose

`Urllib.request`, `Urllib.error` and `Urllib.robotparser`: `urllib`'s
modules that reach the network, their responses, requests, errors and
`robots.txt` parser.

## Requirements

### Requirement: Urllib's network modules are attributes
`Urllib.request`, `Urllib.error` and `Urllib.robotparser` SHALL be
attributes of `Urllib`, SHALL answer their dotted names to `name()`, and
SHALL refuse to be instantiated.

#### Scenario: A name
- **WHEN** a program runs `Urllib.request.name().print()`
- **THEN** it prints `Urllib.request`

#### Scenario: Instantiating one
- **WHEN** a program runs `Urllib.error()`
- **THEN** a `TypeError` is raised whose sentence begins `Urllib.error has no instances`

### Requirement: urlopen answers a response
`Urllib.request.urlopen` SHALL open a `str` URL or a `Request` with Python's
`urlopen`, with no restriction, and answer an `HTTPResponse` for `http` and
`https` and an `addinfourl` otherwise.

#### Scenario: A data URL
- **WHEN** a program runs `Urllib.request.urlopen("data:,hi%20there").read().print()`
- **THEN** it prints `b'hi there'`

#### Scenario: A response over HTTP
- **WHEN** a program opens a URL a server answers with `200 OK` and `hello`
- **THEN** the response's `status` is `200`, its `reason` is `OK`, and `read()` answers `b'hello'`

#### Scenario: A response closed by With
- **WHEN** a program runs `With(lambda: Urllib.request.urlopen(url)).do(lambda r: r.read())`
- **THEN** the response is closed after the block

#### Scenario: Headers in any case
- **WHEN** a program reads `r.headers.get("content-type")` on a response with `Content-Type: text/plain`
- **THEN** it answers `text/plain`

#### Scenario: A body that is not bytes
- **WHEN** a program runs `Urllib.request.urlopen("http://x.org", "a")`
- **THEN** a `TypeError` is raised reading `#urlopen's data must be a bytes or none, got a str — encode a query first, as in Urllib.parse.urlencode(d).encode()`

### Requirement: A Request keeps Python's attributes
`Urllib.request.Request` SHALL build a request with Python's parameters, and
answer its attributes as attributes, `full_url`, `data` and `method`
assignable.

#### Scenario: A method
- **WHEN** a program runs `Urllib.request.Request("http://x.org/", data=b"x").get_method().print()`
- **THEN** it prints `POST`

#### Scenario: A host
- **WHEN** a program runs `Urllib.request.Request("http://x.org/a").host.print()`
- **THEN** it prints `x.org`

### Requirement: A failure is raised as urllib.error's mirror
A failed request SHALL raise the mirror of `urllib.error`'s class with
CPython's sentence, and a caught `HTTPError` SHALL answer `code`, `reason`,
`headers` and `url` as attributes and `read`, `getcode`, `geturl` and `info`
as messages.

#### Scenario: Not found
- **WHEN** a program catches `Urllib.error.HTTPError` from a URL a server answers with `404`
- **THEN** `e.code` is `404`, `e.reason` is `Not Found`, and `e.message()` is `HTTP Error 404: Not Found`

#### Scenario: A refused connection
- **WHEN** a program opens `http://127.0.0.1:1/`
- **THEN** a `Urllib.error.URLError` is raised, which `except_(OSError, ...)` also catches

#### Scenario: An unknown scheme
- **WHEN** a program runs `Urllib.request.urlopen("nope")`
- **THEN** a `ValueError` is raised reading `unknown url type: 'nope'`

### Requirement: RobotFileParser reads robots.txt
`Urllib.robotparser.RobotFileParser` SHALL answer every method of Python's.

#### Scenario: Parsing rules
- **WHEN** a program parses `["User-agent: *", "Disallow: /x"]` and asks `can_fetch("a", "http://x.org/x")`
- **THEN** it answers `False`

### Requirement: Urllib.request builds openers of handlers
`Urllib.request` SHALL answer every name of `urllib.request.__all__`. An opener
SHALL ask its handlers in Python's order, and a handler of the program's SHALL
be asked by the name of its messages, for any scheme.

#### Scenario: A scheme of the program's
- **WHEN** a subclass of `Urllib.request.BaseHandler` writes `foo_open(self, req)` and a program opens `foo:x` with an opener built of it
- **THEN** the opener answers what `foo_open` answers

#### Scenario: An installed opener
- **WHEN** a program runs `Urllib.request.install_opener(opener)`
- **THEN** `Urllib.request.urlopen` asks `opener`, until `install_opener(None)` is sent

#### Scenario: What is no handler
- **WHEN** a program runs `Urllib.request.build_opener(3)`
- **THEN** a `TypeError` is raised that reads `#build_opener expects a handler, got an int`
