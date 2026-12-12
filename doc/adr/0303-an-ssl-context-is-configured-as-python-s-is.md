# 303. An Ssl context is configured as Python's is

Date: 2026-12-12

## Status

Accepted

Amends [276. Ssl is an injected class mirroring the verifying part of ssl](0276-ssl-is-an-injected-class-mirroring-the-verifying-part-of-ssl.md)

## Context

ADR 276 made a client `SSLContext` always verify: `check_hostname` had no setter, any `verify_mode` but `CERT_REQUIRED` was a `ValueError` naming `load_verify_locations`, `TLSVersion` left out `SSLv3`, `TLSv1` and `TLSv1_1`, and `SSLContext` took only `PROTOCOL_TLS_CLIENT` and `PROTOCOL_TLS_SERVER`, and refused to be built without one.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. Python lets a program turn verification off, allow an old TLS version and build a context for any protocol it still has, with a `DeprecationWarning` for the deprecated ones. None of these is introspection.

## Decision

A context is configured as Python's is:

- `check_hostname` is assigned a `bool`. Turned on, `ssl` raises a `verify_mode` of `CERT_NONE` to `CERT_REQUIRED`, as in Python.
- `verify_mode` is assigned any member of `Ssl.VerifyMode`, on a client context too. `CERT_NONE` while `check_hostname` is true is `ssl`'s `ValueError`, with its sentence: `Cannot set verify_mode to CERT_NONE when check_hostname is enabled.` A program turns verification off as in Python, `check_hostname = False` first.
- `TLSVersion` holds every member Python's does, `SSLv3`, `TLSv1` and `TLSv1_1` included, and `minimum_version` and `maximum_version` take any of them.
- `Ssl` holds every protocol constant Python's `ssl` has: `PROTOCOL_TLS`, its alias `PROTOCOL_SSLv23`, `PROTOCOL_TLSv1`, `PROTOCOL_TLSv1_1`, `PROTOCOL_TLSv1_2`, `PROTOCOL_TLS_CLIENT` and `PROTOCOL_TLS_SERVER`, all members of `SSLMethod`. `SSLContext` takes any of them, and with none builds Python's default, `PROTOCOL_TLS`.
- A deprecated protocol or version warns with `ssl`'s own `DeprecationWarning`, filtered by `Warnings` as any warning a mirrored module raises.

`set_ciphers` already took any string `ssl` accepts, `ALL:@SECLEVEL=0` included. A context built for neither side prints as `<SSLContext PROTOCOL_TLS>`, naming its protocol.

`_create_unverified_context` stays unmirrored: its name is private. A program reaches the same context through `create_default_context()`, `check_hostname = False` and `verify_mode = Ssl.CERT_NONE`, as Python allows.

## Consequences

- A program talks to a server whose certificate it does not check, as some test setups in Python do.
- `Ssl.SSLContext()` answers a context, where it was a `TypeError`.
- A wrong kind of protocol is refused in POOP's words: `#SSLContext's protocol must be one of the Ssl.PROTOCOL_ constants, got an int`.
- The clients' defaults, when a program passes no context, are unchanged by this ADR.
