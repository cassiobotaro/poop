# 183. Mailbox is an injected class mirroring the mailbox module

Date: 2026-12-08

## Status

Accepted

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

## Context

A POOP program that reads or files mail kept on disk, an mbox file or a Maildir, has `Email` (ADR 145) to parse one message and nothing to hold many. `import mailbox` is refused (ADR 9).

`mailbox.__all__` holds the base class `Mailbox`, five formats (`mbox`, `Maildir`, `MH`, `Babyl` and `MMDF`), a message class for each and their base `Message`, and five exceptions. A mailbox is a mapping from keys to messages; every message class subclasses `email.message.Message`, which `Email` already wraps as a POOP type. A format's constructor takes a path, a `factory` that builds a message from a file, and `create`.

In Python 3.15, `Babyl` cannot read back a message it has just added (`get_message` fails an internal `assert`), a labeled message cannot be read back after the file is reopened, and the mailbox's labels are read back as `bytes`.

## Decision

`Mailbox` is injected into every program beside the other injected classes. It has no instances. Its attributes are the module's types and exceptions, under Python's names.

- `Mailbox.mbox`, `Mailbox.Maildir`, `Mailbox.MH` and `Mailbox.MMDF` are POOP types built as Python's are, from `path`, `factory=None` and `create=True`. `path` is a `str` or a `Path`; `factory` is one of `Mailbox`'s message types, whose message iteration then answers, as in Python. The disk is reached with no sandbox (ADR 111).
- A mailbox is read and written with `Dict`'s spelling: `at`, `at_put`, `includes`, `get`, `pop`, `popitem`, `keys`, `values`, `items`, `len`, `clear` and `update`, beside Python's `add`, `remove`, `discard`, `get_message`, `get_string`, `get_bytes`, `iterkeys`, `itervalues`, `iteritems`, `flush`, `lock`, `unlock` and `close`. It is a collection of its messages, as iterating one is in Python. A key is an `int`, but a `Maildir`'s is a `str`.
- A message given to a mailbox is an `Email` message, a `str` or a `bytes`. A message read from one is a POOP type under Python's name, a subclass of `Email`'s `Message`: `Mailbox.Message`, `MaildirMessage`, `mboxMessage`, `MHMessage` or `MMDFMessage`, each with its format's flags, `From ` line, subdirectory, date, info or sequences. Built from a message of another format, it converts that format's state as Python does.
- `Maildir` and `MH` add their folders, `Maildir` its flags and info by key and `clean`, `MH` its sequences and `pack`; `mbox` and `MMDF` add `from_` to `get_string` and `get_bytes`.
- `Error`, `NoSuchMailboxError`, `NotEmptyError`, `ExternalClashError` and `FormatError` are mirrors, the four under `Error` and it under `Exception`. Their sentences name a path or a folder, so they pass through unchanged (ADR 38). A failure of the disk is the `OSError` mirror `Path` raises.

A missing key is a `KeyError` in POOP's words, `mbox has no key 9`, and an empty mailbox's `popitem` is refused as `Dict`'s is. `pop` and `get` answer their default, `None`, for a missing key, as Python's do.

Left out: `Babyl` and `BabylMessage`, which Python 3.15 cannot read back; `get_file`, whose answer is a file-like proxy, since `get_bytes` answers the same bytes; a `factory` that is a block, since Python's factory is handed a binary file; a file as a message given to a mailbox; and `Maildir.colon`, a class setting.

A wrong kind is refused in POOP's words, naming the message, as ADR 38 asks: `box.at("a")` on an `mbox` answers `#at's key must be an int, got a str`.

## Consequences

- `import mailbox` is answered with `import is forbidden — mailbox is already in scope as Mailbox, as in Mailbox.mbox("inbox")`. The general sentence lists `Mailbox`.
- A program's own class named `Mailbox` is refused as a shadow of an injected name.
- A mailbox Python wrote opens in POOP, and Python reads one POOP wrote.
- `Mailbox.Mailbox` answers `Mailbox` to `name()`, as Python's base class is named, and has no constructor.
- `tests/test_types/test_mailbox.py` holds `Mailbox` to `mailbox.__all__` less `Babyl` and `BabylMessage`: a name a later Python adds fails it until `Mailbox` answers it. Adding `Babyl` once Python reads it back is a new ADR.
