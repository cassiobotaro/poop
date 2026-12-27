# 343. The import refusal no longer lists the injected names

Date: 2026-12-27

## Status

Accepted

Amends [292. The import refusal names the module and no longer calls POOP the language, not the library](0292-the-import-refusal-names-the-module-and-no-longer-calls-poop-the-language-not-the-library.md)

## Context

ADR 292 kept, in the refusal of an import of a module POOP does not mirror, the list of every name a program is handed. The list grew with each mirror to some 140 names: `import requests` answered more than 1,300 characters, and the two things it has to say, that the module is not mirrored and that no import is needed for the others, were at its two ends. It is one of the first refusals someone coming from Python reads.

## Decision

The refusal is `import is forbidden — requests is not a module POOP mirrors; the ones it mirrors are already in scope, as in Json.dumps([1, 2])`. It names the first module of the statement, as before. The refusal of a mirrored module is unchanged.

## Consequences

- The refusal fits on a terminal's two lines, and no list has to follow the namespace.
- The names are read in `MIGRATION.md`, one section for each module.
