# Design

## Context

See `proposal.md`, *Why*. What shapes the mechanism:

- `Repl.runsource` (`poop/repl.py`) hands an input to
  `codeop.compile_command` with the symbol `single`. `None` means the input is
  unfinished. A `SyntaxError` means it is finished and wrong, and the REPL
  reports `self._interpreter.parse_error(exc)` through `report`, which draws
  the line and the caret from the error's line and column.
- `codeop` tries the input with a newline appended to tell an unfinished
  input from a wrong one, and raises the error from compiling the input as it
  was given, with no newline. CPython's position for a mistake at the token
  that ends the line is then offset 0, or the last character's column.
- `parse` (`poop/parser.py`) is how a file, `-c` and standard input are read:
  `ast.parse` in `exec` mode, which reads the text as if a newline ended it.
  It raises a `ParseError` already hinted.
- `Interpreter.parse_error(exc)` builds a `ParseError` from a `SyntaxError`
  raised outside `parse`. The REPL is its one caller.
- `hinted` (`poop/syntax_hints.py`) reads offset 0 as the end of the line
  since commit `a53e5f7c`. `ParseError.from_syntax_error` reads it as column
  0.

## Goals / Non-Goals

**Goals:**

- The REPL's report of a syntax error equals a file's for the same text
  because it is the same report, and not because two readings were made to
  agree.
- `codeop` goes on deciding what is unfinished.

**Non-Goals:**

- Changing what `report` draws for a line and a column.
- Rewording any sentence.

## Decisions

### 1. The REPL shows the file parser's report (ADR 88)

ADR 88, written in the commit of group 1. In one line: when `codeop` refuses
an input, the REPL parses the same text with `parse` and reports the
`ParseError` that raises; when `parse` accepts the text, it reports
`codeop`'s error as it does today.

Alternatives the ADR weighs:

- *Read offset 0 as the end of the line in `ParseError.from_syntax_error`.*
  It fixes 45 of the 50 inputs whose position differs. The two with a
  trailing comment would point after the comment, where a file's report
  points at it, and the three one column short would stay short. Each family
  would need a rule of its own, read off a report CPython did not mean to be
  read that way.
- *Compile the input with a newline appended.* `codeop` already does, to
  decide what is unfinished, and discards that error. Getting at it means a
  copy of `codeop`'s protocol inside the REPL.
- *Leave the caret.* The hint for `x.print().` then says to drop the period
  under a caret that points at the `x`.

### 2. `Interpreter.parse_error` takes the text

`parse_error(exc, source)` answers the `ParseError` that `parse(source)`
raises with this interpreter's explanations, and the one built from `exc` when
`parse` accepts `source`. The REPL passes both. It stays one method with one
caller, and the interpreter stays the one place that knows how to hint.

The file name `parse` is given does not reach the report: `report` draws from
the text the REPL hands it.

### 3. The reading of offset 0 leaves `hinted`

After decision 1 the REPL hands `hinted` a file's report, which has a column.
The reading of offset 0 added by `a53e5f7c` has no caller left, and a second
mechanism for the same symptom would outlive its reason. `hinted` answers
`None` for a report whose offset is below 1, as it does for one with no line.

It is group 2, a commit of its own, after the REPL no longer depends on it.

Alternative considered: *leave it as a safeguard.* It would guard a path the
tests of group 1 show is not taken.

### 4. The tests

`tests/test_repl.py` gains one test per scenario of the delta spec, each
asserting the caret's line as well as the sentence. The assertion on the
caret compares with what `poop -c` shows for the same text, read through
`Interpreter().transform_source` and `report`, so the test states the
requirement and not a column number.

`tests/test_interpreter.py` covers `parse_error(exc, source)` both ways: a
text `parse` refuses, and one it accepts.

The pin of what `codeop` reports for `x.print().`, in
`tests/test_syntax_hints.py`, moves to `tests/test_repl.py`, where it explains
the mechanism. The two tests of the offset-0 reading are replaced in group 2.

## Risks / Trade-offs

- [The file's parser and `codeop` disagree on whether a text is wrong] → Where
  `parse` accepts what `codeop` refused, `codeop`'s report is shown, which is
  today's behavior. The inventory has one such input, `return`.
- [The file's report is worse than `codeop`'s for some input] → In the 236
  programs of the inventory it never is: 178 are equal and 50 point at the
  mistake where `codeop` did not. Group 3 runs the comparison again on the
  final tree.
- [A wrong input is parsed twice] → Only when it is refused, once per refusal.
- [CPython changes what `codeop` reports] → The REPL no longer reads that
  report's position, except for a text a file's parser accepts.
