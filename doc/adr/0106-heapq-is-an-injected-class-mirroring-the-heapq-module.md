# 106. Heapq is an injected class mirroring the heapq module

Date: 2026-12-07

## Status

Accepted

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and ADRs 95, 96, 97, 99 and 100 did the same for `random`, `statistics`, `decimal`, `re` and `json`; every other module is its own decision. A POOP program that wants a priority queue, or the few smallest elements of a large collection, writes a heap by hand, and `import heapq` is refused (ADR 9).

The project owner asked for `heapq` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `list` has no `heappush`, so the functions cannot be messages of `list`.

`heapq` is unlike the modules mirrored before it in one way: most of its functions change the `list` they are handed and answer `None` or the element they took out. A mirror that copied the elements out of the POOP `list` would leave the program's own `list` unchanged.

## Decision

`Heapq` is injected into every program beside the other injected classes. It has no instances.

Every name in Python 3.15's `heapq.__all__` is a message of the class, under that name and with `heapq`'s parameters:

- `heappush`, `heappop`, `heapify`, `heapreplace` and `heappushpop`, and their `_max` twins, take a POOP `list` and hand `heapq` the native `list` it keeps its elements in. The heap is changed in place, with CPython's own implementation, and the program sees every change on its own `list`. Each answers `None` or the element taken out, as Python's do.
- `nlargest` and `nsmallest` take any POOP collection and a `key` block, and answer a `list`.
- `merge` takes any POOP collections, a `key` block and `reverse`, and answers a lazy one-shot iterator named `merge`. Python answers a generator, a word POOP does not use, so the iterator is named after the message that made it, as `map` and `filter` are.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#heappush expects a list, got a tuple`), a wrong value in `heapq`'s own sentence raised as the mirror (`IndexError: index out of range`). Elements are compared with `<`, so elements that do not order are refused as `list.sort` refuses them.

## Consequences

- `import heapq` is answered with `import is forbidden — heapq is already in scope as Heapq, as in Heapq.nsmallest(2, [3, 1, 2])`. The general sentence lists `Heapq` among the injected names.
- A program's own class named `Heapq` is refused as a shadow of an injected name.
- A heap must be a `list`; a `tuple` or any other collection is refused, as Python's `heapq` refuses one.
- A name a later Python adds to `heapq.__all__` fails `tests/test_types/test_heapq.py` until `Heapq` answers it.
