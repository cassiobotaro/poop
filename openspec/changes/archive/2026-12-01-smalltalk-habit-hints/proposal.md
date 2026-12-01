# Proposal

## Why

POOP is Python infected by Smalltalk, and a reader who comes from Smalltalk
writes Smalltalk's spellings first. Every one of them is a syntax error, and
CPython answers each with `invalid syntax` and nothing else:

- **An assignment.** `x := 1`.
- **A message with no dot.** `x print`, `x at: 0`, `x at: 0 put: 3`,
  `x > 3 ifTrue: [ … ]`.
- **A caret.** `^ x`, where a method answers.
- **A block in brackets.** `[ :x | x + 1 ]`.
- **A character.** `$a`.
- **A period closing a statement.** `x.print().`

`syntax-error-hints` left the first two out. Its proposal said `x print` and
`x at: 0` "are two names in a row, which is also what a missing operator or a
missing comma looks like", and ADR 86 records that they keep CPython's
sentence.

An inventory of 155 programs written the way Smalltalk writes them, run on
3.15, narrows that. CPython already tells the two apart where it can. Inside
brackets, two names in a row answer `invalid syntax. Perhaps you forgot a
comma?`, with the offset at the first name. Outside brackets the sentence is a
bare `invalid syntax`, with the offset at the second name. What is left to
share that report with a message is a slip such as `x = y z` or `retrun x`,
and a hint that says *if* is true of both.

Of the 155 programs, 22 parse and 133 do not. A prototype of the detection,
layered over the shipped hints, hinted 102 of the 133 and left 31 with
CPython's sentence. It changed four programs of the shipped test lists, the
ones `syntax-error-hints` recorded as left out: `x := 1`, `x print`,
`x at: 0` and `f = lambda: x := 1`.

## What Changes

- **Six more mistakes carry a hint.** CPython's sentence is kept and the hint
  follows it, as ADR 86 decides.
  - `x := 1` answers `invalid syntax — an assignment is written with =, not
    :=`. `self.x := 1` keeps its own sentence, `cannot use assignment
    expressions with attribute`, with the same hint. `x.at(0) := 3` answers
    what `x.at(0) = 3` answers today, and `lambda: x := 1` what `lambda: x =
    1` does.
  - `^ x` answers `invalid syntax — a method answers with return, not ^`.
    Directly after a block's colon it answers `a block holds one expression,
    not a statement; a block answers its expression — drop the ^`.
  - `[ :x | x + 1 ]` answers `invalid syntax — a block is written lambda x:
    …`, with the reader's own parameters: `[ :a :b | a + b ]` quotes `lambda
    a, b: …`.
  - `$a` answers `invalid syntax — a character is a string of one: 'a'`.
  - `x.print().` answers `invalid syntax — a statement ends with its line;
    drop the period`.
  - `x print` answers `invalid syntax — if print is a message, write
    obj.print()`, and `x at: 0 put: 3` answers `invalid syntax — if at:put: is
    a message, write obj.at_put(…)`.
- **A message's hint is conditional, and says so.** It opens with *if*,
  because `x = y z` has the same report. It is given only outside brackets,
  where CPython's sentence is the bare `invalid syntax`.
- **The spelling a message's hint proposes comes from the table `does not
  understand` reads.** `xs size` proposes `obj.len()` and `xs collect: [ … ]`
  proposes `obj.map(…)`, the rows `xs.size()` and `xs.collect(…)` are answered
  with today. A selector the table does not hold is spelled the way POOP
  spells its own: `ifTrue:ifFalse:` is `if_true_if_false`.
- **New ADR**, 87, amending ADR 86: a Smalltalk spelling is hinted where
  CPython's report locates it, and a hint that cannot tell a message from a
  slip says *if*.
- **`MIGRATION.md`** gains a section, *Coming from Smalltalk*, with what
  replaces each spelling.

No program that parses today is affected. Every case above already fails.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `syntax-error-hints`: six requirements are added, one per mistake, and
  *Every other syntax error keeps CPython's sentence* is reworded, since it
  counts "the four families".

## Impact

- Code: `poop/syntax_hints.py`, which gains the six families and reads
  `SMALLTALK_SELECTORS` from `poop/types/_selectors.py`. `hinted` keeps its
  signature, so `poop/parser.py`, `poop/interpreter.py` and `poop/repl.py` are
  not edited.
- Tests: `tests/test_syntax_hints.py`. Four programs move from the list that
  must keep CPython's sentence to the list that must be hinted.
- Docs: `MIGRATION.md`, `doc/adr/0087-*.md`, and the `Amended by` line in ADR
  86's Status.

## Out of scope

- **A message with no dot inside brackets.** `f(x print)` and
  `xs.do(lambda x: x print)` answer `invalid syntax. Perhaps you forgot a
  comma?` with the offset at the receiver, the report a missing comma gets.
  Most POOP code is inside a block's parentheses, so most of these mistakes
  are written there, and CPython's report cannot tell them from a missing
  comma.
- **Two expressions in one block**, for the same reason. `syntax-error-hints`
  left it out and nothing in the inventory changes that.
- **A block with no parameters.** `[ x print ]` gets the comma sentence, and
  `[ 1 ]` parses as a list.
- **Spellings that parse.** `#foo` and `#(1 2 3)` are comments, `x = 1.` is a
  float, `x.print(). y.print()` is one chain of messages, and `"a comment"`
  alone is a string. None raises a syntax error to hint.
- **A keyword as a selector.** `x class`, `x not` and `x and: [ … ]` fail at a
  Python keyword. The hint would have to guess past CPython's own reading of
  the word.
- **The receiver in the proposed spelling.** The hint writes `obj`, as every
  validator's sentence does. Quoting the reader's receiver would mean finding
  where an expression starts on a line that does not parse.
- **Rows the selector table lacks.** `inject:into:` proposes
  `obj.inject_into(…)`, since the table holds `inject` and not `injectInto`.
  The table is `does not understand`'s, and a row added there changes what a
  runtime error says. That is a change to the `does-not-understand`
  capability.
- **Radix numbers, binary selectors and comments in double quotes.** `16r1F`
  answers `invalid decimal literal`; `x ~= y` and `x -> y` fail at an operator
  Python does not have; `"note" x.print()` fails at the statement after the
  string. Each would be its own family for a spelling a reader meets once.
