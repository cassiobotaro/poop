# Design

## Context

See `proposal.md`, *Why*, for the six spellings. What shapes the mechanism:

- `hinted(exc, explain)` (`poop/syntax_hints.py`) reads a `SyntaxError`'s
  sentence, line and offset and answers the sentence to carry, or `None`. It
  tries four families in order. Both parsers already call it, through
  `parse` and `Interpreter.parse_error`, so a family added there reaches a
  file, `-c`, standard input and the REPL with no other edit.
- The module has what the new families need: `_outline` blanks a line's
  string literals and gives each character's bracket depth, `_BLOCK_OPENING`
  and `_still_in_the_block` say whether a position is inside a `lambda`'s
  expression, `_sends_at` says whether a call is a send of `at`, and
  `_ONE_EXPRESSION` and `_CANNOT_ASSIGN` are the block sentences.
- Run on 3.15, the offsets are: at the `:=` for `x := 1`; at the start of the
  target for `self.x := 1` and `x.at(0) := 3`, whose sentences are `cannot
  use assignment expressions with attribute` and `… with function call`; at
  the `^`; at the first `:` inside the bracket for `[ :x | x + 1 ]`; at the
  `$`; at the end of the line for `x.print().`; and at the selector for
  `x print` and `x at: 0`.
- Inside brackets, two names in a row answer `invalid syntax. Perhaps you
  forgot a comma?` with the offset at the first name. Outside, the sentence is
  the bare `invalid syntax` with the offset at the second.
- `SMALLTALK_SELECTORS` (`poop/types/_selectors.py`) maps a Smalltalk selector,
  its colons dropped and its parts joined in camel case (`ifTrueIfFalse`,
  `detectIfNone`), to the POOP message that answers it, or to a spelling when
  no single message does (`first` is `.at(0)`). `does not understand` reads it:
  `xs.collect(…)` answers `Smalltalk's #collect is #map here`. For a name the
  table lacks, the runtime answers a close match or `try :methods`:
  `x.is_nil()` gets the second.
- `tests/test_syntax_hints.py` holds two lists, the programs that must be
  hinted with their sentences and the ones that must keep CPython's, and pins
  CPython's sentences and offsets.

## Goals / Non-Goals

**Goals:**

- Every new family reads CPython's exact sentence first, as the four do, so a
  reworded sentence falls back to CPython's text.
- A hint that proposes a message never invents a POOP name where the selector
  table has one.
- `hinted` keeps its signature.

**Non-Goals:**

- Hinting what CPython reports as a missing comma (`proposal.md`, *Out of
  scope*).
- Adding rows to `SMALLTALK_SELECTORS`.

## Decisions

### 1. A guess is hinted and says it is one (ADR 87)

ADR 87, written in the commit of group 6, amends ADR 86. In one line: a
Smalltalk spelling is hinted where CPython's report locates it, and where the
report cannot tell a message from a slip the hint opens with *if*.

ADR 86's consequence, that `x print` and `x at: 0` keep CPython's sentence,
is the part amended. The first five families need no new decision: each is
located by the report, which is ADR 86's own rule.

Alternatives the ADR weighs:

- *Leave the two unhinted*, as ADR 86 has it. They are the two spellings a
  Smalltalk reader writes most.
- *Hint them as a fact* (`a message is sent with a dot`). `x = y z` and
  `retrun x` would be told something false.
- *Narrow the match until no slip passes.* Nothing in the report separates
  `x = y z` from `x = y size`.

### 2. The families, in the order they are tried

After the four shipped families, which answer `None` for all of these:

- **An assignment with `:=`.** `msg` is `invalid syntax` and the offset is at
  `:=`. Inside a block's expression it answers the block's cannot-assign
  sentence. Otherwise it is hinted only at bracket depth 0, so
  `f(x.at(0) := 3)` keeps CPython's sentence, since `=` there would be a
  keyword argument. When `msg` is `cannot use assignment expressions with
  function call`, it answers what `_an_assignment_to_an_answer` answers,
  reading the target up to the `:=`, since ADR 86 replaces a sentence that
  names a call. Any other `cannot use assignment expressions with …` keeps its
  sentence and gains the hint.
