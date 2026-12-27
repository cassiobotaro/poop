# 338. A list an object keeps is the one it answers

Date: 2026-12-26

## Status

Accepted

Amends [142. Logging is an injected class mirroring the logging module](0142-logging-is-an-injected-class-mirroring-the-logging-module.md)

Amends [143. Argparse is an injected class mirroring the argparse module](0143-argparse-is-an-injected-class-mirroring-the-argparse-module.md)

## Context

A mirror holds a Python object, and what that object keeps in a list or a dict is Python's own. Each read of `args.files` or `q.headers` built a POOP collection from it, so a program changed a copy: `args.files.append("c")`, `q.headers.at_put("Authorization", "x")` and `log.handlers.clear()` did nothing and said nothing, where Python changes the object. `args.files is args.files` was `False`.

## Decision

- What an object answers for a list or a dict it keeps is a POOP `list` or `dict` whose storage is Python's own: a program reads and changes the one the object has, and two reads answer the same object. `poop/types/_live.py` holds both directions.
- A collection the program hands over is kept as the program's: `choices=xs` is `action.choices` and `xs` at once, as in Python.
- An object of a class of the program's kept by one of Python's (`Namespace.m = Money(3)`) is answered back as itself.
- What Python makes anew each time, as `Logging.getHandlerNames()` or `config.sections()` do, still is.

`logger.handlers`, `logger.filters` and the others ADR 142 made read-only stay so: they are changed, not assigned.

## Consequences

- `tests/test_answers_keep_a_change.py` makes each object in both languages and asks every attribute Python answers one and the same collection for. `tests/test_types/test_live.py` sends such a collection every message a plain one takes.
- `Urllib.request.Request.headers` can be assigned, as in Python.
- A read costs a look-up of the collection already made, not a copy of what it holds.
