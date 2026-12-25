# 318. An exception Python builds from its parts is built from them

Date: 2026-12-25

## Status

Accepted

Amends [63. Built exceptions have a POOP instance side](0063-built-exceptions-have-a-poop-instance-side.md)

Amends [139. Urllib.request reaches the network as Python does](0139-urllib-request-reaches-the-network-as-python-does.md)

Amends [157. Configparser is an injected class mirroring the configparser module](0157-configparser-is-an-injected-class-mirroring-the-configparser-module.md)

Amends [176. Xmlrpc is an injected class holding client and server](0176-xmlrpc-is-an-injected-class-holding-client-and-server.md)

## Context

Many of the standard library's exceptions are built from their parts, not from a sentence: `CalledProcessError(3, cmd)`, `Fault(402, "text")`, `NoSectionError("db")`. Python's `__init__` sets a field for each part and words the sentence from them. The mirrors answered those fields through properties a program could not assign, so Python's own `__init__` failed on them: a program that raised `Xmlrpc.client.Fault` from a server's method raised an `AttributeError` instead, and the client read that. `Subprocess`, `Smtplib`, `Netrc`, `Http.client`, `Async`, `Re` and `Argparse` each had some.

Others were built, and told less than Python's. ADR 157 decided that `Configparser`'s are built from a sentence, so `NoSectionError("db")` read `db` and had no `section`. A `JSONDecodeError`'s fields were native values, and `URLError`'s sentence lacked `<urlopen error …>`.

## Decision

- The mirror of an exception Python builds from its parts is built from the same ones, by Python's class, and answers its fields as POOP values. A field may be assigned, as in Python. `poop/types/_error_fields.py` holds how.
- Its sentence is Python's `__str__`, so `str(e)`, `message` and the uncaught report agree with Python's. `message` stays the message every POOP exception answers, where Python's `configparser` has an attribute of that name.
- `Configparser`'s exceptions take the section, the option or the line, as Python's do. This replaces ADR 157's choice.
- A `Fault` a program raises from a method of a server reaches the client as that `Fault`.

## Consequences

- `Configparser.NoSectionError("a sentence")` now reads `No section: 'a sentence'`, as in Python.
- `URLError`'s message changes from its reason to `<urlopen error reason>`; `reason` answers what it did.
- A program's subclass of such an exception may set fields of its own, and a handler reads them.
