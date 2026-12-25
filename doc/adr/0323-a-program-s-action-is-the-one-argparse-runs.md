# 323. A program's action is the one argparse runs

Date: 2026-12-25

## Status

Accepted

Amends [143. Argparse is an injected class mirroring the argparse module](0143-argparse-is-an-injected-class-mirroring-the-argparse-module.md)

Amends [317. What a mirror's object sends itself reaches the override](0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)

## Context

ADR 143 left `Action` subclasses out of `Argparse` for a later change, and ADR 317 kept them out. `add_argument` took an action's name or `BooleanOptionalAction`, and refused a class. An argument that sets two values, checks one against another or splits a pair needs one in Python, and ADR 286 makes the refusal a bug.

`argparse` builds the class itself, with settings it worked out from the names, and calls the object with the parser, the namespace, the values and the option string. Each of those is a native object, while the program's class reads POOP values.

## Decision

- `Argparse.Action` is a class a program subclasses and passes as `action=`. Its constructor takes `argparse`'s parameters.
- `add_argument` hands the subclass the settings `argparse` works out, and each one the program wrote as it wrote it. A keyword `add_argument` does not know goes to the program's action, as in Python; with any other action it is still refused.
- `__call__` is sent the POOP parser, a `Namespace` over the one being filled, the values, and the option string, or `None` for a positional. The base class's raises `NotImplementedError`, in POOP's words, since Python's name a dunder (ADR 38), and a `format_usage` the program writes is the one the help uses.
- `add_argument` answers the object the program's class built. Every action's settings are assignable, where ADR 143 made them read-only.

A program writes a value whose name it holds with `namespace.set_attr(self.dest, values)`, where Python calls `setattr`.

Left out: `ArgumentParser.register`, which gives an action a name to pass in place of its class, and subclasses of `BooleanOptionalAction`, which stays a class a program names and never builds.

## Consequences

`Argparse.Action(["-x"], "x")` builds an action, where it was refused as a class with no constructor.

An action refuses a value with `Argparse.ArgumentError(self, "…").raise_()`, which `argparse` reports as a usage error.
