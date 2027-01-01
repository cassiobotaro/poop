# 365. Http holds cookiejar

Date: 2026-12-31

## Status

Accepted

Amends [140. Http is an injected class holding client and cookies](0140-http-is-an-injected-class-holding-client-and-cookies.md)

## Context

`Http.cookies` writes and reads one cookie header. It does not keep the cookies of a site from one request to the next, which is `http.cookiejar`'s work. ADR 286 closed the list of mirrored modules, and a new one enters only when the project owner asks for it. The project owner asked for it, with the openers that use it (ADR 364).

## Decision

`Http.cookiejar` is a class held by `Http`, with every name of `http.cookiejar.__all__`: `Cookie`, `CookieJar`, `FileCookieJar`, `LWPCookieJar`, `MozillaCookieJar`, `CookiePolicy`, `DefaultCookiePolicy` and `LoadError`.

- A jar is a collection of `Cookie`s: `jar.do(...)`, `jar.map(...)` and `jar.len()`. A cookie read twice is the same object, and its attributes can be assigned, as in Python.
- A program extends a policy and overrides `set_ok`, `return_ok` or one of the `set_ok_*` and `return_ok_*` rules. A subclass of `CookiePolicy` writes `netscape`, `rfc2965` and `hide_cookie2` in its body.
- `LWPCookieJar` and `MozillaCookieJar` read and write a file with no sandbox (ADR 111). `FileCookieJar` knows no format, and refuses `load` and `save`.
- `clear` answers a missing cookie with a `KeyError` that names what was asked for.
- `non_word_re` and the other expressions of `CookieJar` are left out.

## Consequences

`DefaultCookiePolicy.return_ok` asks for the time that a jar tells its policy. A program that sends it to a policy in no jar is told so, where Python answers an `AttributeError` about `_now`.

A name a later Python adds fails `tests/test_types/test_http_cookiejar.py` until POOP answers it or lists it as left out.
