# 213. Json checks a cycle only when check_circular asks

Date: 2026-12-12

## Status

Accepted

Amends [100. Json is an injected class mirroring the json module](0100-json-is-an-injected-class-mirroring-the-json-module.md)

## Context

`Json.dumps` walks its argument into natives before `json` sees it (ADR 100), and the walk refused a container that holds itself whatever `check_circular` said. Python's `json` with `check_circular=False` skips the check and recurses until `RecursionError`.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. A cycle refused against the program's own flag is neither.

## Decision

`Json.dumps` checks for a cycle when `check_circular` is true, its default, and refuses one with `json`'s sentence, `Circular reference detected`. With `check_circular=False` the walk keeps no record of the containers it is inside, and a cycle is walked until `RecursionError`, raised as its mirror, as in Python.

## Consequences

- `Json.dumps(xs, check_circular=False)` on a list that holds itself raises `RecursionError`, which `except_(RecursionError, …)` catches.
- The default is unchanged.
