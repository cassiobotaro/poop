# Proposal

## Why

Every mirrored standard library module added a section with a program and its output to `README.md`. With more than a hundred modules the README reached 2,928 lines, and the introduction to the language is lost above them.

## What Changes

- The module sections, and the longer half of *Async methods*, move unchanged to a new `doc/stdlib.md`, with their relative links rewritten for the new folder.
- The README keeps the first async example, one short `Math` example, the refusal an `import` answers, and a *Batteries included* table that names every module by area and links its section.
- `tests/test_doc_counts.py` checks that the table links every section of `doc/stdlib.md` and no other.
- `AGENTS.md`, `CONTRIBUTING.md` and `openspec/config.yaml` name `doc/stdlib.md` as where a new mirror is shown.
- ADR 292 records the decision.

## Out of scope

- `MIGRATION.md` keeps its per-module recipes: they are the Python → POOP reference, not the showcase.
- No section's wording changes; this is a move, so a reviewer can compare it line for line.
