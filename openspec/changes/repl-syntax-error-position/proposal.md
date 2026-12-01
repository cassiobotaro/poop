# Proposal

## Why

A syntax error at the end of an input points at the start of the line when it
is entered at the REPL's prompt, and at the mistake when the same text is run
any other way:

```console
$ poop -c 'x = 1 +'           >>> x = 1 +
poop: invalid syntax          poop: invalid syntax
  1 | x = 1 +                   1 | x = 1 +
    |        ^                    | ^
```

The REPL learns of a syntax error from `codeop`, which compiles the input with
no newline after it. A file's text is parsed with one. The mistakes CPython
reports at the token that ends a line have nothing to point at in the first
case, and the report differs.

An inventory of 236 inputs, compared both ways on 3.15:

- **178** get the same report.
- **47** get offset 0 at the prompt, which the REPL draws under the first
  column. A file's parse points past the last character, or at a trailing
  comment.
- **3** get a column one short at the prompt. `if x` answers `expected ':'`
  with the caret under the `x`, where a file's parse puts it after.
- **5** are unfinished inputs the REPL asks to go on.
- **3** are not about the position: two statements pasted as one input, an
  input only the prompt refuses (`return`), and one that is a valid program
  (*Out of scope*).

`smalltalk-habit-hints` met the first family while hinting `x.print().`, and
taught the hint to read offset 0 as the end of the line. The caret was left
where it was, and the second family was not known.

## What Changes

- **A syntax error at the prompt is reported as a file's parser reports it.**
  When `codeop` refuses an input, the REPL parses the same text the way a
  file's is parsed and shows that error: its sentence, its hint and its
  position. `x = 1 +` puts the caret after the `+`, and `if x` after the `x`.
- **Where a file's parser accepts the text, the REPL's own report stays.**
  `return` at the prompt keeps `'return' outside function`, which is raised
  after the parse.
- **The hint no longer reads offset 0 as the end of a line.** With the REPL
  handing over a file's report, no caller gives `hinted` a report without a
  position, and one that has none is not read for a hint.
- **New ADR**, 88: the REPL reports a syntax error as a file's parser does.

No program run from a file, `-c` or standard input is affected. At the prompt
the sentence of an error is as it was; where it is drawn changes.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `repl`: one requirement is added, that a syntax error at the prompt points
  where it points when the same text is run from a file.

## Impact

- Code: `poop/interpreter.py` (`parse_error` takes the input's text as well),
  `poop/repl.py` (it passes the text), `poop/syntax_hints.py` (the reading of
  offset 0 goes).
- Tests: `tests/test_repl.py`, `tests/test_interpreter.py` and
  `tests/test_syntax_hints.py`.
- Docs: `doc/adr/0088-*.md`. `README.md` and `MIGRATION.md` say nothing of
  where a caret is drawn, and are not edited.

## Out of scope

- **Two statements pasted as one input.** `codeop` refuses them with `multiple
  statements found while compiling a single statement`. The REPL feeds a
  paste line by line and runs each statement as it completes, so the buffer
  holds one. Where the pasted text also fails a file's parse, the REPL will
  show that error; where it does not, the sentence stays.
- **An error raised after the parse.** `return` at the prompt answers
  `'return' outside function` with no caret. A file's parser accepts it, and
  from a file it is the executor's error.
- **What `codeop` reads as unfinished.** `x = (1 +` asks for another line.
  Completeness stays `codeop`'s decision.
- **A caret drawn past a tab.** `x = 1 +` followed by a tab is drawn as a
  file's is, whatever a terminal makes of the tab.
