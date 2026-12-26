# 145. Email is an injected class mirroring the email package

Date: 2026-12-08

## Status

Accepted

Amended by [243. Email calls back with POOP values](0243-email-calls-back-with-poop-values.md)

Amended by [261. del removes a name or an attribute, as in Python](0261-del-removes-a-name-or-an-attribute-as-in-python.md)

Amended by [282. An email message answers pop](0282-an-email-message-answers-pop.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

## Context

A POOP program cannot build or read an e-mail message. `import email` is refused (ADR 9). ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. ADR 111 gave POOP the disk through `Path`, and ADR 114 made what is an attribute in Python an attribute in POOP.

The project owner asked for `email`: building and parsing messages, not sending them, which is `smtplib`'s work. Unlike the modules mirrored so far, `email` is a package whose work is spread over submodules a program reaches by their dotted names: `email.message.EmailMessage`, `email.parser.BytesParser`, `email.policy.default`, `email.utils.formataddr`, `email.errors.MessageError`. The package itself has four functions, `message_from_string`, `message_from_bytes`, `message_from_file` and `message_from_binary_file`. Beside these it carries the legacy `email.mime` classes, `email.header`, `email.charset`, the generators and the incremental `FeedParser`s, which `EmailMessage` and its policies replaced or hide.

ADR 144 mirrored `xml.etree.ElementTree` under the one name a program gives it. For `email` no one name covers the package: a program uses three or four submodules at once.

A header a message answers under the `default` policy is a `str` subclass carrying parsed attributes (`addresses`, `datetime`). A header value with a line break would let text from elsewhere add a header of its own (header injection); `email` refuses one when the header is set.

## Decision

`Email` is injected into every program beside the other injected classes. It has no instances.

- The package's four `message_from_*` functions are messages of `Email`, with `email`'s parameters but `_class`.
- The submodules are attributes of `Email`, under their names, as in Python: `Email.message`, `Email.parser`, `Email.policy`, `Email.utils` and `Email.errors`. Each is a class with no instances that holds Python's names: `Email.message.Message`, `MIMEPart` and `EmailMessage`; `Email.parser.Parser`, `HeaderParser`, `BytesParser` and `BytesHeaderParser`; `Email.policy`'s types and its six ready-made policies; every function in `email.utils.__all__`, and `localtime`; and the exceptions of `email.errors`.
- A message is a POOP type that answers the methods of Python's `Message`, `MIMEPart` and `EmailMessage`, but `get_charset`, `set_charset` and `set_raw`. Its headers are its collection: `msg.at(name)` is `msg[name]`, `msg.at_put(name, value)` adds a header as `msg[name] = value` does, `len`, `includes` and the collection messages walk the header names. `policy`, `preamble` and `epilogue` are attributes, assigned as in Python, and `defects` a read-only one (ADR 114).
- A header is answered as its text, a `Str`, without the attributes of `email`'s header objects. `Email.utils.getaddresses` and `parsedate_to_datetime` answer what those attributes held.
- A policy is a POOP type whose settings are read-only attributes, as Python's are, and whose `clone` answers a copy with some changed.
- A parser reads a `File` from `Path.open`, and the `message_from_*file` functions too.
- `email.errors`' exceptions are mirrored as module exceptions, reached through `Email.errors` only. Every defect a policy with `raise_on_defect` raises is `Email.errors.MessageDefect`, a `ValueError`, as Python's defects are.

`email.mime`, `email.header`, `email.charset`, `email.generator`, `email.headerregistry`, `email.contentmanager`, `email.iterators` and the `FeedParser`s are not mirrored. A program builds a message with `EmailMessage` and the content manager behind `set_content`, and writes it with `as_bytes` or `as_string`.

Refusals follow ADR 38: a wrong kind in POOP's words (`#message_from_string's s must be a str, got an int`, `#attach's payload must be a message, got an int`), and a wrong value in `email`'s own sentence (`There may be at most 1 To headers in a message`, `Header values may not contain linefeed or carriage return characters`).

## Consequences

- `import email`, and every import from it, is answered with `import is forbidden — email is already in scope as Email, as in Email.message_from_string(text)`. The general sentence lists `Email`.
- A program's own class named `Email` is refused as a shadow of an injected name.
- A ported program writes `Email.` in front of the dotted names it imported, and the Python documentation of each name applies.
- Header injection is refused as Python refuses it; POOP adds no guard of its own. `tests/test_types/test_email.py` pins the refusal.
- `del msg[name]` has no POOP form, as `del` is banned (`no_del`) and Python's `Message` has no other message that removes a header. A program that must remove a header builds the message without it.
- POOP still cannot send a message: `smtplib` is its own decision.
- `tests/test_types/test_email.py` holds each submodule to Python's `__all__`, less what is left out, and `EmailMessage` to Python's methods.
