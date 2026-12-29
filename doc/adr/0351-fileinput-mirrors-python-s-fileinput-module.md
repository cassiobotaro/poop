# 351. Fileinput mirrors Python's fileinput module

Date: 2026-12-29

## Status

Accepted

## Context

A program that works on the files it is given, or on standard input when it is given none, writes the choice, the loop over the files and the count of lines itself. Python's `fileinput` does it, and rewrites a file in place. ADR 286 closed the list of mirrored modules, and a new one enters only when the project owner asks for it. The project owner asked for `fileinput`.

## Decision

`Fileinput` is an injected class mirroring `fileinput`, and `import fileinput` is refused in favour of it.

- `Fileinput.input` and `Fileinput.FileInput` take Python's arguments and answer a `FileInput`, an iterator that answers the collection messages as a `File` does. Python's own object does the walking, so the files, the backups and the moment each is opened are Python's.
- `filename` answers the object the program gave, and `openhook` is handed it, as in Python: a `Path` in a list comes back as that `Path`. A name of the wrong kind is refused when the walk reaches it, as Python refuses it.
- With `inplace`, `#print` writes to the file being rewritten, because Python puts that file in the place of standard output and `#print` asks for it at each send.
- An `openhook` is a block that answers a `File`, or an object of the program's class that answers `readline`. `hook_compressed` and `hook_encoded` answer theirs.
- `has_next` reads one line ahead (ADR 30). `nextfile` and `close` drop that line, as `seek` does on a `File`, and `readline` answers it. `lineno` counts it once it is read.
- The functions of the module speak of the last `Fileinput.input`, one for the whole program, as in Python. Without one they raise `RuntimeError` in POOP's words, since Python's names the call `input()`.

## Consequences

`tests/test_types/test_fileinput.py` holds the class to `fileinput.__all__`, and `tests/test_python_parity.py` runs one program of it in both languages.

A program that asks `has_next` before `lineno` reads the number of the line ahead.
