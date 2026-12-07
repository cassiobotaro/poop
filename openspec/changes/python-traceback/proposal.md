# Proposal

## Why

A run-time failure is reported by its last line of the program alone:

```text
$ poop account.py
poop: ValueError: insufficient funds
  9 |         return (n > self.balance).if_true(lambda: ValueError.raise_("insufficient funds"))
```

`account.py` sent `withdraw` from line 13, which sent `check` from line 6.
Neither appears, nor which send on line 9 failed. In a program made of
messages, the question a failure raises is which chain of sends reached it,
and the report drops the answer: `_user_lineno` (`poop/executor.py`) keeps
the deepest frame of the program and discards the rest.

CPython answers with its traceback: every frame, outermost first, each with
its file, line and function, the source line, and an underline under the
expression that failed (PEP 657), then the exception. A Python programmer
reads it without learning anything, and the frames are already in the
exception POOP catches.

## What Changes

- **A run-time failure is reported as CPython's traceback.** `Traceback (most
  recent call last):`, then one entry per frame of the program, outermost
  first: `  File "<file>", line <n>, in <name>`, the source line and CPython's
  underline under the failing send, then `<Kind>: <message>`, POOP's sentence
  as today. The entries are formatted by CPython's own
  `StackSummary.format_frame_summary`.
- **Only the program's frames are listed.** A frame is the program's when it
  runs in the program's namespace: the module, class bodies, methods and
  blocks. POOP's own frames and the standard library's are left out.
- **A block's frame is named `<block>`**, as it prints, not `<lambda>`.
- **The chain is laid out as CPython lays it out**: the furthest exception
  first, each with its own frames, followed by `The above exception was the
  direct cause of the following exception:` or `During handling of the above
  exception, another exception occurred:`, and the failure that stopped the
  program last. This replaces ADR 65's `caused by` / `while handling` lines
  under the report.
- **A repeated run of frames is counted.** Recursion is POOP's substitute for
  every loop, and one level is a method and its block, so a run of up to four
  frames repeated more than three times is shown three times and counted:
  `[Previous 2 frames repeated 995 more times]`. A single frame keeps
  CPython's `[Previous line repeated N more times]`.
- **The REPL quotes a frame from an earlier prompt.** A method defined at one
  prompt and failing at the next is quoted from the input that defined it.
- **Unchanged:** parse errors, validator refusals, transform errors and a
  compile-time failure keep `poop: <message>` with the gutter and caret; the
  exit codes; `Error.context()`; the `chain` attribute.
- **New ADR 93**, superseding ADR 65.
- **`MIGRATION.md`**: a note on the uncaught report under *Raise / try /
  except*.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `cli`: *The run-time report lists the exception chain* becomes the
  traceback requirement.
- `repl`: a requirement for a frame defined at an earlier prompt.

## Impact

- Code: `poop/errors.py` (`Frame`, `Link`, `ExecutionError`),
  `poop/executor.py`, `poop/types/exceptions.py` (`chain_links`),
  `poop/report.py`, `poop/repl.py`.
- Tests: `tests/test_report.py`, `tests/test_cli.py`, `tests/test_repl.py`.
- Docs: `MIGRATION.md`, `doc/adr/0093-*.md`, ADR 65's status.

## Out of scope

- **POOP's internal frames.** CPython would list them, and they are the
  interpreter, not the program: a reader could act on none of them.
- **CPython's colour theme.** A terminal gets the report's existing colours:
  the `File` line dim, the code highlighted, the underline and the exception
  red.
- **Syntax errors in CPython's layout.** The request was the traceback; a
  parse error has none.
