# 246. Json writes files and takes a program's coder

Date: 2026-12-13

## Status

Accepted

Amends [100. Json is an injected class mirroring the json module](0100-json-is-an-injected-class-mirroring-the-json-module.md)

## Context

ADR 100 left out `json.dump` and `json.load`, because POOP had no file, and `JSONEncoder`, `JSONDecoder` and the `cls` parameter, because `Json` has no instances and a program could not subclass a class of it. Both reasons stopped holding: a `Path` opens a `File` (ADR 111), `Io.StringIO` keeps one in memory (ADR 159), and a program subclasses a mirror's class, as it subclasses `Cmd.Cmd` (ADR 197) and `Unittest.TestCase` (ADR 196).

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

- `Json.dump(obj, fp, …)` sends each piece of text the encoder answers to `fp` as `write`, and `Json.load(fp, …)` decodes what `fp`'s `read` answers, as Python's do. `fp` is any object that answers the message: a `File`, an `Io.StringIO` or one of the program's own.
- `Json.JSONEncoder` and `Json.JSONDecoder` are Python's classes, built with Python's keyword parameters. An encoder answers `default`, `encode` and `iterencode`; a decoder answers `decode` and `raw_decode`. Their settings and hooks are attributes of the instance, as Python sets them, and are read each time the instance encodes or decodes.
- A program subclasses either. `dumps`, `dump`, `loads` and `load` take `cls` and `**kw`, and build `cls(**options)` with the options as POOP values, then send it `encode`, `iterencode` or `decode`, as Python does. With no `cls`, an extra keyword is refused as Python refuses it: `JSONEncoder.__init__() got an unexpected keyword argument 'loud'`.
- `encode` joins what `iterencode` answers, and `decode` asks `raw_decode`, so a program's override of either is used, as in Python.
- `iterencode` answers an iterator printed as `<iterencode>`, where Python answers a generator, a word POOP does not use, as `Difflib`'s iterators are named.

## Consequences

- `Json` holds every name of `json.__all__`.
- A `default` given to an encoder is asked before the class's `default` method, as Python's instance attribute shadows the method; reading `encoder.default` answers the method.
