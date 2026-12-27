# 342. A name not defined is hinted in the report

Date: 2026-12-27

## Status

Accepted

Amends [93. A run-time failure is reported as CPython's traceback](0093-a-run-time-failure-is-reported-as-cpython-s-traceback.md)

## Context

A misspelt message is hinted (`list does not understand #appendd — did you mean #append?`, ADR 36), and a misspelt name was not: `totl.print()` ended with `NameError: name 'totl' is not defined`. CPython's traceback ends that line with `Did you mean: 'total'?`, and a module used and not imported with `Did you forget to import 'math'?`. In POOP `math.sqrt(2)` is what someone coming from Python writes first, and the report did not say that the module is there as `Math`; only the refusal of `import math` did.

## Decision

An uncaught `NameError` from a program's own frame carries a hint after its sentence, the first of these that applies:

- the name of a mirrored module: the words the refusal of its import has, `name 'math' is not defined — math is already in scope as Math, as in Math.sqrt(2)`;
- a name in scope that differs only in case, or a close match: `name 'totl' is not defined — did you mean total?`. The names are those of the frame, of the program, the injected ones and the builtins POOP rewrites, compared at the cutoff `does not understand` uses, 0.7.

Only the report has it, as in CPython: a handler's `e.print()` and `e.args` answer the sentence alone. A builtin POOP withholds keeps its own sentence, and a `NameError` the program raises is shown as raised.

## Consequences

- The table of mirrored modules in `poop/validators/no_import.py` serves both refusals, so a module added there is hinted here.
- `difflib` is loaded only when a program fails for a name.
- The report of a failure in a thread, and what `Traceback` formats, stay without the hint.
