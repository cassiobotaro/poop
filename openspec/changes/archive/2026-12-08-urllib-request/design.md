# Design

The decision, its alternatives and its consequences are ADR 172
(`doc/adr/0172-urllib-request-reaches-the-network-as-python-does.md`).
This file keeps what is specific to the change.

## 1. Three module classes

`poop/types/urllib_request.py` holds `RequestModule` (`Urllib.request`),
`ErrorModule` (`Urllib.error`) and `RobotParserModule`
(`Urllib.robotparser`), each `@final` with a refusing `__new__`, and
`Urllib` holds them as `request`, `error` and `robotparser`.

## 2. Failures

`answer` runs a native call and raises what it raises as a mirror:
`HTTPError`, `ContentTooShortError` and `URLError` as the module mirrors,
`TimeoutError` as its mirror, another `OSError` as `Path` raises it, an
`http.client.HTTPException` and a `ValueError` as `ValueError`, a
`TypeError` as `TypeError`.

The mirrors are built by `module_mirror` with a namespace: properties that
read the native state as POOP values (`code`, `reason`, `headers`, `url`,
`content`) and, on `HTTPError`, the response messages and Python's own
`__str__`. `_make` records the namespace's names as `_answers`, and
`Error.does_not_understand` forwards those names to the exception, before the
state a program's own exception class stores. An exception with `_answers`
forwards no raw state, which would hand natives to the program.

## 3. Responses

`_Response` is an `_IteratorBase` over the native's lines, with `read`,
`readline`, `readlines`, `getcode`, `geturl`, `info`, `close`, and the
attributes `status`, `headers`, `url` and `closed`. `HTTPResponse` adds
`reason`, `version`, `length`, `getheader`, `getheaders`, `isclosed`, `read1`
and `peek`. `urlopen` answers `HTTPResponse` for a native
`http.client.HTTPResponse` and `addinfourl` otherwise.

`HTTPMessage` (`poop/types/http_message.py`) wraps an
`email.message.Message` with `at`, `get`, `get_all`, `includes`, `keys`,
`values`, `items`, `len`, the `get_content_*` messages and `as_string`.

## 4. Tests without the internet

The tests run a `ThreadingHTTPServer` on `127.0.0.1` for the module, and the
sweeps build an `HTTPResponse` from bytes in memory
(`tests/_support.native_http_response`) and an `addinfourl` from a `data:`
URL.
