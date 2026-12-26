# 317. What a mirror's object sends itself reaches the override

Date: 2026-12-25

## Status

Accepted

Amends [117. Calendar is an injected class mirroring the calendar module](0117-calendar-is-an-injected-class-mirroring-the-calendar-module.md)

Amends [139. Urllib.request reaches the network as Python does](0139-urllib-request-reaches-the-network-as-python-does.md)

Amends [142. Logging is an injected class mirroring the logging module](0142-logging-is-an-injected-class-mirroring-the-logging-module.md)

Amends [143. Argparse is an injected class mirroring the argparse module](0143-argparse-is-an-injected-class-mirroring-the-argparse-module.md)

Amends [159. Io is an injected class mirroring part of the io module](0159-io-is-an-injected-class-mirroring-part-of-the-io-module.md)

Amends [303. What a subclass overrides is what its module uses](0303-what-a-subclass-overrides-is-what-its-module-uses.md)

Amended by [323. A program's action is the one argparse runs](0323-a-program-s-action-is-the-one-argparse-runs.md)

Amended by [332. A session sends itself what a program's class overrides](0332-a-session-sends-itself-what-a-program-s-class-overrides.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

## Context

ADR 303 made a generator, a parser of options and a dialect use what a program's subclass overrides. Comparing the two languages over the other mirrors found five more that did not. Each hands the work to a native object, which sent the message to itself, so the program's method was accepted and never ran:

- `error` on an `ArgumentParser`: a program that raises its own exception was ended with status 2 instead. `format_help`, `print_usage` and the rest were ignored too, and a subcommand's parser was not of the program's class.
- `formatMessage` and `formatException` on a `Formatter`; `handle`, `filter`, `flush` and `close` on a `Handler`.
- `formatday` and the other steps of a `TextCalendar`, an `HTMLCalendar` or a `Calendar`, and `HTMLCalendar`'s CSS settings written in the class's body.
- `write` on an `Io.StringIO`, reached by `print(file=...)`, `Csv.writer`, `Json.dump` and everything else that takes a file.
- `get_method` on a `Request`: one that answers `HEAD` sent `GET`.

## Decision

- Each native object is built with a method for every message the program's class overrides, which hands it to the program's object and takes its answer back. `poop/types/_hooked.py` holds how. The mirror's own message goes past those methods to Python's, so an override may send `super()` the same.
- `ArgumentParser` answers `exit` and `convert_arg_line_to_args`, which ADR 143 left out, since an override of either is one Python calls. The parser of a subcommand is of its parent's class, as Python makes it.
- `Handler` answers `handleError` and `Formatter` answers `formatException`. The second is handed the caught exception, not Python's triple of class, exception and traceback: the exception carries the other two, and `record.exc_info` answers the same.
- A subclass of `Io.StringIO` or `Io.BytesIO` takes the arguments its own `__init__` names.

## Consequences

- An override that never ran now does. A program that carries one, and worked without it, changes what it does.
- A subclass that overrides none of these builds the same native object as before.
- `argparse.Action` subclasses and `register` are still left out.
