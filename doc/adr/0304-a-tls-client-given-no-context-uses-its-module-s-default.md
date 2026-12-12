# 304. A TLS client given no context uses its module's default

Date: 2026-12-12

## Status

Accepted

Amends [276. Ssl is an injected class mirroring the verifying part of ssl](0276-ssl-is-an-injected-class-mirroring-the-verifying-part-of-ssl.md)

## Context

ADR 276 made every client that takes a context use `ssl.create_default_context()` when a program passed none. `http.client`, `urllib.request` and `xmlrpc.client` do that in Python too, but `poplib`, `smtplib`, `imaplib` and `ftplib` fall back on `ssl._create_stdlib_context`, which checks no certificate. POOP's `POP3_SSL`, `SMTP_SSL`, `IMAP4_SSL`, `FTP_TLS` and their `stls` and `starttls` refused a server whose certificate the system does not trust, where Python's take it.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. A default stricter than Python's is neither.

## Decision

A client given no context hands none to its Python module, which picks its own default:

- `Poplib.POP3_SSL` and `stls`, `Smtplib.SMTP_SSL` and `starttls`, `Imaplib.IMAP4_SSL` and `starttls`, and `Ftplib.FTP_TLS` use `ssl._create_stdlib_context`, which checks no certificate and no host name.
- `Http.client.HTTPSConnection` and `Xmlrpc.client.ServerProxy` use `http.client`'s verifying context, and `Urllib.request.urlopen` the opener Python's uses, which verifies.

A context passed by the program is used as before, and a wrong kind is still refused in POOP's words: `#POP3_SSL's context must be an SSLContext or none, got an int`.

`_create_stdlib_context` is reached only by the modules themselves: its name is private, and `Ssl` does not mirror it. A program that wants a mail client to verify passes `context=Ssl.create_default_context()`, as in Python.

## Consequences

- `POP3_SSL`, `SMTP_SSL`, `IMAP4_SSL`, `FTP_TLS` and their `starttls` and `stls` accept a server whose certificate the system does not trust, as Python's do.
- A program that relied on POOP's mail clients verifying by default now passes a context, as a Python program must.
- `HTTPSConnection`, `urlopen` and `ServerProxy` verify by default, unchanged.
