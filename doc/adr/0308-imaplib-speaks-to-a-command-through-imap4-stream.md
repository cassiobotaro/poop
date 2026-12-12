# 308. Imaplib speaks to a command through IMAP4_stream

Date: 2026-12-12

## Status

Accepted

Amends [253. Imaplib is an injected class mirroring the imaplib module](0253-imaplib-is-an-injected-class-mirroring-the-imaplib-module.md)

## Context

`Imaplib` left out `IMAP4_stream`, which runs a command and speaks IMAP to it over its standard input and output, because POOP ran no command (ADR 253). Python's `IMAP4_stream(command)` hands the command to `subprocess.Popen` with `shell=True`, as a mail client that reaches a mailbox through `ssh host imapd` or a local `dovecot` does.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. POOP runs commands now, through a shell too (ADR 305).

## Decision

`Imaplib.IMAP4_stream(command)` runs `command` through `/bin/sh` and answers a session over its pipes, as Python's does. It is a subclass of `IMAP4` and answers every message an `IMAP4` answers, with `command` as an attribute; `logout` and `shutdown` close the pipes and wait for the command. A `command` that is not a `str` is refused in POOP's words (ADR 38): `#IMAP4_stream's command must be a str, got a list`.

## Consequences

- `tests/test_types/test_imaplib.py` holds `Imaplib` to the whole of `imaplib.__all__`, and speaks to a small IMAP server the suite's own interpreter runs as the command.
- `IMAP4_stream` is left out of the wrong-argument sweep of `tests/test_no_python_wording.py`, as the other sessions are, since building one runs the command.
