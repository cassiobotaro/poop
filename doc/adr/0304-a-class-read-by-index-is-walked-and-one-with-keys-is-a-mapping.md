# 304. A class read by index is walked, and one with keys is a mapping

Date: 2026-12-24

## Status

Accepted

Amends [287. A program's protocol methods answer the messages Python's builtins stand for](0287-a-program-s-protocol-methods-answer-the-messages-python-s-builtins-stand-for.md)

## Context

ADR 287 gives a program's class the message behind each slot it writes. Python's builtins do more with some slots than call them:

- `del obj[k]` calls `__delitem__`, which had no message, and `Operator.delitem` failed on such an object. It failed on a `deque` too, whose `pop` takes no index.
- An object with `__getitem__` and no `__iter__` is walked by index: `list(obj)`, `[*obj]` and `x in obj` work. POOP refused each.
- `x in obj` walks an object that has only `__iter__`, and `reversed(obj)` one with `__len__` and `__getitem__`.
- `dict(obj)`, `{**obj}`, `f(**obj)` and `d.update(obj)` read any object with `keys` and `__getitem__`. POOP took only its own mappings, so `dict(row)` of a `Sqlite3.Row` was refused.

## Decision

- A program's class that writes `__delitem__` answers `pop(k)`, which removes the entry and answers it.
- One that writes `__getitem__` and has no `__iter__` is walked by index, from zero until `IndexError`, and answers `iter`, `includes` and `slice`, which hands `__getitem__` a `slice`. With `__len__` it answers `reversed`.
- One that writes `__iter__` answers `includes`.
- A message or a slot the class or a base already holds is left to answer.
- What builds or updates a `dict` reads any object that answers `keys` and `at`.

## Consequences

- A Python sequence class with `__len__` and `__getitem__` runs unchanged, `list(obj)` and `obj.zip(…)` included.
- `at` still takes an index and `slice` a slice (ADR 24), so a `__getitem__` that forwards a slice to a `list` sends it `slice`.
