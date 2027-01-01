# 139. Urllib.request reaches the network as Python does

Date: 2026-12-08

## Status

Accepted

Amends [138. Urllib is an injected class and urllib.parse its attribute](0138-urllib-is-an-injected-class-and-urllib-parse-its-attribute.md)

Amended by [146. Http.server serves requests through a program's handler class](0146-http-server-serves-requests-through-a-program-s-handler-class.md)

Amended by [317. What a mirror's object sends itself reaches the override](0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)

Amended by [318. An exception Python builds from its parts is built from them](0318-an-exception-python-builds-from-its-parts-is-built-from-them.md)

Amended by [364. Urllib.request holds openers a program extends](0364-urllib-request-holds-openers-a-program-extends.md)

## Context

ADR 138 made `Urllib` an injected class and `urllib.parse` its attribute, and left `request`, `error` and `robotparser` out: they open connections, and POOP had no access to the network. ADR 128 kept the network out of `Async` too.

The project owner was asked how far the network should reach: not at all, keeping only the pure parts; only behind a command-line flag; or without a restriction, as in Python. ADR 111 had settled the same question for the disk, and the owner chose no restriction there. The owner chose no restriction for the network as well.

`urllib.request.__all__` holds thirty-two names. Ten of them are what a program calls: `urlopen`, `Request`, `urlretrieve`, `urlcleanup`, `pathname2url`, `url2pathname` and `getproxies`. The other twenty-five are the opener machinery: `OpenerDirector`, `build_opener`, `install_opener`, `BaseHandler` and the handlers and password managers built on it. A Python program uses them by subclassing a handler and overriding its `http_error_302` or `https_request`, hooks that POOP's dunder and naming rules do not fit, and by chaining them into an opener that replaces `urlopen` for the whole process.

## Decision

`Urllib.request`, `Urllib.error` and `Urllib.robotparser` are attributes of `Urllib`, beside `Urllib.parse`, each a class with no instances.

They reach the network as Python's do. Nothing confines them: a program opens any URL the user running it can, and serves nothing.

`Urllib.request` answers `urlopen`, `Request`, `urlretrieve`, `urlcleanup`, `pathname2url`, `url2pathname` and `getproxies`, under their names and with their parameters. `urlopen`'s `context` takes none only: POOP has no `ssl` contexts, and an `https` URL is verified with the system's certificates, as Python's default is. A request body is `bytes`, as in Python. The opener machinery is not mirrored.

`urlopen` answers an `HTTPResponse` for `http` and `https`, and an `addinfourl` for `file:` and `data:` URLs, the classes Python answers. A response reads `bytes`, walks its lines with every collection message, and is a context manager for `With`. Its headers are an `HTTPMessage`, which looks a name up in any case with `at`, `get` and `get_all`. Python's attributes are attributes (ADR 114): `status`, `reason`, `version`, `length`, `headers`, `url` and `closed`; a `Request`'s `full_url`, `type`, `host`, `selector`, `data`, `method`, `headers` and the rest. `full_url`, `data` and `method` may be assigned, as in Python.

`Urllib.error` holds `URLError`, `HTTPError` and `ContentTooShortError`, mirrored as ADR 34 mirrors the builtins: `URLError` under `OSError`, the other two under `URLError`. A failure on the network is raised as the mirror of CPython's class, with CPython's sentence: `HTTP Error 404: Not Found`, `unknown url type: 'nope'`. An `HTTPError` is also a response, as in Python: a handler reads its `code`, `reason`, `headers` and `url` as attributes and sends it `read`, `getcode`, `geturl` and `info`. A mirror built by `module_mirror` may now carry what its module's exception answers beyond every exception, and the `Error` a handler receives forwards those names to the exception.

`Urllib.robotparser.RobotFileParser` reads a `robots.txt` and answers every method of Python's; `request_rate` answers a named tuple `RequestRate`.

## Consequences

- POOP has access to the network. A POOP program that sends a request does so with no guard, as a Python program does.
- `build_opener`, `install_opener`, `OpenerDirector`, the handlers and the password managers are not mirrored, so a program cannot add authentication, cookies or a proxy per opener. A later decision may add them.
- `tests/test_types/test_urllib_request.py` holds the three classes to their modules' `__all__`, less the opener machinery, and runs every request against a server on the loopback address, so the suite never leaves the machine.
- `http.client`, `http.cookies` and `http.server` remain out of POOP; they are a decision of their own.
