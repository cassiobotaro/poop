# Proposal

## Why

`smalltalk-habit-hints` hints a message written without its dot: `x print`
answers `invalid syntax — if print is a message, write obj.print()`. It left
the same mistake unhinted inside brackets, where CPython answers `invalid
syntax. Perhaps you forgot a comma?`:

```text
$ poop -c 'xs.do(lambda x: x print)'
poop: invalid syntax. Perhaps you forgot a comma?
  1 | xs.do(lambda x: x print)
    |                 ^
```

ADR 87 records the cost: "Most POOP code is written inside a block's
parentheses, so most of these mistakes are still unhinted." The reason given
was that the report, a sentence and an offset at the first name, is the one a
missing comma gets.

The report holds one more thing, which no hint reads today: where the error
ends. For this sentence CPython's range covers the two expressions it found
side by side, so the text between the two offsets is `x print` for the program
above, `x at` for `f(x at: 0)`, `a b(1)` for `f(a b(1))` and `1 2` for
`f(1 2)`. A range that ends in a name is what a message without its dot looks
like. It is also what `f(a b)` looks like, and nothing separates the two, so
the hint keeps CPython's question about the comma and adds the other reading.

An inventory of 126 programs written inside brackets, run on 3.15: 3 parse, 6
answer another sentence and 117 answer the comma sentence. A prototype of the
detection hinted 82 of the 117 and left 35 with CPython's sentence.

- **65 are messages with no dot.** 60 are hinted. The five left are
  `f(None print)` and `f(True print)`, which the hint outside brackets leaves
  too, and three keyword messages written directly in a list or a set.
- **56 are missing commas and their neighbours.** 22 are hinted, the ones
  whose second expression is a bare name, such as `f(a b)`. 25 keep the comma
  sentence, 6 answer another sentence and 3 parse.
- **5 are two expressions in one block.** All keep the comma sentence.

Over the 183 programs of the shipped test lists, the prototype changed four:
`f(x print)`, `xs.do(lambda x: x print)`, `[ x print ]` and `f(a b)`.

## What Changes

- **A message with no dot is hinted inside brackets.** Where CPython reports
  `invalid syntax. Perhaps you forgot a comma?` over two expressions on one
  line and the second is a name, the sentence is kept and the hint follows it,
  opening with *or, if*:
  - `xs.do(lambda x: x print)` answers `invalid syntax. Perhaps you forgot a
    comma? — or, if print is a message, write obj.print()`.
  - `xs.do(lambda x: x at: 0 put: 1)` answers `invalid syntax. Perhaps you
    forgot a comma? — or, if at:put: is a message, write obj.at_put(…)`.
  - `f(xs size)` proposes `obj.len()`, from the selector table, as `xs size`
    does outside brackets.
  - `f(a b)` answers `invalid syntax. Perhaps you forgot a comma? — or, if b
    is a message, write obj.b()`. The missing comma is still the first thing
    the sentence says.
- **A block on a line of its own is hinted too.** The examples open a
  multi-line message with `(` and write the block on the next line, and the
  report quotes that line alone: `    lambda: x print` is hinted.
- **A name followed by a colon is a keyword message, unless the line shows it
  directly inside `[ ]` or `{ }`.** `{k: 1 j: 2}` is a dict missing its comma
  and `xs[a b: c]` is a slice. Both keep CPython's sentence.
- **A keyword selector ends at a comma.** `f(x at: 0, y at: 1)` is two
  arguments and proposes `obj.at(…)`. The same reading outside brackets
  answers `x at: 0, y at: 1` with `at:at:` and `obj.at_at(…)` today; it will
  answer `at:` and `obj.at(…)`.
- **The caret stays where CPython put it**, under the receiver. Outside
  brackets CPython points at the selector.
- **New ADR**, 89, amending ADR 87: a message with no dot is hinted inside
  brackets as well, after CPython's own sentence.
- **`MIGRATION.md`**, *Coming from Smalltalk*: the paragraph that says the
  hint "is given outside brackets only" is rewritten.

No program that parses today is affected. Every case above already fails.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `syntax-error-hints`: two requirements are added, one for a message with
  no dot inside brackets and one for how a name followed by a colon is read
  there. In *Every other syntax error keeps CPython's sentence*, the scenario
  *A message without its dot inside brackets* pinned `xs.do(lambda x: x
  print)` to the comma sentence; it now holds the case that still keeps it,
  the two names on two lines, and the requirement gains three near misses.
  *A message written without its dot is hinted, conditionally* gains the
  scenario of a selector that ends at a comma.

## Impact

- Code: `poop/syntax_hints.py`. `hinted` also reads the report's end, and
  keeps its signature, so `poop/parser.py`, `poop/interpreter.py` and
  `poop/repl.py` are not edited.
- Tests: `tests/test_syntax_hints.py`. Four programs move from the list that
  must keep CPython's sentence to the list that must be hinted.
- Docs: `MIGRATION.md`, `doc/adr/0089-*.md`, and the `Amended by` line in ADR
  87's Status.

## Out of scope

- **Two expressions in one block.** `c.if_true(lambda: a.print() b.print())`
  has a range that ends in `)`. Both sides are whole expressions, so a comma
  between them is the likelier fix, and CPython's sentence already says it.
- **Two names on two lines.** `f(a` followed by `b)` on the next line has a
  range that crosses lines. The report quotes one line, and the hints read
  the report (ADR 86).
- **A keyword message written directly in a list or a set.** `[x at: 0]` has
  the report of `xs[a b: c]`, so it keeps the comma sentence. Inside a
  parenthesis within that list, `[f(x at: 0)]`, it is hinted.
- **Finding the bracket a continuation line is in.** A line whose bracket
  opened on an earlier line is read as if that bracket were a parenthesis.
  A dict laid out over several lines, with two pairs on one line and no comma
  between them, is hinted as a keyword message would be. Telling them apart
  needs the lines above, which the report does not carry.
- **Moving the caret to the selector.** The position is CPython's, as *A hint
  keeps the position* requires.
- **`None`, `True` and `False` as the receiver.** `f(None print)` keeps
  CPython's sentence, as `None print` does outside brackets: the family reads
  a keyword before the name as the start of something else (`not print`,
  `await print`).
- **Hints the shipped family already gives inside brackets.** Where CPython
  answers a bare `invalid syntax` inside them, as for `f(lambda a b: 1)`, the
  shipped family matches on that sentence and hints today. This change does
  not touch it.
