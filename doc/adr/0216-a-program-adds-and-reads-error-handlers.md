# 216. A program adds and reads error handlers

Date: 2026-12-12

## Status

Accepted

Amends [167. Codecs is an injected class mirroring part of the codecs module](0167-codecs-is-an-injected-class-mirroring-part-of-the-codecs-module.md)

Amends [214. Text is coded in every encoding Python has](0214-text-is-coded-in-every-encoding-python-has.md)

## Context

ADR 167 left `register_error`, `lookup_error` and the six `*_errors` functions out of `Codecs`, since they take or answer a function over a `UnicodeError` and POOP did not mirror the `Unicode*` classes. ADR 214 mirrored them, so a handler that catches one reads `encoding`, `object`, `start`, `end` and `reason`, and left the handler functions for a later decision.

A Python program adds an error handler with `codecs.register_error(name, handler)`: the handler takes the `UnicodeEncodeError` or `UnicodeDecodeError` and answers the replacement and the position to go on from, and any `encode` or `decode` that names the handler uses it. `codecs.lookup_error` answers a handler by name, and `strict_errors`, `ignore_errors`, `replace_errors`, `xmlcharrefreplace_errors`, `backslashreplace_errors` and `namereplace_errors` are Python's own, for a handler to fall back on.

The mirrors' constructors handed CPython the POOP values a program wrote, so `UnicodeEncodeError("ascii", "é", 0, 1, "bad")` failed with `argument 1 must be str, not str`, and a built one printed its arguments as a tuple rather than Python's sentence.

## Decision

`Codecs.register_error(name, error_handler)` takes a `str` and a block over the error. The block is handed the error as an `except_` handler is handed it, an `Error` that answers `encoding`, `object`, `start`, `end`, `reason`, `message()` and `raise_()`, and answers a `(replacement, position)` tuple, which crosses back as the natives it holds for CPython to check. The handler goes into Python's process-wide registry, as Python's does, so every `encode` and `decode` that names it uses it: `str.encode`, `bytes.decode`, `Codecs`, the incremental coders and `Path.open`'s `errors`. Python has no way to remove one, and neither has POOP.

`Codecs.lookup_error(name)` answers the block a program registered, the same one, as Python answers the same function, and for one of Python's handlers a block over the error that answers what Python's does.

`Codecs.strict_errors`, `ignore_errors`, `replace_errors`, `xmlcharrefreplace_errors`, `backslashreplace_errors` and `namereplace_errors` take a caught error or one the program built, and answer Python's `(replacement, position)`; `strict_errors` raises the error it is handed.

A failure is Python's. A handler that answers anything but a pair is `TypeError: encoding error handler must return (str/bytes, int) tuple`, an unknown name `LookupError: unknown error handler name 'nope'`, and a handler handed an error it does not handle, such as `namereplace_errors` a `UnicodeDecodeError`, `TypeError: don't know how to handle UnicodeDecodeError in error callback`. Something other than an error is refused in POOP's words: `Codecs.replace_errors(5)` is `#replace_errors expects a UnicodeError, got an int`.

`UnicodeEncodeError`, `UnicodeDecodeError` and `UnicodeTranslateError` are built from POOP values, handed to CPython as the natives they hold, and print Python's sentence: `UnicodeEncodeError("ascii", "é", 0, 1, "bad")` prints `UnicodeEncodeError: 'ascii' codec can't encode character '\xe9' in position 0: bad`. An argument of the wrong kind is refused naming its role: `#UnicodeEncodeError's encoding must be a str, got an int`.

## Consequences

- Every name of `codecs.__all__` is mirrored but `open`, `EncodedFile`, `getreader`, `getwriter` and the base classes `Codec`, `IncrementalEncoder`, `IncrementalDecoder`, `StreamReader`, `StreamWriter`, `StreamReaderWriter` and `StreamRecoder`. These open or wrap a file, which `Path.open` and `Io.TextIOWrapper` do, or are classes a Python codec extends.
- A handler a program registers stays registered for the rest of the process. Tests give each handler a name of its own.
