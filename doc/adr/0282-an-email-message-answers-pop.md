# 282. An email message answers pop

Date: 2026-12-14

## Status

Accepted

Amends [145. Email is an injected class mirroring the email package](0145-email-is-an-injected-class-mirroring-the-email-package.md)

Amends [261. del removes a name or an attribute, as in Python](0261-del-removes-a-name-or-an-attribute-as-in-python.md)

## Context

Python removes a header with `del msg[name]`, which takes every header under the name and says nothing when there is none. POOP refuses the subscript, and `no_subscript` names `obj.pop(key)` as the substitute for `del obj[key]` (ADR 261), but an `Email` message did not understand `pop`, so a header could not be removed at all. ADR 261 recorded the gap.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- `Message.pop(name, failobj=None)` removes every header under `name` and answers what `get(name, failobj)` reads first, the first value removed.
- A name the message does not hold answers `failobj` and removes nothing, as `del` is silent about it. `pop` is POOP's, since Python's `Message` has no `pop`; it is named for the substitute `no_subscript` already gives.

## Consequences

- `del msg["Subject"]` has a POOP form, the one the refusal names.
- `EmailMessage`, `MIMEPart` and the `Mailbox` messages answer it too, as subclasses of `Message`.
