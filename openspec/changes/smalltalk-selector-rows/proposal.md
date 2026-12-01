# Proposal

## Why

`SMALLTALK_SELECTORS` (`poop/types/_selectors.py`) answers a Smalltalk selector
with the POOP message for it. Two readers depend on it. `does not understand`
says `Smalltalk's #collect is #map here`, and since `smalltalk-habit-hints`
the syntax hint for `xs collect: [ … ]` proposes `obj.map(…)`.

The table has 39 rows. A selector it lacks gets nothing useful from either
reader:

- **At run time**, the refusal falls through to a close match or to `try
  :methods`. Of 61 common selectors with a POOP answer and no row, 47 answer
  `try :methods` today. Three get a close match that names the wrong message:
  `perform` answers `did you mean #perm?`, `subclass` answers `did you mean
  #is_subclass?`, and `reverseDo` answers `did you mean #reverse?`, which
  reverses the list in place.
- **In a syntax hint**, the selector is spelled in snake case, whether or not
  any object understands that. `xs inject: 0 into: [ … ]` proposes
  `obj.inject_into(…)`, and `xs.inject_into(…)` then answers `try :methods`.
  The table holds `inject` and not `injectInto`, the key a two-part selector
  makes.

One row is wrong. `reject` answers `Smalltalk's #reject is #filter here`,
which keeps the elements the reader meant to drop. `MIGRATION.md` pairs
`reject:` with `filter_false`.

`MIGRATION.md` itself pairs seven more selectors with a POOP method that the
table does not hold: `inject:into:`, `respondsTo:`, `printString`, `perform:`,
a block's `value`, `on:do:` and `ensure:`.

## What Changes

- **`reject` answers `#filter_false`.**
- **61 rows are added**, for the selectors a Smalltalk reader meets in the
  Object, Boolean, Number, String, Collection, Dictionary, Block and Exception
  protocols and that POOP answers under another name. Each was run. The
  receiver has the message the row names, and the POOP code a row proposes
  does what the selector does. `design.md` lists every row with its proof.
  - A row that names a message: `injectInto` is `#reduce`, `asUppercase` is
    `#upper`, `respondsTo` is `#has_attr`, `signal` is `#raise_`.
  - A row that is a spelling, where no single message answers: `addFirst` is
    `.insert(0, item)`, `keysDo` is `.keys().do(lambda item: …)`, `asString`
    is `str(...)`, `new` is `Foo(…)`.
- **A block's selectors are answered to a block only.** `value`, `value:value:`,
  `on:do:` and `ensure:` are shown when the receiver answers `while_true`,
  which only a block does, so `(3).value()` keeps `try :methods`.
- **The syntax hints follow with no code change**, since they read the same
  table. `xs inject: 0 into: [ … ]` proposes `obj.reduce(…)`, and `Point new`
  proposes `Foo(…)`.
- **`MIGRATION.md`**, *Coming from Smalltalk*, says that a selector POOP
  spells differently is answered with POOP's spelling, at the prompt and when
  the program runs.

No program that runs today is affected. A row is read only while an unknown
message is being refused.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `does-not-understand`: seven requirements are added, one per protocol, each
  naming the selectors it maps.

## Impact

- Code: `poop/types/_selectors.py`, the table alone.
- Tests: `tests/test_types/test_does_not_understand.py`, whose probes gain a
  block, an exception class and a caught error; and
  `tests/test_syntax_hints.py`, where `xs inject: 0 into: …` now proposes
  `obj.reduce(…)`.
- Docs: `MIGRATION.md`. No ADR is written, since ADR 36 already decides what a
  row is and when it is shown, and no row departs from it.

## Out of scope

- **A selector that reads as its POOP message once in snake case**, where the
  close match finds it. `at:put:` is `at_put` and `whileTrue:` is
  `while_true`. The syntax hint computes that spelling and the close match
  names it at run time, so a row would add nothing. `ifFalse:ifTrue:` is the
  exception and has a row, since the close match does not reach
  `if_false_if_true` from it.
- **A selector that is a Python keyword at a call site.** `x.class()`,
  `x.not()`, `x.and(…)` and `x.assert(…)` are syntax errors before any message
  is sent, and `smalltalk-habit-hints` records why the hint for `x class`
  stays CPython's.
- **A selector that needs a lesson and not a spelling.** `Transcript show:`
  changes the receiver (`'hi'.print()`); `ifEmpty:ifNotEmpty:`, `isString`,
  `even`, `sqrt`, `squared`, `yourself`, `copyWith:`, `do:separatedBy:` and
  `keyAtValue:` have no message or short expression that answers them for
  every receiver.
- **A test that compares `MIGRATION.md`'s Smalltalk columns with the table.**
  The cells are written for a reader (`` `Foo respondsTo: #m` ``, `` `detect:` /
  `detect:ifNone:` ``), and a parser for them would be the test's own source
  of mistakes. Group 8 compares them by hand, once.
- **The label of a block.** `(lambda: 1).value()` answers `function does not
  understand #value`. The row is added; the receiver's name is as it is today.
