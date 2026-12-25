# 322. Logging answers LoggerAdapter

Date: 2026-12-25

## Status

Accepted

Amends [142. Logging is an injected class mirroring the logging module](0142-logging-is-an-injected-class-mirroring-the-logging-module.md)

## Context

ADR 142 left `LoggerAdapter` out of `Logging` for a later change. It is how a Python program adds the same context, a user or a request, to every message of a logger, and ADR 286 makes its absence a bug.

In Python an adapter is written over the messages of the logger it holds. A program subclasses it and overrides `process`, and one adapter may hold another. It could be mirrored by wrapping a native adapter, as `Logger` wraps a native logger, or written over POOP's own `Logger`.

## Decision

`Logging.LoggerAdapter(logger, extra=None, merge_extra=False)` is a POOP class with no native adapter behind it.

- It answers `debug`, `info`, `warning`, `error`, `exception`, `critical`, `log`, `process`, `isEnabledFor`, `setLevel`, `getEffectiveLevel` and `hasHandlers`, and `logger`, `extra`, `merge_extra` and `name` as attributes, the first three assignable.
- Each logging message goes to `log`, which asks `isEnabledFor`, hands `process` the message and a `dict` of the keywords, and sends the logger what `process` answered. A subclass's version of any of them is the one used.
- `logger` is any object that answers those messages, and `extra` any value a subclass's `process` reads. Neither is checked when the adapter is built, as in Python.
- `process` must answer a pair of the message and a `dict`. Anything else is refused with `#process must answer a (msg, kwargs) tuple, got an int`.

Left out: `warn`, deprecated since Python 3.3, as on `Logger`, and `manager`, which `Logger` does not answer.

## Consequences

A record names the program's line, as one logged straight through the logger does, however many adapters the message went through.

An `extra` that is not a `dict` is refused when a message is logged with it, not when the adapter is built.
