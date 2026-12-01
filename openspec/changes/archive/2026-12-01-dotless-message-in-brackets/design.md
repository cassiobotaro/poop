# Design

## Context

See `proposal.md`, *Why*, for the mistake and the inventory. What shapes the
mechanism:

- `hinted(exc, explain)` (`poop/syntax_hints.py`) reads a `SyntaxError`'s
  sentence, line and offset, and tries ten families in order. The last,
  `_a_message_without_its_dot`, matches `invalid syntax` at a name that
  follows a value and a space. It reads the name as a unary message, or as a
  keyword message when a colon follows, and takes the spelling from
  `SMALLTALK_SELECTORS` through `_in_poop`.
- That family's conditions are: the name is no Python keyword; the text
  before it ends in a name, a literal or a closing bracket and a space
  (`_follows_a_receiver`); the word before it is no keyword; the line does
  not open with a statement keyword, `return`, `lambda`, `not`, `await` and
  `yield` aside; and what follows the name is not `=` or a dot and a name.
- Run on 3.15, a `SyntaxError` also carries `end_lineno` and `end_offset`.
  For `invalid syntax. Perhaps you forgot a comma?` the range runs from the
  start of the first expression to the end of the second:

  | Program | Offsets | Text in the range |
  |---|---|---|
  | `f(x print)` | 3 to 10 | `x print` |
  | `f(x.at(0) print)` | 3 to 16 | `x.at(0) print` |
  | `f(x at: 0 put: 1)` | 3 to 7 | `x at` |
  | `f(a b(1))` | 3 to 9 | `a b(1)` |
  | `f(x=1 y=2)` | 5 to 8 | `1 y` |
  | `{k: 1 j: 2}` | 5 to 8 | `1 j` |
  | `f(a` and `  b)` on two lines | line 1, 3 to line 2, 4 | crosses the line |

- The report quotes one line, the one the error starts on. For a block
  written on a line of its own, `    lambda: x print`, the bracket it is in
  is not on that line.
- CPython gives this sentence to expressions only. `def f(a b):`,
  `f(lambda a b: 1)` and `from m import (a b)` answer a bare `invalid
  syntax`.
- `_keyword_parts` collects every `name:` at the selector's own bracket depth
  up to a `lambda`. It does not stop at a comma: `x at: 0, y at: 1` gives
  `at:at:` today.
- `tests/test_syntax_hints.py` holds 118 programs that must be hinted and 65
  that must keep CPython's sentence. Seven of the 183 answer the comma
  sentence.

## Goals / Non-Goals

**Goals:**

- One reading of "a name that is a message", used inside and outside
  brackets, so the two cannot drift apart.
- The new family tests CPython's exact sentence first, as every family does,
  so a reworded sentence falls back to CPython's text.
- `hinted` keeps its signature.

**Non-Goals:**

- Hinting two whole expressions side by side, or a range that crosses lines
  (`proposal.md`, *Out of scope*).
- Changing where the caret is drawn.
- Changing what the shipped family answers, the comma in a keyword selector
  aside.

## Decisions

### 1. Inside brackets the hint follows CPython's sentence (ADR 89)

ADR 89, written in the commit of group 3, amends ADR 87. In one line: a
message with no dot is hinted inside brackets too, after CPython's question
about the comma, and the hint opens with *or, if*.

The part of ADR 87 amended is "We will keep CPython's sentence, unhinted,
inside brackets" and the consequence that follows from it. The rest stands.

Alternatives the ADR weighs:

- *Leave it unhinted*, as ADR 87 has it. It is where most POOP code is
  written.
- *Hint only a name POOP knows*, one the selector table holds or every object
  understands. `f(a b)` would read as today, and so would `f(x area)`, a
  message of the reader's own class.
- *Replace CPython's sentence with the one given outside brackets.* `f(a b)`
  would lose the reading that is true of it.
- *The same tail as outside, with no "or".* After a question about a comma,
  `— if print is a message` reads as a condition on the comma.

### 2. The detection

The family is tried after `_a_message_without_its_dot`. The two never match
the same report, since each tests a different sentence.

