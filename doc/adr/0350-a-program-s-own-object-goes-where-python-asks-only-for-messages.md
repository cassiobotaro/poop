# 350. A program's own object goes where Python asks only for messages

Date: 2026-12-29

## Status

Accepted

Amends [340. An argument takes every kind Python takes](0340-an-argument-takes-every-kind-python-takes.md)

## Context

ADR 340 opened the arguments that take a buffer, a sequence, a mapping or a number to every kind Python takes. A file was left out. `Csv.writer` (ADR 115) and `Json.dump` (ADR 246) already wrote to any object that answers `write`, while `print`, `Pickle.dump`, `Zipfile.ZipFile`, `Contextlib.redirect_stdout`, `Sys.stdout` and some twenty others refused an object of a program's class: `#print's file must be a file opened as text, got a Log`.

Python asks a file for the messages it needs and never for its class. A logging filter is likewise any object that answers `filter`, and the `namespace` of `parse_args` is any object that holds attributes.

## Decision

We will take an object of a program's class wherever Python only sends it messages.

- A file is an object that answers `read` or `write`. The library sees a stand-in that sends the program's object each message it is asked, with POOP values, and hands back the native answer. `Subprocess` asks for `fileno` instead, as Python does.
- A filter given to `addFilter` is an object that answers `filter`.
- The `namespace` of `parse_args` is any object of a program's class. `argparse` sets each argument on it, and `parse_args` answers it. Only what the program put there counts as set. An argument may therefore be called `name`, a message every object of POOP's answers.

Every other wrong kind is refused as before, in the words of ADR 206.

## Consequences

- A program can collect what a library writes, or feed what it reads, with a class of its own.
- An object that answers `read` or `write` but lacks another message the library needs is refused later, when the message is sent: `In does not understand #seek`. The refusal no longer names the argument.
- `Pprint` still takes no `stream` (ADR 135).
