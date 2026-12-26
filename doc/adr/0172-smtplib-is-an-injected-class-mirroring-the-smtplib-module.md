# 172. Smtplib is an injected class mirroring the smtplib module

Date: 2026-12-08

## Status

Accepted

Amended by [332. A session sends itself what a program's class overrides](0332-a-session-sends-itself-what-a-program-s-class-overrides.md)

## Context

A POOP program that sends mail has `Email` to build a message (ADR 145) and no way to send it: `import smtplib` is refused (ADR 9). ADR 139 opened the network with no restriction, as the project owner chose; ADR 171 brought `poplib` in on the same terms.

`smtplib.__all__` holds `SMTP`, `SMTP_SSL`, ten exceptions under `SMTPException` and the functions `quoteaddr` and `quotedata`. `SMTPException` descends from `OSError` in Python. `SMTP.auth` takes an `authobject`, a callable Python calls with the server's challenge. `SMTP_SSL` and `starttls` take an `ssl` context, which POOP does not mirror.

## Decision

`Smtplib` is injected into every program beside the other injected classes. It has no instances.

- `SMTP(host="", port=0, local_hostname=None, timeout=None, source_address=None)` and `SMTP_SSL(..., *, context=None)` connect as Python's do when given a host; `connect` connects later. `context`, and `starttls`'s, take none only, as `Http.client.HTTPSConnection`'s does (ADR 140).
- Every method of Python's session is a message under its name with Python's parameters: `connect`, `helo`, `ehlo`, `ehlo_or_helo_if_needed`, `has_extn`, `verify`, `login`, `auth`, `starttls`, `sendmail`, `send_message`, `docmd`, `putcmd`, `getreply`, `send`, `mail`, `rcpt`, `data`, `expn`, `rset`, `noop`, `quit`, `close` and `set_debuglevel`. A reply is a `(code, bytes)` tuple, and `sendmail` answers the `dict` of refused recipients, as in Python.
- `send_message` takes a `Message` built by `Email`. `auth`'s `authobject` is a block, sent no argument for the first response and the challenge, a `bytes`, after it.
- `local_hostname`, `does_esmtp`, `esmtp_features`, `ehlo_resp`, `helo_resp` and `timeout` are attributes (ADR 114).
- A session is a context manager for `With`, which sends `QUIT` when the body ends, as Python's `with` does.
- The exceptions are mirrored in Python's tree, `SMTPException` under `OSError`, and keep their fields as attributes: `smtp_code` and `smtp_error`, `sender`, `recipients`.

A wrong kind is refused in POOP's words, naming the message: `smtp.sendmail("a", "b", 1)` answers `#sendmail's msg must be a str or a bytes, got an int`.

## Consequences

- `import smtplib` is answered with `import is forbidden — smtplib is already in scope as Smtplib, as in Smtplib.SMTP("mail.example.com")`. The general sentence lists `Smtplib`.
- A POOP program sends mail, with no guard, through any server the user running it can reach.
- `LMTP` is not in `smtplib.__all__`, and is not mirrored.
- `tests/test_types/test_smtplib.py` holds `Smtplib` to `smtplib.__all__` and runs every command against a server on the loopback address.
