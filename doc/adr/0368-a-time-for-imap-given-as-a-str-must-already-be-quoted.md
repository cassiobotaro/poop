# 368. A time for IMAP given as a str must already be quoted

Date: 2026-12-14

## Status

Accepted

Amends [253. Imaplib is an injected class mirroring the imaplib module](0253-imaplib-is-an-injected-class-mirroring-the-imaplib-module.md)

## Context

`imaplib.Time2Internaldate` takes a `str` only when it is already an IMAP date in double quotes, `'"01-Jan-2026 10:00:00 +0000"'`, and passes it through. Any other `str` was refused in CPython's words, `date_time not of a known type`, which says a `str` is the wrong kind when the method takes one. An empty `str` raised a bare `IndexError: string index out of range` from inside `imaplib`. `IMAP4.append` sends its date through the same function.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- `Imaplib.Time2Internaldate` and `imap.append` refuse a `str` that does not start and end with a double quote, the empty `str` and a lone `"` included, with a `ValueError`: `#Time2Internaldate's date_time str must already be quoted, as in '"01-Jan-2026 10:00:00 +0000"', got 'x'`.
- A quoted `str` passes through unchanged, as in Python.

## Consequences

- The refusal says what the method wants and shows the form, where Python's text names no fix.
- The exception stays a `ValueError`, as Python's is for an unquoted `str`; the empty `str`'s `IndexError` becomes the same `ValueError`.
