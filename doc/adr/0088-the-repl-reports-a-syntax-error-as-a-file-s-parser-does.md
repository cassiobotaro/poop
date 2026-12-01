# 88. The REPL reports a syntax error as a file's parser does

Date: 2026-12-01

## Status

Accepted

Amended by [90. The REPL shows the report that points further into the input](0090-the-repl-shows-the-report-that-points-further-into-the-input.md)

## Context

The REPL learns of a syntax error from `codeop`, which decides whether an input is unfinished or wrong. `codeop` compiles the input with no newline after it. A file, `-c` and standard input are parsed by `ast.parse`, which reads the text as if a newline ended it.

For a mistake at the token that ends a line, CPython's position depends on that newline. `x = 1 +` is reported at offset 8 from a file, past the last character, and at offset 0 at the prompt, which the REPL drew under the first column. `if x` is reported one column further from a file than at the prompt.

Compared on 3.15 over 236 inputs, the two reports are the same for 178 and the position differs for 50: 47 with offset 0 and 3 one column short. In all 50 the file's report points at the mistake.

ADR 86 keeps the position CPython reported. The hint for `x.print().` said to drop the period under a caret that pointed at the `x`.

## Decision

We will have the REPL report, for an input `codeop` refuses, the error a file's parse of the same text raises: its sentence, its hint and its position. `codeop` goes on deciding what is unfinished.

We will keep `codeop`'s own report for a text a file's parser accepts. `return` at the prompt is refused by `compile` after the parse, and answers `'return' outside function` as before.

We considered reading offset 0 as the end of the line. It fixes 45 of the 50. The two with a trailing comment would point after the comment, and the three a column short would stay short. We considered compiling the input with a newline appended inside the REPL. `codeop` already does that to tell an unfinished input from a wrong one, and discards the error, so reaching it means copying `codeop`'s protocol. We considered leaving the caret where it was.

## Consequences

A syntax error reads the same at the prompt as from a file, since it is the same report.

An input `codeop` refuses is parsed a second time, once per refusal.

The REPL relies on the file's parser and `codeop` agreeing that a text is wrong. Where they disagree it shows `codeop`'s report, with the position as CPython gave it.

Two statements pasted as one input are refused by `codeop` with `multiple statements found while compiling a single statement`. Where the pasted text also fails a file's parse, the REPL shows that error in its place.

The position is still CPython's, as ADR 86 has it. The REPL shows the one CPython gives a file.
