# Proposal

## Why

A syntax error reaches the reader as CPython wrote it: `parse` and the REPL
both build a `ParseError` from the `SyntaxError`'s own sentence. For most
mistakes that sentence is right. For the mistakes POOP itself invites, it is
either silent about the fix or recommends a construct POOP bans.

- **A message sent to a number literal.** `1.print()` is the first line many
  readers try, since `README.md` says every literal is an object. It answers
  `invalid decimal literal`.
- **`print` written as a statement.** `print "hi"` answers `Missing
  parentheses in call to 'print'. Did you mean print(...)?`, and `print(...)`
  is what `no_print` refuses. `exec "x"` gets the same advice.
- **An assignment to the answer of a message.** `no_subscript` sends a reader
  from `x[0] = 3` to `at`, and `x.at(0) = 3` is the next thing they write. It
  answers `cannot assign to function call here. Maybe you meant '==' instead
  of '='?`. `x.at(0) += 1` answers `'function call' is an illegal expression
  for augmented assignment`. The message they need is `at_put`.
- **A statement inside a block.** Every branch and every loop body in POOP is
  a `lambda`, which holds one expression. `lambda: return 1`, `lambda: raise
  ValueError`, `lambda: pass` and `lambda: x += 1` answer `invalid syntax`,
  and `lambda: x = 1` answers `cannot assign to lambda`. None says that a
  block cannot hold a statement, or what to write for the one attempted.

An inventory of what CPython says for the mistakes a POOP program invites
found these four families. A prototype of the detection, run over 66 programs
that fail to parse, hinted the 36 that belong to the four and none of the
other 30.

## What Changes

- **A syntax error carries a POOP hint when the mistake is one of the four.**
  CPython's sentence is kept and the hint follows it, unless the sentence
  names or recommends a construct POOP bans, in which case POOP's sentence
  replaces it. The position CPython reported is kept as it is.
  - `1.print()` answers `invalid decimal literal — a number takes a message in
    parentheses: (1).print(…)`.
  - `print "hi"` answers what `print("hi")` would: `print() is forbidden — use
    obj.print() instead`, the validator's own sentence.
  - `x.at(0) = 3` answers `cannot assign to the answer of a message — to
    change an element, write obj.at_put(key, value)`.
  - `lambda: return 1` answers `a block holds one expression, not a statement;
    a block answers its expression — drop the return`, and a statement a
    validator forbids answers that validator's sentence after the same
    opening.
- **The hint is the same from a file, `-c`, standard input and the REPL.**
- **The table behind `:explain` moves out of the REPL**, into a module the
  hints read too, so a hint that quotes a validator cannot drift from it.
- **New ADR**, 86: a syntax error is hinted from CPython's own report, and a
  hint that speaks for a validator quotes it.
- **`MIGRATION.md`** gains the note that a number literal needs parentheses
  before a message, and that a block holds one expression.

No program that parses today is affected: every case above already fails.

## Capabilities

### New Capabilities
- `syntax-error-hints`: which syntax errors POOP adds a hint to, the sentence
  for each, and that every other syntax error keeps CPython's.

### Modified Capabilities
<!-- none: `cli` and `repl` say where a diagnostic goes, not how a syntax
     error is worded; the new capability owns the wording for both. -->

## Impact

- Code: a new `poop/explain.py` (the snippet table and its lookup, moved from
  `poop/repl.py`), a new `poop/syntax_hints.py`, `poop/parser.py`,
  `poop/errors.py` (`ParseError.from_syntax_error` takes the sentence to
  carry), `poop/interpreter.py` and `poop/repl.py`.
- Tests: a new `tests/test_syntax_hints.py` with the inventory, and
  `tests/test_parser.py`, `tests/test_interpreter.py`, `tests/test_repl.py`
  and `tests/test_cli.py` for the four ways a program is read.
- Docs: `MIGRATION.md`, `doc/adr/0086-*.md`. `README.md` already shows
  `"Hello, World!".print()`, a string, and is not edited.

## Out of scope

- **Smalltalk habits.** `x := 1`, `x print` and `x at: 0` answer `invalid
  syntax`. The first is easy to recognise; the other two are two names in a
  row, which is also what a missing operator or a missing comma looks like, so
  a hint would appear where it does not belong.
- **Two expressions in one block.** `lambda: a.print() b.print()` answers
  `invalid syntax. Perhaps you forgot a comma?`, and nothing in CPython's
  report tells it from a real missing comma.
- **`del x.at(0)` and `for x.at(0) in xs`.** Both are refused once they parse,
  by `no_del` and `no_loops`, and CPython's sentences for them recommend
  nothing.
- **Errors `compile` raises after a successful parse**, such as a `return`
  outside a method. They reach the reader as an `ExecutionError` through the
  executor, not as a `ParseError`.
- **A second parser.** The hints read what CPython's parser reports. They do
  not tokenise or scan the program themselves.
