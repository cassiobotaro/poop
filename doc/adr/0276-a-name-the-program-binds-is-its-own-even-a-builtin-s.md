# 276. A name the program binds is its own, even a builtin's

Date: 2026-12-14

## Status

Accepted

Amended by [289. A builtin's name in an annotation is not a read of the builtin](0289-a-builtin-s-name-in-an-annotation-is-not-a-read-of-the-builtin.md)

## Context

The builtins POOP answers with a message, `len`, `id`, `type`, `max`, `sum`, `input`, `format`, `hash`, `next` and the rest, were refused wherever their name stood: as a call, as a value, and as an assignment target, a parameter or a class body's field. A dataclass with `id: int = 0`, a method `def __init__(self, id, type)` and a local `max = xs.max()` were refused with `id() is forbidden`, a sentence about a call the program never wrote.

Python reads such a name from the program's own binding, and only an unbound one reaches the builtin. The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements. The builtins themselves are already out of reach at run time: they are not on the allow-list of ADR 40, so an unbound one answers `NameError` whatever the validators say.

## Decision

- A call-name validator refuses only a read of the name that no binding of the program answers, resolved as Python resolves it: the current scope, each enclosing function's, then the module's. A class body's names are seen by the class body alone.
- An assignment, a parameter, a field, a `del` and every other binding of such a name pass.
- `poop/validators/_scopes.py` holds the scope walk, shared by every call-name validator.

## Consequences

- `@dataclass class User: id: int = 0`, `def __init__(self, id, type)` and `xs.map(lambda max: max + 1)` run as in Python.
- `f = len`, `xs.map(len)` and `len(xs)` are refused with the message that names the substitute, as before.
- A read before the binding at module level answers `NameError`, as it does in Python.
