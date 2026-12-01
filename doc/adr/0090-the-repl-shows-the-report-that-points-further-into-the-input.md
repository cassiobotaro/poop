# 90. The REPL shows the report that points further into the input

Date: 2026-12-01

## Status

Accepted

Amends [88. The REPL reports a syntax error as a file's parser does](0088-the-repl-reports-a-syntax-error-as-a-file-s-parser-does.md)

## Context

ADR 88 has the REPL report, for an input `codeop` refuses, the error a file's parse of the same text raises. `codeop` compiles an input with no newline after it and loses the position of a mistake at the end of a line, and the file's report has it.

A file's parse also reads the text as finished. For `c.if_true_if_false(` followed by `    lambda: x print,`, `codeop` raises `invalid syntax. Perhaps you forgot a comma?` on line 2, and Python's own console shows that sentence. A file that holds the two lines ends there, so its parser goes back to the bracket on line 1 and reports `'(' was never closed`. The REPL showed that, and the hint for a message with no dot inside brackets (ADR 89) did not reach the prompt for a message laid out one argument to a line.

Measured on 3.15 over 2141 inputs, the prompt refuses 2060. In 154 of them the file's report is `was never closed` at a bracket on an earlier line and the prompt's is a mistake inside that bracket. In all 154 the prompt's report points further into the text than the file's, and it has a column. In 1893 the file's report points as far as the prompt's or further. The other 13 are texts a file's parser accepts.

After a class body with no blank line, `codeop` stops at the dedent with a bare `invalid syntax` and does not read the statement. The file's report of `x.at(0) = 3` there starts at the same column and has the sentence.

## Decision

We will compare the two reports by line and then by column, and show the file's unless the prompt's points further into the input. On a tie we will show the file's.

We considered leaving the REPL as ADR 88 has it. We considered showing the prompt's report whenever the two sentences differ, which changes 298 of the 2060 inputs and leaves 141 with a bare `invalid syntax` in place of the sentence they have today. We considered showing the prompt's report when the file's sentence ends in `was never closed`, which changes the 154 and two more, `x = (1` after a class body and after another statement, where that sentence is the right one. We considered compiling the input with a newline after it as the prompt compiles it, and it raises what the file's parse raises.

The rest of ADR 88 stands. An input a file's parser accepts keeps `codeop`'s report.

## Consequences

A mistake inside a bracket that is still open reads at the prompt as Python's console reads it. Of the 154 inputs, 104 gain a hint.

No other input of the 2060 reads differently.

A bracket left open with nothing after the mistake still answers `'(' was never closed`: `c.if_true(` followed by `    lambda: x print`. `codeop` raises that itself, and the two reports are the same.

The rule reads positions and not what the sentences say. An input outside the measurement, where the prompt's report points further and says less than the file's, would show the prompt's.

Two statements held as one input keep ADR 88's consequence. `codeop` refuses them on line 1, and a file's report of a mistake in the second statement points further.

The prompt's report is built for every refusal, to be compared, where before it was built only for a text a file's parser accepts.
