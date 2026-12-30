# 159. Io is an injected class mirroring part of the io module

Date: 2026-12-08

## Status

Accepted

Amended by [317. What a mirror's object sends itself reaches the override](0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)

Amended by [356. A file answers every message of Python's files](0356-a-file-answers-every-message-of-python-s-files.md)

## Context

A POOP program that builds a CSV in memory, captures what it prints or reads bytes it already holds as text has no spelling for it, and `import io` is refused (ADR 9). `Path.open` answers a `File` (ADR 111), and `open` stays banned: a file on disk is opened by a path.

The project owner asked for `io` under the rules set for `Math` (ADR 94). `io.__all__` holds three kinds of names. `StringIO`, `BytesIO` and `TextIOWrapper` build streams over what the program already holds. `open`, `open_code`, `FileIO` and the four buffered classes open a file by its name. `IOBase`, `RawIOBase`, `BufferedIOBase`, `TextIOBase`, `Reader`, `Writer` and `IncrementalNewlineDecoder` are what a Python class builds on. The rest are the constants `SEEK_SET`, `SEEK_CUR`, `SEEK_END` and `DEFAULT_BUFFER_SIZE`, `text_encoding`, and the exceptions `UnsupportedOperation` and `BlockingIOError`.

## Decision

`Io` is injected into every program beside the other injected classes. It has no instances.

- `StringIO(initial_value, newline)` and `BytesIO(initial_bytes)` answer a stream in memory that is a `File`: it answers every message a `File` answers and goes wherever one goes. Each adds what Python's adds: `getvalue`, and `newlines` and `line_buffering` on a `StringIO`, `getbuffer` and `read1` on a `BytesIO`. `File` stops being final so the two can extend it.
- `TextIOWrapper(buffer, encoding, errors, newline, line_buffering, write_through)` takes a `File` opened as bytes and answers a `File` opened as text, which is what Python's `open` answers too.
- `text_encoding` answers what Python's answers. The constants are `int`s.
- `UnsupportedOperation` and `BlockingIOError` are mirrored under `OSError`. A `File` that refuses an operation, such as reading a file opened to write, now raises `Io.UnsupportedOperation`, which a handler for `OSError` still catches.

Left out:

- `open`, `open_code`, `FileIO`, `BufferedReader`, `BufferedWriter`, `BufferedRWPair` and `BufferedRandom`, which open a file by its name; `Path` does that.
- `IOBase`, `RawIOBase`, `BufferedIOBase`, `TextIOBase`, `Reader`, `Writer` and `IncrementalNewlineDecoder`, the bases and protocols of a Python class that defines a stream, which a POOP class cannot.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Io.BytesIO("a")` answers `#BytesIO expects bytes, got a str`. `io`'s own sentences, such as `illegal newline value: 'x'`, pass through.

## Consequences

- `import io` is answered with `import is forbidden — io is already in scope as Io, as in Io.StringIO()`. The general sentence lists `Io` among the injected names.
- A program's own class named `Io` is refused as a shadow of an injected name.
- Python's `UnsupportedOperation` also derives from `ValueError`; a mirror has one parent, so a POOP handler for `ValueError` does not catch it.
- `tests/test_types/test_io.py` holds `Io` to `io.__all__` less the fourteen names left out: a name a later Python adds fails it until `Io` answers it.
