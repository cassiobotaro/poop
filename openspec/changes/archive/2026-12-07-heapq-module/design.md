# Design

The decision, its alternatives and its consequences are ADR 106
(`doc/adr/0106-heapq-is-an-injected-class-mirroring-the-heapq-module.md`).
This file keeps what is specific to the change.

## 1. `Heapq` is built like `Math`

`poop/types/heapq_.py` holds a `@final` class `Heapq(Object, name="Heapq")`
with `__slots__ = ()`, a `__new__` that refuses, and its functions as
`@staticmethod`s. `poop/transformers/heapq_.py` holds `NAMESPACE = {"Heapq":
Heapq}`, added to `_BINDING_SOURCES`, which also reserves the name against
shadowing.

## 2. The heap is the list's own storage

A POOP `List` keeps its elements in a native `list` (`_items`). The ten heap
functions hand that `list` to `heapq`, so the heap is changed in place, with
CPython's C implementation and its complexity, and the program's own `list`
sees every change. Anything else is refused before `heapq` sees it:
`#heappush expects a list, got a tuple`, where CPython would answer
`heappush() argument 1 must be list, not tuple`, a call spelling.

## 3. Comparing elements

`heapq` compares elements with `<`, which every POOP value answers as its
operator does. Elements that do not order among themselves are refused by
the comparison itself, in the words `list.sort` already uses (`str does not
understand #< with an int`).

## 4. `nlargest`, `nsmallest` and `merge`

`n` goes through `an_int`, each collection through `a_collection`, `key`
through `a_key` when present and `reverse` through `a_boolean`. `nlargest`
and `nsmallest` answer a `List`. `merge` answers a `Merge`, a one-shot POOP
iterator over `heapq.merge`'s generator, named `merge`: Python's class name,
`generator`, is a word POOP does not use (`no_yield`).

## 5. `IndexError`

`heappop`, `heapreplace` and their `_max` twins on an empty heap raise
`IndexError: index out of range`, `heapq`'s own sentence, as the mirror
`except_(IndexError, …)` catches.

## 6. `import heapq`

`no_import`'s table of mirrored modules gains `heapq`, with its sentence.
