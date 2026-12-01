# Design

## Context

See `proposal.md`, *Why*, for the defect and the measurement. What shapes the
fix:

- `Repl.runsource` (`poop/repl.py`) hands `codeop`'s `SyntaxError` and the
  input's text to `Interpreter.parse_error(exc, source)`. That method parses
  the text as a file. If the parse fails it answers that error, and otherwise
  the one built from `exc` (ADR 88).
- `parse` raises its `ParseError` from CPython's `SyntaxError`, so the file's
  own line and offset are on the error's `__cause__`.
- Run on 3.15, the two reports relate in three ways:

  | Input | The prompt's report | A file's report |
  |---|---|---|
  | `x = 1 +` | `invalid syntax`, line 1, offset 0 | `invalid syntax`, line 1, offset 8 |
  | `class A:`, `    pass`, `x.at(0) = 3` | `invalid syntax`, line 3, offset 1 | `cannot assign to function call here…`, line 3, offset 1 |
  | `c.if_true_if_false(`, `    lambda: x print,` | `invalid syntax. Perhaps you forgot a comma?`, line 2, offset 13 | `'(' was never closed`, line 1, offset 19 |

  In the first the prompt lost the position. In the second `codeop` stops at
  the dedent, before it reads the statement. In the third the file's parser
  reaches the end of the text and goes back to the open bracket.
- For `c.if_true(` followed by `    lambda: x print`, with nothing after the
  second name, `codeop` itself raises `'(' was never closed`. The two reports
  are the same.
- `tests/test_repl.py` compares what the prompt writes with what the same
  text shows from a file, through `_from_a_file`, for six inputs.
  `tests/test_interpreter.py` holds two tests of `parse_error(exc, source)`.

## Goals / Non-Goals

**Goals:**

- A mistake inside a bracket that is still open reads at the prompt as
  Python's console reads it, with POOP's hint.
- Every input measured that reads right today keeps its report.
- One rule, with no sentence of CPython's named in it.

**Non-Goals:**

- Changing what `codeop` refuses or reads as unfinished.
- Changing `hinted` or what `report` draws.

## Decisions

### 1. The report that points further is shown (ADR 90)

ADR 90, written in the commit of group 1, amends ADR 88. In one line: of the
prompt's report and the file's, the REPL shows the file's unless the prompt's
points further into the input.

The part of ADR 88 amended is "We will have the REPL report, for an input
`codeop` refuses, the error a file's parse of the same text raises". The
rest stands, with its consequence for two statements pasted as one input.

Alternatives the ADR weighs:

- *Leave it*, as ADR 88 has it. A message laid out one argument to a line
  answers `'(' was never closed` for a mistake in its first argument.
- *Show the prompt's report whenever the two sentences differ.* Of the 2060
  inputs measured it changes 298, and 141 of them lose their sentence for a
  bare `invalid syntax`: `codeop` stops at a dedent after a class body before
  it reads the statement.
- *Show the prompt's report when the file's sentence ends in `was never
  closed`.* It changes the 154 and two more, both for the worse: `x = (1`
  after a class body, and after another statement, would lose that very
  sentence. It also names a sentence of CPython's in the REPL.
- *Compile the input with a newline after it, as the prompt compiles it.* It
  answers what the file's parse answers, `'(' was never closed`.

### 2. How the two reports are compared

`Interpreter.parse_error` compares CPython's two errors, the one `codeop`
raised and the cause of the file's `ParseError`, by line and then by offset.
An offset CPython did not give counts as 0. The file's `ParseError` is
answered unless the prompt's error is strictly further. A tie is the file's:
where both point at the same place the file's sentence is the one ADR 88
chose.

The comparison reads CPython's positions and not the `ParseError`'s column,
which is `None` for a report with no position.

The prompt's report is built by `parse_error(exc, explain)`, as it is today
for a text a file's parser accepts, so it is hinted from `codeop`'s error.
That error carries its line's text and the end of its range, which the hint
for a message inside brackets reads.

### 3. The tests

`tests/test_interpreter.py` gains the two directions as cases of
`parse_error(exc, source)`: a mistake inside an open bracket, answered with
the prompt's report, and a statement after a class body, answered with the
file's.

`tests/test_repl.py` gains one test per new scenario of the delta spec, and
pins what `codeop` and a file's parse report for the input of the first, so
a release that changes either fails there.

## Risks / Trade-offs

- [An input not measured has a prompt's report that points further and reads
  worse] → None of the 2060 does. The rule is the prompt's only on a strict
  comparison, so a report that lost its position, offset 0, loses to any
  report on the same line.
- [The prompt's report points further by line but has no column] → It would
  be drawn with its caret under the first column, as every such report was
  before ADR 88. None of the 154 has it.
- [CPython changes where it points for an open bracket] → The pins fail, and
  the REPL shows whichever report then points further.
- [The rule rests on positions and not on what the sentences mean] → It is
  what separates the three relations of the table without naming a sentence.
  The measurement and the alternatives are recorded in ADR 90.
