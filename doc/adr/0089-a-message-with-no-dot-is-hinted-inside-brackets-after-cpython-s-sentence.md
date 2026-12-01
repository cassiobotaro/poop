# 89. A message with no dot is hinted inside brackets, after CPython's sentence

Date: 2026-12-01

## Status

Accepted

Amends [87. A Smalltalk spelling is hinted, and a guess says if](0087-a-smalltalk-spelling-is-hinted-and-a-guess-says-if.md)

## Context

ADR 87 hints a message written without its dot where CPython reports `invalid syntax` at the name. Inside brackets CPython reports `invalid syntax. Perhaps you forgot a comma?` with the offset at the first of two expressions, and ADR 87 keeps that sentence unhinted, since `f(a b)` has the same report. It records the cost: most POOP code is written inside a block's parentheses, so most of these mistakes are still unhinted.

A `SyntaxError` also says where the error ends, and no hint read that. On 3.15 the range of this sentence covers the two expressions CPython found side by side: `x print` in `f(x print)`, `x at` in `f(x at: 0)`, `a b(1)` in `f(a b(1))` and `1 2` in `f(1 2)`.

Of 126 programs written inside brackets, 117 answer the comma sentence. In 82 of them the range ends in a name that could be a message. `f(a b)` is one of the 82, and nothing in the report separates it from `f(x print)`.

A block is often written on a line of its own, with its bracket on the line above. In `examples/`, 47 lines open with `lambda`. CPython's report quotes the one line the error is on.

## Decision

We will hint, inside brackets, a missing comma's report whose range ends in a name. We will keep CPython's sentence and add the hint after it, opening with "or, if": `invalid syntax. Perhaps you forgot a comma? — or, if print is a message, write obj.print()`.

We will read that name as ADR 87 reads one outside brackets, under the same conditions and with the spelling from the same table.

We will read a name followed by a colon as a keyword message, except where the line shows the name directly inside `[ ]` or `{ }`: `xs[a b: c]` is a slice and `{k: 1 j: 2}` is a dict. A line that shows no open bracket is read as if its bracket were a parenthesis.

We considered leaving the mistake unhinted, as ADR 87 has it. We considered hinting only a name POOP knows, from the selector table or among the messages every object understands, which leaves `f(x area)` unhinted when `area` is a message of the reader's own class. We considered replacing CPython's sentence with the one given outside brackets, which takes from `f(a b)` the reading that is true of it. We considered the hint with no "or", which after a question about a comma reads as a condition on the comma.

For the keyword message we considered requiring the parenthesis on the quoted line, which leaves a block on a line of its own unhinted. We considered reading the lines above for the bracket, and ADR 86 keeps a hint to what CPython's report carries.

The rest of ADR 87 stands.

## Consequences

A missing comma between two names is told what would be true if the second were a message. `f(a b)` answers `invalid syntax. Perhaps you forgot a comma? — or, if b is a message, write obj.b()`. CPython's question still comes first.

A keyword message written directly in a list or a set keeps CPython's sentence: `[x at: 0]`.

A dict laid out over several lines, with two pairs on one line and no comma between them, is hinted as a keyword message would be. The line shows no bracket to tell them apart.

Two expressions side by side keep CPython's sentence when the second is more than a name, as in `c.if_true(lambda: a.print() b.print())`. So do two names on two lines, whose range crosses the line the report quotes.

The caret stays under the receiver, where CPython's range starts. Outside brackets it is under the selector.

The hints depend on CPython's range as well as on its sentence and offset. If a release changes what the range covers, this hint stops matching and CPython's sentence is shown.
