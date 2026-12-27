# 292. The import refusal names the module and no longer calls POOP the language, not the library

Date: 2026-12-17

## Status

Accepted

Amends [286. The mirrored standard library is closed and behaves as Python's](0286-the-mirrored-standard-library-is-closed-and-behaves-as-python-s.md)

Amended by [343. The import refusal no longer lists the injected names](0343-the-import-refusal-no-longer-lists-the-injected-names.md)

## Context

ADR 286 closed the list of mirrored modules and had the documentation stop calling POOP the language and not the library. The refusal of an import of a module outside the list still opened with that phrase: `import is forbidden — POOP is the language, not the library; the only names it injects (…) are already in scope`. It contradicts the 118 modules POOP does mirror, and it does not say which module the program asked for. The comment above the table of mirrored modules also cited ADR numbers from before the ADRs were renumbered.

## Decision

- An import of a module POOP does not mirror is refused with `import is forbidden — ast is not a module POOP mirrors; the names it injects (Try, With, …, Typing) are already in scope`, naming the first module of the statement. A relative import is named by its dots and its package, as in `..pkg`.
- The refusal of a mirrored module is unchanged: it names the class to use, as in `json is already in scope as Json`.
- The comment above the table cites ADR 286 and points at `doc/adr/` for each mirror's own ADR, with no list of numbers to keep in step.

## Consequences

- The refusal says what the program asked for and that the list is closed, as ADR 286 decided.
