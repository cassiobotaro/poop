# 140. Http is an injected class holding client and cookies

Date: 2026-12-08

## Status

Accepted

Amends [137. HTTPStatus and HTTPMethod are injected under their own names](0137-http-status-and-http-method-are-injected-under-their-own-names.md)

Amended by [146. Http.server serves requests through a program's handler class](0146-http-server-serves-requests-through-a-program-s-handler-class.md)

Amended by [193. Ssl is an injected class mirroring the verifying part of ssl](0193-ssl-is-an-injected-class-mirroring-the-verifying-part-of-ssl.md)

Amended by [332. A session sends itself what a program's class overrides](0332-a-session-sends-itself-what-a-program-s-class-overrides.md)

Amended by [337. What Python counts as a dict, a path or a base counts as one](0337-what-python-counts-as-a-dict-a-path-or-a-base-counts-as-one.md)

Amended by [365. Http holds cookiejar](0365-http-holds-cookiejar.md)

## Context

ADR 137 brought Python's `http` package into POOP as the two enums a program imports from it, `HTTPStatus` and `HTTPMethod`, and left its modules out. ADR 139 opened the network to `Urllib.request`, with no restriction, as the project owner chose. The owner then asked for the modules not yet requested, and `http.client` and `http.cookies` are the rest of `http` a program sends requests and reads cookies with. `http.server` serves requests: a program subclasses its handler and overrides `do_GET`, a different question, left to a decision of its own.

`urllib` is reached as `Urllib`, a class whose modules are attributes (ADR 138). `http`'s modules need the same: `http.client.HTTPConnection` reads as `Http.client.HTTPConnection`. `HTTPStatus` and `HTTPMethod` are attributes of the package in Python too.

`http.client` raises its own exceptions, thirteen subclasses of `HTTPException`. `Urllib.request` raised them as `ValueError` until now (ADR 139), since no mirror of them existed. `RemoteDisconnected` is both a `ConnectionResetError` and a `BadStatusLine` in Python; a POOP mirror has one parent.

`http.cookies.BaseCookie.js_output` is deprecated in Python 3.15, for removal in 3.19.

## Decision

`Http` is injected, a class with no instances. Its attributes are `client` and `cookies`, each a class with no instances mirroring the module, and `HTTPStatus` and `HTTPMethod`, the enums ADR 137 injects, which stay in scope under their own names. `import http` is refused with a sentence naming `Http`.

`Http.client` holds `HTTPConnection` and `HTTPSConnection`, with Python's parameters, the `HTTPResponse` `Urllib.request.urlopen` answers, `HTTPMessage`, `responses`, `HTTP_PORT`, `HTTPS_PORT`, `HTTPException` and its subclasses, and `error`. A connection reaches the network as Python's does, with nothing in between. Its methods are messages under their names; `host`, `port`, `timeout`, `debuglevel` and `default_port` are attributes (ADR 114). A body is a `str` or a `bytes`, and what goes on the socket as it is, through `send` and `endheaders`, is a `bytes`. `HTTPSConnection`'s `context` takes none only, as `urlopen`'s does.

`http.client`'s exceptions are mirrored as ADR 34 mirrors the builtins, in Python's tree under `HTTPException`, with their sentences and their fields as attributes (`partial` and `expected`, `line`, `version`). `RemoteDisconnected` is a `BadStatusLine` alone. `Urllib.request` now raises them as these mirrors, as Python's `urlopen` lets them through.

`Http.cookies` holds `SimpleCookie`, `BaseCookie`, `Morsel` and `CookieError`. A jar maps names to morsels, and a morsel maps its attributes, as in Python: `[]` is `at` and `at_put`, and every other method is a message under its name. `key`, `value` and `coded_value` are attributes. `js_output` is not mirrored.

## Consequences

- A program sends a request step by step, reads a status and headers, and builds or parses a `Set-Cookie` header with no import.
- A handler catching `ValueError` around `Urllib.request.urlopen` no longer catches a malformed response; it catches `Http.client.HTTPException`, as in Python.
- A handler catching `ConnectionResetError` does not catch `RemoteDisconnected`, which it does in Python.
- `Http` is one more injected name.
- `http.server` remains out of POOP until a decision of its own.
