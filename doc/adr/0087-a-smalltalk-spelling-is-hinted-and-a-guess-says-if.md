# 87. A Smalltalk spelling is hinted, and a guess says if

Date: 2026-12-01

## Status

Accepted

Amends [86. A syntax error is hinted from CPython's own report](0086-a-syntax-error-is-hinted-from-cpython-s-own-report.md)

Amended by [89. A message with no dot is hinted inside brackets, after CPython's sentence](0089-a-message-with-no-dot-is-hinted-inside-brackets-after-cpython-s-sentence.md)

## Context

ADR 86 hints a syntax error from CPython's report. It records that the Smalltalk spellings `x print` and `x at: 0` keep CPython's sentence, since two names in a row are also what a missing operator or a missing comma looks like.

A reader who comes from Smalltalk writes those two spellings first, and both answer a bare `invalid syntax`.

Run on 3.15 over 155 programs written the way Smalltalk writes them, CPython's report separates more than ADR 86 assumed. Inside brackets, two names in a row answer `invalid syntax. Perhaps you forgot a comma?` with the offset at the first name. Outside brackets they answer `invalid syntax` with the offset at the second. A missing comma is in the first group. What shares the second report with a message is a slip such as `x = y z` or `retrun x`.

`does not understand` already answers a Smalltalk selector with POOP's message for it, from a table: `xs.collect(…)` answers `Smalltalk's #collect is #map here`.

## Decision

We will hint a name that follows a value and a space, where CPython reports `invalid syntax` at that name, as a message written without its dot. The hint opens with "if": `invalid syntax — if print is a message, write obj.print()`.

We will take the spelling the hint proposes from the table `does not understand` reads. A selector the table lacks is spelled as POOP spells its own, its parts joined by underscores: `at:put:` is `at_put`.

We will keep CPython's sentence, unhinted, inside brackets, for a Python keyword where the selector would be, and for a line that opens with a statement keyword.

We considered leaving the two spellings unhinted, as ADR 86 has it. We considered stating the hint as a fact, which tells `x = y z` something false. We considered narrowing the match until no slip passes, and nothing in the report separates `x = y z` from `x = y size`.

The rest of ADR 86 stands. The other Smalltalk spellings hinted with this one are `x := 1`, `^ x`, a block in brackets, `$a` and a period that closes a statement. CPython's report locates each of them, so they need no new decision.

## Consequences

A slip that is no message is told what would be true if it were one. `x = y z` answers `invalid syntax — if z is a message, write obj.z()`.

A message with no dot inside brackets keeps `invalid syntax. Perhaps you forgot a comma?`. Most POOP code is written inside a block's parentheses, so most of these mistakes are still unhinted.

A hint proposes a spelling whether or not the receiver understands it. `3 factorial` proposes `obj.factorial()`, and `does not understand` answers the rest when the program runs.

`poop/syntax_hints.py` reads `SMALLTALK_SELECTORS`, so a row changed there changes a hint as well as a runtime error.

The hint writes `obj` for the receiver, as a validator's sentence does, and never the reader's own receiver.
