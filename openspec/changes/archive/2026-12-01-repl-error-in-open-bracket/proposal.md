# Proposal

## Why

`repl-syntax-error-position` made the REPL report, for an input `codeop`
refuses, the error a file's parse of the same text raises (ADR 88). That put
the caret where `-c` draws it. It also changed what the prompt says for a
mistake inside a bracket that is still open:

```text
>>> c.if_true_if_false(
...     lambda: x print,
poop: '(' was never closed
  1 | c.if_true_if_false(
    |                   ^
```

`codeop` refuses that input at its second line with `invalid syntax. Perhaps
you forgot a comma?`, and Python's own console shows that sentence. A file
that holds the two lines ends there, so its parser goes back to the bracket
it found open. At the prompt the input has no end yet: the reader was still
typing the arguments.

`dotless-message-in-brackets` hints that comma sentence. Its integration
found that the hint does not reach the prompt for a message laid out one
argument to a line, which is how the examples write `if_true_if_false`.

Measured on 3.15 over 2141 inputs, of which the prompt refuses 2060. The
inputs are the programs of `tests/test_syntax_hints.py` and of the inventory
of `dotless-message-in-brackets`, every prefix of their lines, and each
one-line program placed in six layouts: an argument on a continuation line
with a comma after it, with none, and after another argument; an element of
a list among others; a line of a class body; and a statement after one.

- **154 are the case above.** The file's report is `'(' was never closed`,
  `'[' was never closed` or `'{' was never closed`, at a bracket on an
  earlier line, and the prompt's report is a mistake inside that bracket. The
  prompt's sentence is the comma sentence for 152,
  `expected 'else' after 'if' expression` for one and `invalid syntax. Maybe
  you meant '==' or ':=' instead of '='?` for one.
- **In all 154 the prompt's report points further into the text** than the
  file's, and it has a column.
- **In 1893 the file's report points as far as the prompt's, or further.**
  The other 13 are texts a file's parser accepts.

## What Changes

- **The REPL shows the report that points further into the input.** For an
  input `codeop` refuses, the prompt's report and the report of a file's
  parse of the same text are compared by line and then by column. The file's
  is shown unless the prompt's points further. On a tie it is the file's, as
  today.
  - `c.if_true_if_false(` followed by `    lambda: x print,` answers
    `invalid syntax. Perhaps you forgot a comma? — or, if print is a message,
    write obj.print()`, on line 2, with the caret under the `x`.
  - `x = 1 +`, `if x` and `x.print().` read as today: the file's report
    points further, to the end of the line the prompt's report lost.
  - `c.if_true(` followed by `    lambda: x print` still answers `'(' was
    never closed`. `codeop` says so itself, and so does Python's console.
- **New ADR**, 90, amending ADR 88: of the two reports, the REPL shows the
  one that read further.

Of the 154 inputs that change, 104 gain a hint, and all 154 open with the
sentence Python's console shows. No other input of the 2060 reads
differently.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `repl`: *A syntax error at the prompt points where a file's does* says the
  file's report is shown unless the prompt's points further, and gains the
  scenarios of a mistake inside an open bracket.

## Impact

- Code: `Interpreter.parse_error` in `poop/interpreter.py`. Its signature is
  unchanged, so `poop/repl.py` is not edited.
- Tests: `tests/test_interpreter.py` and `tests/test_repl.py`.
- Docs: `doc/adr/0090-*.md` and the `Amended by` line in ADR 88's Status.
  `README.md` and `MIGRATION.md` do not describe which report the prompt
  shows and are not edited.

## Out of scope

- **A block on a line of its own with nothing after it.** `c.if_true(`
  followed by `    lambda: x print` is refused by `codeop` with `'(' was
  never closed`, the sentence Python's console shows. The prompt's report and
  the file's are the same one.
- **Showing the prompt's report whenever its sentence differs from the
  file's.** Measured on the same inputs, that changes 298 of them, and 141
  lose their sentence for a bare `invalid syntax`. A statement typed after a
  class body with no blank line is refused by `codeop` at the dedent, before
  it reads the statement: `x.at(0) = 3` there would lose its hint.
- **Two statements pasted as one input.** `codeop` refuses them with
  `multiple statements found while compiling a single statement`, at line 1.
  A file's report of a mistake in the second statement points further and is
  shown, as ADR 88 has it. The REPL feeds a paste line by line, so the prompt
  does not produce such an input.
- **What `codeop` reads as unfinished.** Completeness stays `codeop`'s
  decision.
