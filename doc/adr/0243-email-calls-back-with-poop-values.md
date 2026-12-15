# 243. Email calls back with POOP values

Date: 2026-12-13

## Status

Accepted

Amends [145. Email is an injected class mirroring the email package](0145-email-is-an-injected-class-mirroring-the-email-package.md)

## Context

ADR 145 handed what a program gives `Email` to Python's `email` as Python's values. Three things a program gives are called back: a policy's `header_factory` and `message_factory`, and a content manager, given to `clone`, to a policy's maker, or to `get_content` and `set_content` as `content_manager`. They reached `email` as the program's own block, class or object, and `email` called them with its own values: a content manager's `set_content` was handed a Python message, which answered no POOP message, and `"got " + msg.get_content_type()` failed on a Python `str`; a `message_factory` of `Email.message.EmailMessage` was handed a Python policy and refused it, so no message could be parsed under that policy.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

- A `header_factory` and a `message_factory` reach `email` as callables that hand the program's block or class POOP values, a header's name and text as `str`s and a policy as a POOP policy, and hand its answer back as Python's.
- A `content_manager` reaches `email` as an object whose `get_content(msg, ...)` and `set_content(msg, obj, ...)` send the program's object the same messages with a POOP message and POOP values, and hand `get_content`'s answer back as Python's.
- A policy shows them as the program's own, `EmailPolicy(message_factory=<class 'EmailMessage'>)`. Two clones with the same callable are not equal, as in Python.

## Consequences

- A program's content manager, header factory and message factory work as a Python program's do.
- A message a content manager is handed is a new POOP message over the one `email` holds, so what it sets is set on that message.
- `tests/test_types/test_email.py` holds a content manager given both ways, a `message_factory` and a `header_factory`.
