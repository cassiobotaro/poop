# 205. numbers, threading, inspect, wsgiref and turtle stay out

Date: 2026-12-09

## Status

Accepted

Amended by [227. Threading runs a program's blocks on threads](0227-threading-runs-a-program-s-blocks-on-threads.md)

Amended by [228. Signal runs a block when a signal arrives](0228-signal-runs-a-block-when-a-signal-arrives.md)

Amended by [229. Multiprocessing runs a block in a forked process](0229-multiprocessing-runs-a-block-in-a-forked-process.md)

Amended by [258. Weakref mirrors Python's weakref module](0258-weakref-mirrors-python-s-weakref-module.md)

Amended by [269. Abc mirrors Python's abc module](0269-abc-mirrors-python-s-abc-module.md)

Amended by [274. Typing mirrors Python's typing module](0274-typing-mirrors-python-s-typing-module.md)

## Context

POOP mirrors one hundred and five standard library modules, each under its own decision (ADRs 94 to 204). Each of those ADRs records what it leaves out of its own module, but no decision records the modules the project owner looked at and declined. A reader who reaches for one gets the general sentence of `no_import` and has no record of why.

The project owner declined five modules, each for a reason that holds for its neighbours too:

- `numbers` defines abstract classes a program checks with `isinstance`. POOP has no `abc`, refuses `isinstance` in favour of the message `is_instance`, and an abstract hierarchy of number kinds does not fit a model where a number answers the messages it understands.
- `threading`, and with it `multiprocessing` and `signal`, starts work that runs beside the program. POOP runs one program on one thread; concurrency is `Async` (ADR 128), with no threads.
- `inspect`, with `ast`, `typing`, `abc` and `weakref`, reaches into the interpreter's own objects. POOP hides them: a program asks an object, through `dir`, `is_instance` and `does_not_understand`, and never reads a frame or a code object.
- `wsgiref` serves a web application. `Http.server` already serves a program's handler class (ADR 146), and a second way to do the same adds nothing.
- `turtle` draws on a Tk window. POOP has no graphical screen.

## Decision

These modules stay out, and the reasons above are the record. `MIGRATION.md`'s *What has no recipe* names them with a reason each.

An import of one keeps the general sentence of `no_import`, which lists what POOP injects.

## Consequences

- A module of the same kind as one of these, a concurrency module or an introspection one, starts from this decision: it needs a new ADR to come in.
- Nothing in the code changes.
