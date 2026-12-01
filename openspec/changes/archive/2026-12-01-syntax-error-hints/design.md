# Design

## Context

See `proposal.md`, *Why*, for the four families. What shapes the mechanism:

- A program is parsed in two places. `parse` (`poop/parser.py`) wraps
  `ast.parse` for a file, `-c` and standard input, and `Repl.runsource` asks
  `codeop.compile_command` whether an input is complete. Both turn a
  `SyntaxError` into a `ParseError` with `ParseError.from_syntax_error`, which
  copies `exc.msg` and converts the position.
- A `SyntaxError` carries its sentence (`msg`), the offending line (`text`)
  and a 1-based character offset into it. Run on 3.15, the offset is at the
  dot for `1.print()`, at the statement keyword for `lambda: return 1`, at the
  operator for `lambda: x += 1`, at the start of the target for `x.at(0) = 3`
  and at the `lambda` for `xs.do(lambda x: y = x)`.
- CPython's sentences for the four families are few and fixed: `invalid
  decimal literal`; `Missing parentheses in call to 'print'. Did you mean
  print(...)?`; `cannot assign to function call here. Maybe you meant '=='
  instead of '='?` and `'function call' is an illegal expression for
  augmented assignment`; and, inside a `lambda`, `invalid syntax`, `cannot
  assign to lambda` and `expression cannot contain assignment, perhaps you
  meant "=="?`.
- The REPL already knows how to turn a construct into its validator's
  sentence. `_EXPLAIN_SNIPPETS` (`poop/repl.py`) maps a topic such as `raise`
  to a snippet, `_explain_calls` adds every forbidden builtin as `name(x)`,
  and `:explain` runs the snippet through the interpreter's validators and
  prints what they answer. `tests/test_repl.py` checks that every message a
  validator composes is reachable from that table (ADR 56).
- An `Interpreter` holds its own validators, which a caller may replace.

## Goals / Non-Goals

**Goals:**

- One place decides whether a `SyntaxError` is one of the four, read by both
  parsers.
- A hint that speaks for a validator is that validator's sentence, fetched,
  never copied.
- A syntax error outside the four is byte for byte what it is today.

**Non-Goals:**

- Recognising a mistake CPython's report does not locate (`proposal.md`, *Out
  of scope*).
- Changing `:explain`'s behaviour. Its table moves; what it prints does not.

## Decisions

### 1. Hints are read off CPython's report — ADR 86

ADR 86, written in the commit of group 2. In one line: POOP parses with
CPython's parser and adds a hint by reading the `SyntaxError` it raises, its
sentence, its line and its offset, and a hint that speaks for a validator
quotes that validator through the `:explain` table.

Alternatives the ADR weighs:

- *Scan the source before parsing*, with `tokenize` or patterns over the text.
  It would catch the mistake before CPython words it, and would be a second
  reading of the program that can disagree with the first: a `1.print()`
  inside a string or a comment is not an error.
- *Write the hints as fixed sentences.* `print "hi"` would answer a copy of
  `no_print`'s sentence, which goes stale the day the validator's changes, as
  `no_import`'s did.
- *Leave CPython's sentences.* Two of them recommend what POOP forbids.

The rule for the sentence itself: CPython's is kept and the hint follows an em
dash, as in every validator's refusal, unless CPython's names a call (`cannot
assign to function call`) or recommends a banned construct (`Did you mean
print(...)?`), in which case POOP's replaces it.

### 2. `poop/explain.py` holds the table

`_EXPLAIN_SNIPPETS`, `_explain_calls` and `_explain_snippet` move from
`poop/repl.py` to a new `poop/explain.py`, with their names made public. The
REPL imports them. `Interpreter` gains `explain(construct)`, which answers the
sentences its validators give for a construct, an empty list for one with no
topic. `:explain` prints that list, and the hints read its first sentence.

The move is its own commit, with no behaviour change: the tests that import
the three names follow them.

### 3. `poop/syntax_hints.py` decides

One function, `hinted(exc, explain)`, answers the sentence to carry or `None`.
It takes the explanation as a function, so the module imports neither the
validators nor the interpreter. The four families, in the order they are
tried:

- **A number literal.** `msg` is `invalid decimal literal`, the character at
  the offset is a dot followed by a name, and the text before it ends in a
  decimal integer literal. A minus sign belongs to the literal only when what
  precedes it, spaces aside, is nothing or one of `=`, `(`, `[`, `{`, `,`,
  `:` or an operator, so `a - 1.abs()` quotes `(1)` and `x = -1.abs()` quotes
  `(-1)`.
- **A legacy statement.** `msg` matches `Missing parentheses in call to
  'NAME'`. The sentence is `explain(NAME)`, and CPython's stays if there is
  none.
- **An assignment to a call.** `msg` is one of CPython's two sentences for it.
  The tail names `at_put` when the target, the text from the offset to the
  assignment operator, holds `.at(`.
- **A statement in a block.** The text before the offset holds a `lambda` and
  its colon, and one of: `msg` is `invalid syntax` and the offset is at a
  statement keyword that directly follows the colon; `msg` is `invalid syntax`
  and the offset is at an augmented assignment operator still inside the
  block's expression, which is to say that no comma, semicolon or unmatched
  closing bracket lies between the colon and the operator at the block's own
  nesting level; `msg` is `cannot assign to lambda`; or `msg` starts
  `expression cannot contain assignment` and the offset is at the `lambda`
  itself. `return`, `pass` and the three assignment shapes have a sentence of
  their own; any other keyword answers `explain` of it, `from` standing for
  `import`.

Each test reads `msg` first, so a sentence CPython rewords stops matching and
its own text passes through, as `poop_message` degrades.

### 4. Both parsers ask the interpreter

`ParseError.from_syntax_error` takes an optional sentence to carry in place of
`exc.msg`, and still converts the position alone. `parse` takes an optional
`explain` and passes it to `hinted`. `Interpreter` passes its own to `parse`,
and gains `parse_error(exc)`, which the REPL calls where it builds a
`ParseError` today. A caller that hands `parse` no `explain` gets the hints
that need none and CPython's sentence for the rest.

### 5. The documents

`MIGRATION.md`, *Quick reference*, gains a row for a message sent to a number
(`(1).print()`), and *Control flow* a note that a block is one expression,
with what replaces `return`, `pass` and an assignment.

## Risks / Trade-offs

- [CPython rewords one of the sentences the detection reads] → The hint
  disappears and CPython's sentence is shown, which is today's behaviour.
  `tests/test_syntax_hints.py` pins each sentence against the real parser, so
  an upgrade fails there.
- [A hint appears where it does not belong] → Each family needs CPython's
  exact sentence and a shape at the offset it reported. The test module keeps
  the whole inventory: the cases that must be hinted and the ones that must
  not, among them `f(x.y = 1)` and `lambda: a.print() b.print()`.
- [A `lambda` earlier on the line is not where the error is] →
  `f(lambda: 1, x += 1)` fails at `+=` with a block before it that is already
  closed. The keyword rule requires the keyword to follow the colon directly,
  and the augmented rule requires the operator to be inside the block's
  expression, so that case keeps CPython's sentence while `f(lambda: g(a, b)
  += 1)` is hinted. The inventory holds both.
- [An interpreter built with other validators] → It explains with its own, so
  a hint quotes the validators that will read the program once it parses. With
  a validator removed, `explain` answers nothing and CPython's sentence stays.
- [`:explain` after the move] → Its tests import the table from the new
  module and run unchanged; group 1 is committed before any hint exists.
