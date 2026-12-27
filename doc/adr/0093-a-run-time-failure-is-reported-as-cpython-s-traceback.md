# 93. A run-time failure is reported as CPython's traceback

Date: 2026-12-07

## Status

Accepted

Supersedes [65. The uncaught report shows the chain, nearest first, by CPython's rule](0065-the-uncaught-report-shows-the-chain-nearest-first-by-cpython-s-rule.md)

Amended by [342. A name not defined is hinted in the report](0342-a-name-not-defined-is-hinted-in-the-report.md)

## Context

The uncaught report of a run-time failure was `poop: <Kind>: <message>`, the deepest line of the program in the gutter, and one line per link of the chain under it, nearest first (ADR 65). A program that sent `withdraw`, which sent `check`, which failed, showed the line in `check` alone: not who sent the message, nor which send on the line failed. In a language where everything is a message send, the chain of sends is what a reader needs, and the report discarded it.

CPython's traceback answers with every frame, outermost first, each with its file, line and function, the source line and an underline under the expression that failed (PEP 657), then the exception. A chain is laid out above the final exception, the furthest back first, with a sentence saying how each leads to the next. A Python programmer reads that layout without learning anything new, and the frames are already in the exception POOP catches.

Two shapes were weighed. One kept POOP's report and listed the sends under it, in the style of a Smalltalk walkback. The other is CPython's layout with POOP's sentences. The request was to follow Python, and the second needs no new reading habit.

## Decision

We will report a run-time failure as CPython's traceback:

- `Traceback (most recent call last):`, then one entry per frame of the program, outermost first, formatted by CPython's own `StackSummary.format_frame_summary`: `  File "<file>", line <n>, in <name>`, the source line and its underline. Then `<Kind>: <message>`, the sentence POOP already composes.
- Only the program's frames are listed: the frames that run in the program's namespace, which are its module, class bodies, methods and blocks. POOP's frames and the standard library's are the interpreter, and a reader can act on none of them.
- A block's frame is named `<block>`, the name it prints as (ADR 92), not CPython's `<lambda>`.
- The chain is laid out in CPython's order: each link, with its own frames, above the exception it leads to, followed by `The above exception was the direct cause of the following exception:` for an explicit cause or `During handling of the above exception, another exception occurred:` for a context. The rule for which link is listed is ADR 65's and stays: the cause, else a context that was not suppressed, ending at a suppressed link or one already listed. `Error.context()` answers by the same rule.
- A run of up to four frames repeated more than three times is shown three times and counted: `[Previous 2 frames repeated N more times]`. CPython counts only a single repeated frame, `[Previous line repeated N more times]`, which POOP keeps for that case. Recursion is POOP's substitute for every loop, and one level of it is a method and the block it recurses from, so CPython's rule would print every level of a `RecursionError`, two thousand entries under the interpreter's budget (ADR 61).
- The source of each frame comes from the caller: the program's text, and in the REPL each earlier input under its `<repl-N>` name. `linecache` is not used, as `_user_lineno` already avoids it.

Parse errors, validator refusals, transform errors and compile-time failures keep the `poop: <message>` report with its gutter and caret.

## Consequences

- A failure shows the sends that reached it and underlines the one that failed.
- A one-frame failure prints four lines where it printed two, the same four CPython prints for the same program.
- The `chain` attribute of the error keeps its sentences; the report no longer prints them in that form.
- A colour terminal keeps the report's colours: the `File` line dim, the code highlighted, the underline and the sentence red.
