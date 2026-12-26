# 333. A field or an argument is the program's under any name

Date: 2026-12-26

## Status

Accepted

Amends [277. A value a program's class holds is read before the class side](0277-a-value-a-program-s-class-holds-is-read-before-the-class-side.md)

Amends [143. Argparse is an injected class mirroring the argparse module](0143-argparse-is-an-injected-class-mirroring-the-argparse-module.md)

Amends [250. A manager holds POOP values in a forked server](0250-a-manager-holds-poop-values-in-a-forked-server.md)

## Context

Every POOP value answers messages Python's do not, `format`, `dir`, `print` and `hash` among them, and every class answers `name`, `superclass` and the rest of its class side. A program names its own data with the same words, and three places read POOP's message where the program's value was meant:

- ADR 277 made a class answer the plain value it holds under a class-side name, so `name: str = "anon"` became a field's default. A field with no default holds nothing, and `dataclasses`, which reads a default off the class, was still answered the class-side block. `name: str` followed by `age: int` was refused with `non-default argument 'age' follows default argument 'name'`, and as the last field it was no longer required: `P(3)` built `P(age=3, name=<block>)`.
- `args.format` answered a block for a parser with a `--format` option, since every object answers `format`. So did `args.dir`, `args.hash`, `args.print`, `args.repr` and `args.class_name`.
- `ns.format` on the `Namespace` of a `Multiprocessing.Manager()` answered a block too, whatever a process had stored there.

In Python the three classes have no such names, and each answers the program's value.

## Decision

- `dataclass` gives each field named as a class-side message, with no value in the class's body, the bare `field()` it stands for. `dataclasses` reads there is no default, and takes the `field()` off the class. A class with a value under the name keeps it, as ADR 277 says.
- An `Argparse.Namespace` and a manager's `NamespaceProxy` answer the value held under a name before the message of that name. A name neither holds is still the message.
- `Argparse.Namespace` answers `includes`, for Python's `"format" in args`.

We considered refusing such a name, as a named tuple refuses a field that hides one of its messages (ADR 113). A command's options are its interface and are not renamed for POOP, and Python takes them all.

## Consequences

- A dataclass, a parser and a managed namespace carry over from Python with the names they have.
- `args.print()` calls the value of `--print` where the parser has that option. `f"{args}"` and `str(args)` still show the namespace.
- A message sent to a `NamespaceProxy`, `n.print()` included, first asks the manager for a field of that name.
