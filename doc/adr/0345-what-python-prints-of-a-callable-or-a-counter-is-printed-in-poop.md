# 345. What Python prints of a callable or a counter is printed in POOP

Date: 2026-12-27

## Status

Accepted

Amends [105. Itertools is an injected class mirroring the itertools module](0105-itertools-is-an-injected-class-mirroring-the-itertools-module.md)

Amends [123. Operator is an injected class mirroring the operator module](0123-operator-is-an-injected-class-mirroring-the-operator-module.md)

Amends [124. Functools is an injected class mirroring the functools module](0124-functools-is-an-injected-class-mirroring-the-functools-module.md)

## Context

`Itertools.count(3)` printed `<count>` and `Operator.itemgetter(1)` printed `<itemgetter>`, where Python prints `count(3)` and `operator.itemgetter(1)`. The reason ADR 105 gives for `<count>`, that showing an infinite iterator must not walk it, holds for Python's text too: it reads the number the count is at and takes none.

## Decision

- `count` and `repeat` print as Python's: `count(3)`, `count(Decimal('1.5'), 2)`, `repeat('a', 2)`. The text follows the iterator, `count(4)` once `3` is taken, and an element `has_next` looked at is still to come, so it counts as not taken.
- `attrgetter`, `itemgetter`, `methodcaller` and `partial` print the text of Python's: `operator.itemgetter(1, 'a')`, `functools.partial(<class 'int'>, base=2)`. A block prints as a block does, `<block>`.
- The other iterators keep `<chain>`, `<cycle>` and the like, for which Python prints an address.

## Consequences

- `print` and `repr` of the six show what they were built with, which the REPL shows too.
