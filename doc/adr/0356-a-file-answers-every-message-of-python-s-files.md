# 356. A file answers every message of Python's files

Date: 2026-12-29

## Status

Accepted

Amends [111. Path is pathlib's Path and reaches the disk as Python does](0111-path-is-pathlib-s-path-and-reaches-the-disk-as-python-does.md)

Amends [159. Io is an injected class mirroring part of the io module](0159-io-is-an-injected-class-mirroring-part-of-the-io-module.md)

## Context

`File` (ADR 111) answered what every file of Python's answers: reading, writing, the position and the state. Python's `open` answers one of several classes, `TextIOWrapper` for text, `BufferedReader`, `BufferedWriter` or `BufferedRandom` for bytes and `FileIO` with no buffer, and each has messages of its own. `File` had none of them, so a program could not write bytes to `Sys.stdout`, change its encoding, or look at a file's first bytes without reading them. ADR 286 makes what a mirror refuses and Python's takes a bug. The project owner asked for the gap to be filled.

## Decision

`File` stays one class and answers all of them.

- Text: `buffer`, `errors`, `newlines`, `line_buffering`, `write_through` and `reconfigure`. Bytes: `raw`, `peek`, `read1` and `readinto1`. With no buffer: `readall` and `closefd`. Both text and bytes: `detach`.
- A message the file's own kind lacks in Python is refused as any message not understood is: `File does not understand #peek — Python's file of this kind does not answer it`.
- `buffer`, `raw` and `detach` answer a `File`, the same one at each send. Over a stream the program handed to `Io.TextIOWrapper`, they answer the program's own object, so `getvalue` is still there.

A class for each kind was the alternative. It would split what `Gzip.open`, `Tempfile`, `Subprocess` and the rest answer by classes a program has no name for, since `Io` leaves them out (ADR 159).

## Consequences

- `f.has_attr("peek")` is true of every file, where Python's `hasattr` is false of a text one. An attribute, `buffer` among them, is told apart as in Python.
- `Io`'s classes that open a file by its name stay out, as ADR 159 has them.