It answers `None` unless the sentence is `invalid syntax. Perhaps you forgot
a comma?`, the range starts and ends on the same line, and the text in the
range, with its strings blanked, ends in a name. That name is the candidate
selector. The line is then split at the selector, the way CPython's offset
splits it outside brackets, and the shipped family's reading is asked the
same questions: `f(x print)` is read as `f(x ` before and `print)` at.

This gives, with no rule of its own:

- `f(1 2)`, `f(a b(1))` and `c.if_true(lambda: a.print() b.print())` are not
  hinted: the range does not end in a name.
- `f(a not b)`, `f(a b if c else d)` and `f(None print)` are not hinted: the
  word before the name is a keyword.
- `f(x=1 y=2)` and `f(a b = 1)` are not hinted: `=` follows the name.
- `class A(B C):` is not hinted: the line opens with a statement keyword.
- `f(x isNil ifTrue: [1])` proposes `obj.is_none()`, as `x isNil ifTrue: [1]`
  does outside brackets.

One rule is the family's own. When a colon follows the name, the bracket the
name is directly in is looked for on the line. A `[` or a `{` answers `None`:
`{k: 1 j: 2}` and `xs[a b: c]`. A `(`, or no bracket open on the line, reads
a keyword message.

Alternatives considered:

- *Require the parenthesis on the line.* In `examples/`, 47 lines open with
  `lambda`: the block is on a line of its own and its bracket on an earlier
  one. That layout would stay unhinted for a keyword message and be hinted
  for a unary one.
- *Read the lines above for the bracket.* `hinted` receives the report, not
  the source, and ADR 86 keeps the hints to the report.
- *No rule for `[` and `{`.* `{k: 1 j: 2}` would answer `or, if j: is a
  message`, where the line itself shows a dict.

### 3. A keyword selector ends at a comma

`_keyword_parts` stops at the first comma or semicolon at the selector's own
depth, as it stops at a `lambda`. Inside brackets the next argument follows a
comma: `f(x at: 0, y at: 1)` is `at:`, not `at:at:`.

The reading is shared, so `x at: 0, y at: 1` outside brackets changes from
`at:at:` and `obj.at_at(…)` to `at:` and `obj.at(…)`. It lands in a commit of
its own, before the family that needs it, with a scenario in *A message
written without its dot is hinted, conditionally*.

### 4. The sentence and the position

The hint is `<CPython's sentence> — or, if <selector> is a message, write
<spelling>`. Selector and spelling are computed as outside brackets, so a
selector reads the same in both places.

The `ParseError` keeps CPython's line and offset. The caret is under the
receiver, where CPython starts the range.

### 5. The documents

`MIGRATION.md`, *Coming from Smalltalk*: the paragraph under the table says
the hint "is given outside brackets only". It is rewritten to say what a
reader sees inside them, with the sentence quoted.

The module docstring of `poop/syntax_hints.py` and the comment on
`_a_message_without_its_dot` say the same thing and change with the code.

`README.md` does not describe the hints and is not edited.

## Risks / Trade-offs

- [A missing comma is told *or, if b is a message*] → That is the trade ADR
  89 makes. CPython's question comes first and is unchanged, and what follows
  is true of `f(a b)` too. The test lists hold the missing commas that are
  hinted (`f(a b)`) beside the ones that are not (`f(1 2)`, `f(x=1 y=2)`,
  `{k: 1 j: 2}`).
- [A dict over several lines, two pairs on one line with no comma, is read as
  a keyword message] → The line shows no bracket, and the rule reads it as a
  parenthesis. The usual layout is one pair to a line, where the missing
  comma is at the end of a line and the range crosses lines, which is not
  hinted.
- [CPython rewords the sentence, or changes what its range covers] → The
  family stops matching, or stops finding a name at the end of the range, and
  CPython's sentence is shown. Pins of the sentence and both offsets fail on
  that upgrade.
- [`x at: 0, y at: 1` reads differently than before] → It read `at:at:`,
  which no reader meant.
- [The sentence is long] → `invalid syntax. Perhaps you forgot a comma? — or,
  if at:put: is a message, write obj.at_put(…)` is 94 characters. The report
  draws it on one line above the source line, as it draws every sentence.
