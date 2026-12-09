# 292. The README names the standard library; doc/stdlib.md shows it

Date: 2026-12-09

## Status

Accepted

## Context

Each mirrored standard library module (ADRs 94 to 291) added a section to `README.md` with a program and its output. With more than a hundred of them the README reached 2,900 lines, and what POOP is, how to run it and how its core messages read took up the first 170. A reader who opens the repository to learn the language has to scroll past the whole library to reach *Learn by example*.

The alternatives were to delete the sections, since `MIGRATION.md` already gives each module's Python → POOP recipe, or to give each module a page of its own. Deleting loses the runnable programs and their output, which `MIGRATION.md` does not show. A page per module turns one search into a hundred files.

## Decision

The per-module sections live in `doc/stdlib.md`, one `##` section per module, each with its program and output, as they were in the README. The README keeps one short example of a mirror and a *Batteries included* table that names every module by area, each name linking its section.

A change that mirrors a module adds its section to `doc/stdlib.md` and its name to the README table. `tests/test_doc_counts.py` checks that the table links every section and no other.

## Consequences

The README is about 150 lines and reads as an introduction again. The library's documentation is one page away instead of on the same page, and `AGENTS.md`, `CONTRIBUTING.md` and `openspec/config.yaml` name `doc/stdlib.md` so that future changes add to it instead of the README.
