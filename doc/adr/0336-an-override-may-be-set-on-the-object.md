# 336. An override may be set on the object

Date: 2026-12-26

## Status

Accepted

Amends [332. A session sends itself what a program's class overrides](0332-a-session-sends-itself-what-a-program-s-class-overrides.md)

Amends [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

## Context

ADR 334 has every mirror's native object ask the program's class for the messages it overrides. It read the class once, as the object was made. Python reads the object each time, so a program may also write `parser.error = lambda message: ...` on one parser, or assign to its class later, and Python's methods use it.

In POOP the assignment was accepted, on an instance of a program's subclass, and never ran: `ArgumentParser.error`, `Handler.emit`, `Cmd.default`, `Random.random`, `TextWrapper.wrap`, `Repr.repr_int` and the rest. `JSONEncoder.default`, `ConfigParser.optionxform` and `Thread.run` worked, since POOP's own code sends them. A setting of a session, `FTP.passiveserver`, assigned to the class did not reach the sessions already open.

## Decision

- The native object of any class of the program's asks, at each message a program could override, whether the object or its class overrides it now, and runs Python's own method when neither does.
- A setting assigned to a class is the default of the sessions already open, as Python reads it, and is still kept by the session once assigned on it.
- `tests/test_overrides_reach.py` checks every class twice: with the overrides in the class, and with none, for the ones set later.

An instance of the mirror itself, `Argparse.ArgumentParser()`, still holds no state of its own (ADR 11): assigning to it is refused, and the refusal says that an object of a class the program defines can be given one.

## Consequences

- A program's subclass that overrides nothing has a native class made for each of its objects, which ADR 334 spared it. It takes a few tens of microseconds. A mirror's own instance pays nothing.
- What a program sets on one object is not sent to another of its class.
