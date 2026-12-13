# 343. A walrus binds a name as in Python

Date: 2026-12-13

## Status

Accepted

## Context

`no_walrus` refused `(name := value)` with `:= (walrus operator) is forbidden — use a separate assignment instead`. A block is one expression, so a Python program that reads a value and tests it in one place, `(line := f.readline()).len() > 0`, had no POOP form inside a block.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. A walrus is neither: it binds a name, as an assignment does.

## Decision

`no_walrus` is removed. A walrus binds a name in the scope it is written in and answers its value, as in Python. Inside a block it binds a name of the block.

The validators that guard an assignment's target guard a walrus's too, since both store to an `ast.Name`: a walrus cannot rebind a POOP builtin, a namespace name, `print` or a `_poop_` name.

## Consequences

- POOP runs 71 validators.
- A walrus in a block does not change a name outside it, as in Python, so `lambda: (total := total + x)` still cannot keep a running total. A message that changes an object does.
- The REPL's completer still refuses to evaluate a walrus, since completing a name must not bind one.
