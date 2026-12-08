# Design

The decision, its alternatives and its consequences are ADR 173
(`doc/adr/0173-http-is-an-injected-class-holding-client-and-cookies.md`).
This file keeps what is specific to the change.

## 1. Where each piece lives

- `poop/types/http_errors.py`: the mirrors of `http.client`'s exceptions and
  of `CookieError`, apart from the classes that raise them, so
  `urllib_request.py` reaches them without importing `http_client.py`.
  `client_error` turns a native exception into its mirror by copying its
  `args` and fields, since `LineTooLong` and `IncompleteRead` word their
  arguments in `__init__` and a rebuild would word them twice.
- `poop/types/http_client.py`: `HTTPConnection`, `HTTPSConnection` and
  `ClientModule` (`Http.client`), reusing `urllib_request`'s argument
  helpers and `answer`.
- `poop/types/http_cookies.py`: `BaseCookie`, `SimpleCookie`, `Morsel` and
  `CookiesModule` (`Http.cookies`), each wrapping the native object.
- `poop/types/http_.py`: `Http`, beside the two enums.

## 2. Failures

`urllib_request._mirrored` checks `http.client.HTTPException` before
`OSError`, so `RemoteDisconnected`, which is both in Python, is caught as
itself. `IncompleteRead`'s sentence is its native `__repr__`, as Python's
`__str__` answers.

## 3. Morsel identity

`jar.at(key)` answers a new `Morsel` wrapper around the same native morsel,
so `at_put` on it changes the jar. Two wrappers compare equal when their
natives do, and a morsel is unhashable, as in Python.
