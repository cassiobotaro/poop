# 360. Logging.config finds what a text names in the program

Date: 2026-12-31

## Status

Accepted

Amends [142. Logging is an injected class mirroring the logging module](0142-logging-is-an-injected-class-mirroring-the-logging-module.md)

## Context

ADR 142 left `logging.config` out, and the project owner asked for it. `dictConfig` and `fileConfig` build handlers, formatters and filters out of a configuration that a program keeps apart from its code, often in a file.

The configuration names classes as text: `"class": "logging.StreamHandler"`, `"()": "app.filters.Quiet"`, `"stream": "ext://sys.stdout"`. Python imports the module the text names and reads the class off it. `fileConfig` goes further and runs `args = (sys.stdout,)` as code. A POOP program has no import, and what it can reach is what is in scope (ADR 9). An imported class would be Python's own object, which answers no message.

## Decision

`Logging.config` is a class held by `Logging`, with `dictConfig`, `fileConfig` and `DEFAULT_LOGGING_CONFIG_PORT`.

- A text is looked up among the names the program has in scope, and nothing is imported. A module goes by Python's name or by POOP's, `logging.StreamHandler` or `Logging.StreamHandler`, so a configuration written for a Python program configures a POOP one. `__main__.Shout`, or `Shout` alone, is a class of the program. Any other name is refused with `Cannot resolve 'app.Quiet': this program has no app in scope`, and so is a name that starts with an underscore.
- `args`, `kwargs` and `defaults` in a file are read, not run: literals, and names in scope. A call or an operation is refused.
- Python's own configurator does the rest, so the order, the defaults, `incremental`, `cfg://` and the sentences of a refusal are Python's.
- `listen` and `stopListening` are left out. They run a server that applies whatever configuration reaches its port, and Python's documentation warns that it can run code for anyone who connects.
- `DictConfigurator`, `BaseConfigurator`, the `Converting*` classes and `dictConfigClass` are left out. They are the machinery `dictConfig` is written with, and a program puts classes of its own in a configuration through `class` and `()`.

## Consequences

A configuration that names a third-party handler is refused, since POOP has none in scope.

A file whose `args` compute a value, `args=(os.path.join("a", "b"),)`, works in Python and is refused here. The value is written out, or the program uses `dictConfig`.

A program that needs a configuration from a socket reads it with `Socket` and hands it to `dictConfig`.
