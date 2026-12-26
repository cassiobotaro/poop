# 173. Imaplib is an injected class mirroring the imaplib module

Date: 2026-12-08

## Status

Accepted

Amended by [225. Imaplib speaks to a command through IMAP4_stream](0225-imaplib-speaks-to-a-command-through-imap4-stream.md)

Amended by [285. A time for IMAP given as a str must already be quoted](0285-a-time-for-imap-given-as-a-str-must-already-be-quoted.md)

Amended by [332. A session sends itself what a program's class overrides](0332-a-session-sends-itself-what-a-program-s-class-overrides.md)

## Context

A POOP program that reads a mailbox over IMAP has no client: `import imaplib` is refused (ADR 9). ADRs 171 and 172 brought `poplib` and `smtplib` in, with the network reached as in Python (ADR 139).

`imaplib.__all__` holds `IMAP4`, `IMAP4_SSL`, `IMAP4_stream` and four functions over IMAP's dates and flags. An `IMAP4` answers about forty commands, each sending its arguments as strings and answering a `(typ, data)` tuple. `IMAP4_stream` runs a command and speaks to it over its standard streams; POOP runs no command. `IMAP4.idle`, new in Python 3.14, answers a manager a program iterates while the server pushes responses. `IMAP4_SSL` and `starttls` take an `ssl_context`, which POOP does not mirror.

## Decision

`Imaplib` is injected into every program beside the other injected classes. It has no instances.

- `IMAP4(host="", port=143, timeout=None)` and `IMAP4_SSL(host="", port=993, *, ssl_context=None, timeout=None)` connect as Python's do. `ssl_context`, and `starttls`'s, take none only, as `HTTPSConnection`'s `context` does (ADR 140).
- Every command is a message under its name, with Python's arguments: `str`, `bytes`, `int`, `bool` or none, sent as `imaplib` sends them. It answers Python's `(typ, data)` tuple, a `str` and a `list` whose items are `bytes`, or tuples of `bytes` for a literal. `append` takes its message as `bytes` and its date as `Time2Internaldate` does; `authenticate` takes a block over the server's challenge, a `bytes`; `uid` takes the command it wraps. `read`, `readline`, `send` and `shutdown` reach the line, as in Python.
- `host`, `port`, `state`, `welcome`, `capabilities`, `PROTOCOL_VERSION` and `utf8_enabled` are attributes (ADR 114).
- A session is a context manager for `With`, which logs out when the body ends.
- `IMAP4.error`, `IMAP4.abort` and `IMAP4.readonly` are mirrored in Python's tree, `error` under `Exception`, and are reached as attributes of `Imaplib.IMAP4`, as in Python.
- `Internaldate2tuple` answers a `struct_time` (ADR 141) or `None`, `Int2AP` a `bytes`, `ParseFlags` a `tuple` of `bytes`, and `Time2Internaldate` a `str`, taking seconds, a `struct_time`, a `DateTime` or a quoted `str`.
- `IMAP4_PORT` and `IMAP4_SSL_PORT` are attributes of `Imaplib`.

Left out: `IMAP4_stream`, which runs a command; `idle`, whose manager a program iterates during the wait, left for a later decision; `open`, `socket`, `file` and `print_log`, which hand out the socket or a debugging log.

A wrong kind is refused in POOP's words, naming the message: `imap.append("INBOX", None, None, "x")` answers `#append's message must be a bytes, got a str`.

## Consequences

- `import imaplib` is answered with `import is forbidden — imaplib is already in scope as Imaplib, as in Imaplib.IMAP4("mail.example.com")`. The general sentence lists `Imaplib`.
- A POOP program reads and changes mailboxes, with no guard, on any server the user running it can reach.
- `tests/test_types/test_imaplib.py` holds `Imaplib` to `imaplib.__all__` less `IMAP4_stream`, and runs the commands against a server on the loopback address.
