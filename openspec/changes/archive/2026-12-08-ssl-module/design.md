# Design

The decision, its alternatives and its consequences are ADR 276
(`doc/adr/0276-ssl-is-an-injected-class-mirroring-the-verifying-part-of-ssl.md`).
This file keeps what is specific to the change.

## 1. `Ssl` is built like `Hmac`

`poop/types/ssl_.py` holds a `@final` class `Ssl(Object, name="Ssl")` with
`__slots__ = ()`, a `__new__` that refuses, its functions as `@staticmethod`s
and its types, enums, constants and mirrors as attributes.
`poop/transformers/ssl_.py` holds `NAMESPACE = {"Ssl": Ssl}`, added to
`_BINDING_SOURCES`.

## 2. One helper for every client

`ssl_.a_context(value, selector, role)` answers the native context behind an
`SSLContext`, a fresh `ssl.create_default_context()` for none, and refuses
anything else naming the message. It replaces `_network.no_context`.
`urllib_request` imports it lazily, since `ssl_` reaches `_network`, which
imports `urllib_request`.

## 3. Failures

`ssl_error` copies an `ssl.SSLError` into its mirror, fields included.
`urllib_request._mirrored` sends every `ssl.SSLError` there before the
`OSError` branch, so every client raises the same mirrors. The mirrors answer
`ssl`'s sentence as `str`, as Python's do, without the error code.

## 4. Tests stay on the machine

`tests/_tls/` holds a test authority and a `localhost` certificate it signed,
valid until 2126. `tests/_servers.LineServer` takes a server context, to speak
TLS from the first byte, and the HTTPS tests run Python's
`ThreadingHTTPSServer` on the loopback address.