- **A caret.** `msg` is `invalid syntax` and the offset is at `^`. With only
  spaces before it, the method sentence. Directly after a block's colon, the
  block sentence. Anywhere else it answers `None`, since `x = ^ y` is an
  operator missing its left operand.
- **A block in brackets.** `msg` is `invalid syntax`, the text before the
  offset ends in `[`, spaces aside, and the text at it is one or more `:name`
  and a `|`. The names are quoted, joined by a comma.
- **A character.** `msg` is `invalid syntax` and the offset is at `$` followed
  by a character that is neither a space nor a quote. `$'` never reaches
  here, since it opens a string.
- **A closing period.** `msg` is `invalid syntax`, nothing but spaces follows
  the offset, and the text before it ends in a period.
- **A message with no dot**, last because it is the widest. `msg` is `invalid
  syntax`; the offset is at a name that is not a Python keyword; the text
  before it ends in a space, and before that space in a name, a literal or a
  closing bracket, read off the blanked line; the word before it is not a
  keyword; and the line does not open with a statement keyword (`import os
  sys`, `class Foo Bar:`), `return`, `lambda`, `not`, `await` and `yield`
  aside. A name followed by `:` is a keyword message, and its parts are every
  `name:` at depth 0 of the rest of the line, up to a `lambda`. Otherwise it
  is a unary message, unless what follows is `=` (`x = 1 y = 2`) or a dot and
  a name (`x.print() y.print()`), which are two statements on one line.

### 3. The spelling a message's hint proposes

The parts are joined in camel case and looked up in `SMALLTALK_SELECTORS`. A
row that names a message gives `obj.<message>()`, with `…` between the
parentheses for a keyword message. A row that is a spelling is quoted as it
is, after `obj` when it opens with a dot. With no row, each part goes to snake
case and the parts are joined by underscores: `at:put:` is `at_put`,
`ifTrue:ifFalse:` is `if_true_if_false`.

`poop/syntax_hints.py` imports the table. It is data, the same for every
interpreter, so it is not passed in as `explain` is. `poop/types` imports
neither the parser nor the interpreter, and `poop/interpreter.py` imports the
executor, which loads `poop/types`, before the parser.

Alternatives considered:

- *Quote the selector as written* (`obj.isNil()`). The reader's next error is
  then `does not understand`, which does translate it. Two errors for what one
  can say.
- *Always snake-case, without the table.* `x isNil` would propose
  `obj.is_nil()`, which the runtime answers with `try :methods`.
- *Quote the reader's receiver* in place of `obj`. `proposal.md`, *Out of
  scope*.

### 4. The documents

`MIGRATION.md` gains `## Coming from Smalltalk`, before *What has no recipe*:
one table, a spelling and what replaces it. Group 1 creates it with its row
and each later group adds its own, so every row lands with the code that hints
it.

## Risks / Trade-offs

- [A slip is told *if z is a message*] → That is the trade ADR 87 makes. The
  sentence keeps CPython's `invalid syntax` first, and what it adds is true of
  `x = y z` too. The test lists hold the slips that are hinted
  (`x = y z`, `retrun x`) beside the ones that are not (`x = 1 y = 2`,
  `import os sys`), so a change in either direction fails there.
- [The hint proposes a message the receiver lacks] → `obj.factorial()` for
  `3 factorial` is how the message would be sent, whether or not `int`
  understands it. The runtime's `does not understand` answers the rest.
- [The table changes under the hints] → A hint's spelling follows the row, as
  intended. One test asserts a table row against a hint (`xs size`), so the
  link is not silently cut.
- [CPython rewords `invalid syntax`, or moves an offset] → The family stops
  matching and CPython's sentence is shown. The pins in
  `tests/test_syntax_hints.py` fail on that upgrade.
- [The REPL reads an unfinished line differently] → `codeop` decides whether
  `x.` or `[ :x |` is incomplete before any hint is asked for. Group 7 runs
  each family at the prompt and records what it finds.
