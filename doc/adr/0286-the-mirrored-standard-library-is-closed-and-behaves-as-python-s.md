# 286. The mirrored standard library is closed and behaves as Python's

Date: 2026-12-17

## Status

Accepted

Amends [9. A validator is activated only with its substitute, except definitive bans](0009-a-validator-is-activated-only-with-its-substitute-except-definitive-bans.md)

Amended by [292. The import refusal names the module and no longer calls POOP the language, not the library](0292-the-import-refusal-names-the-module-and-no-longer-calls-poop-the-language-not-the-library.md)

## Context

ADR 9 refuses `import` on the ground that POOP is the language, not the library, with nothing from the standard library to import. Since then POOP has come to mirror about 118 of Python's standard library modules, each injected under its own name with an ADR of its own. `AGENTS.md` still says that POOP is the language, not the library, and that no mirror is added without discussion.

On 2026-12-12 the project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. Forty-three ADRs cite that rule in their context, and none records it as a decision.

The mirrors hold about 51,000 of the 75,000 lines under `poop/`. Of the 42 fix commits made from 2026-12-11 to 2026-12-14, 26 changed mirror files only and 5 changed mirrors and the core together.

Most of the standard library modules left out are introspection or interpreter internals (`ast`, `dis`, `inspect`, `importlib`, `gc`, `marshal`), single-platform modules (`winreg`, `msvcrt`) or graphical ones (`tkinter`, `turtle`, `curses`). A few others, such as `getopt`, `fileinput`, `selectors` and `pwd`, are none of these.

A review of the project on 2026-12-15 asked whether POOP keeps mirroring the standard library or freezes the list. The options were to keep mirroring the modules left, to freeze the list and keep each mirror at parity with Python, or to freeze the mirrors whole and fix only bugs in them.

## Decision

We will close the list of mirrored modules. The modules POOP mirrors are the module names in `DEFAULT_NAMESPACE` as of this ADR. A new mirror enters only when the project owner asks for it, with its own ADR.

Inside the list, a mirror behaves as Python's module does. POOP guards only introspection and the interpreter's internals; any other place where a mirror refuses or answers what Python's module would not is a bug, fixed with an ADR as before.

`import` stays refused. Of ADR 9's reasons, the one that holds is that an import would bind raw CPython values that answer no POOP message.

## Consequences

The useful modules left out, such as `getopt`, `fileinput`, `selectors` and `pwd`, stay out until the owner asks for one. Since `import` is refused, a program that needs one has no way in.

Parity work on the mirrors goes on. Most of the recent fixes landed in the mirrors, and that share of the maintenance stays.

The project owner will revisit this decision if later rounds of analysis stop finding bugs, and mirror more of the standard library then.

`AGENTS.md`, `README.md` and `MIGRATION.md` stop calling POOP the language and not the library, and say instead that the list is closed and that the mirrors in it behave as Python's modules do.
