# 134. Graphlib is an injected class mirroring the graphlib module

Date: 2026-12-08

## Status

Accepted

Amended by [328. An exception answers args and add_note](0328-an-exception-answers-args-and-add-note.md)

## Context

ADRs 94 to 112 made a set of Python's modules injected mirrors; every other module is its own decision. A POOP program that orders build steps, the tasks of a plan or the modules that import one another has to write a depth-first search by hand, and `import graphlib` is refused (ADR 9).

The project owner asked for `graphlib` under the rules set for `Math` and amended by ADR 114: the module is a class, what is an attribute in Python is an attribute in POOP, and a message lives on a POOP type only when Python has a method of that type behind it.

`graphlib.__all__` holds two names, both classes: `TopologicalSorter`, a graph a program fills with `add` and then walks with `static_order`, or step by step with `prepare`, `get_ready`, `done` and `is_active`; and `CycleError`, the `ValueError` raised when the graph has a cycle, whose second argument is the cycle. `TopologicalSorter` has no public data attributes. A node is any hashable object.

## Decision

`Graphlib` is injected into every program beside the other mirrored names. It has no instances, and both of its names are attributes, as `Statistics.NormalDist` and `Statistics.StatisticsError` are.

- `Graphlib.TopologicalSorter(graph=None)` builds a POOP `TopologicalSorter` around the native one. `graph` is a `dict` from a node to a collection of its predecessors. `add`, `prepare`, `is_active`, `done`, `get_ready` and `static_order` are its messages, with Python's parameters.
- A node is the POOP object the program gave: `get_ready` answers a `tuple` of the very objects `add` was sent, and a program's own objects are nodes as a `str` is.
- `static_order` answers a one-shot iterator, printed `<static_order>`, which a program walks with `next`, `do` or `list(…)`. Python's answers a generator; POOP has no generators to name it after, so it is named after the message, as `Heapq.merge`'s walk is.
- `Graphlib.CycleError` is a `ValueError` mirror, so `except_(ValueError, …)` catches it, as `except ValueError` does. A caught error answers `message`, not `args`, so the cycle is written into the message: `nodes are in a cycle: ['a', 'b', 'a']`, where CPython's text is the tuple of its two arguments.
- `TopologicalSorter`'s `__bool__`, which answers `is_active`, has no POOP form: POOP has no truthiness, and `is_active` is the message.

`graphlib`'s other refusals keep their sentence, with each method named as POOP names a message: `#prepare must be sent first`, `Nodes cannot be added after a call to #prepare`, `node 'x' was not added using #add`. CPython writes `prepare()` and `called`. A graph that is not a `dict` is refused in POOP's words: `#TopologicalSorter's graph must be a dict, got a list`.

## Consequences

- `import graphlib` and `from graphlib import TopologicalSorter` are answered with `import is forbidden — graphlib is already in scope as Graphlib, as in Graphlib.TopologicalSorter({"b": ["a"]})`. The general sentence lists `Graphlib` among the injected names.
- A program's own class named `Graphlib` is refused as a shadow of an injected name.
- A name a later Python adds to `graphlib.__all__`, or a method to `TopologicalSorter`, fails `tests/test_types/test_graphlib.py` until POOP answers it.
- A Python program that reads `err.args[1]` for the cycle reads it out of `e.message()` instead.
