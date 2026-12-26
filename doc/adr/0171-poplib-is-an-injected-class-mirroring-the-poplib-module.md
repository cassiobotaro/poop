# 171. Poplib is an injected class mirroring the poplib module

Date: 2026-12-08

## Status

Accepted

Amended by [332. A session sends itself what a program's class overrides](0332-a-session-sends-itself-what-a-program-s-class-overrides.md)

## Context

A POOP program that reads a mailbox over POP3 has no client: `import poplib` is refused (ADR 9). ADR 139 opened the network with no restriction, as the project owner chose, and ADR 140 brought `http.client` in on the same terms.

`poplib.__all__` holds `POP3`, `POP3_SSL` and `error_proto`. A `POP3` connects as it is built, and each of its methods sends one command and answers the server's reply as `bytes`, or a tuple of a reply, its lines and their size. `POP3_SSL` and `stls` take an `ssl` context, which POOP does not mirror; `Http.client.HTTPSConnection` takes `context` as none only and verifies the host with the system's certificates (ADR 140).

## Decision

`Poplib` is injected into every program beside the other injected classes. It has no instances.

- `POP3(host, port=110, timeout=None)` and `POP3_SSL(host, port=995, *, timeout=None, context=None)` connect as Python's do, with nothing in between. `context` takes none only, as `HTTPSConnection`'s does, and so does `stls`'s.
- Every command is a message under its name, `pass_` included, with Python's parameters: `user`, `pass_`, `apop`, `rpop`, `stat`, `list`, `retr`, `dele`, `top`, `uidl`, `noop`, `rset`, `utf8`, `capa`, `stls`, `quit`, and `getwelcome`, `set_debuglevel` and `close`. A reply is a `bytes`, as in Python; a listing is a `tuple` of the reply, a `list` of `bytes` lines and an `int`; `stat` answers a `tuple` of two `int`s, and `capa` a `dict` of `str` to a `list` of `str`.
- `host`, `port` and `welcome` are attributes (ADR 114).
- `error_proto` is a mirror under `Exception`, raised with the server's reply as its message. Any other failure is raised as `Urllib.request` raises it (ADR 139): a refused connection is an `OSError`.
- `POP3_PORT` and `POP3_SSL_PORT` are attributes of `Poplib`.

A wrong kind is refused in POOP's words, naming the message, as ADR 38 asks: `pop.retr("x")` answers `#retr's which must be an int, got a str`.

## Consequences

- `import poplib` is answered with `import is forbidden — poplib is already in scope as Poplib, as in Poplib.POP3("mail.example.com")`. The general sentence lists `Poplib`.
- A POOP program reads mail, with no guard, from any server the user running it can reach.
- `tests/test_types/test_poplib.py` holds `Poplib` to `poplib.__all__` and runs every command against a server on the loopback address.
