# Proposal

## Why

A program that quotes a file by line number reads and splits the whole file
each time, and `import linecache` is refused (ADR 9). The project owner asked
for the standard library modules that fit POOP and were still left out,
`linecache` among them, under the rules set for `Math` (ADR 94).

## What Changes

- **`Linecache` is injected into every program**, beside the other injected
  classes, and has no instances.
- **`getline`, `checkcache` and `clearcache` are messages of `Linecache`**. A
  file is a `str` or a `Path`; a line keeps its newline, and one that is not
  there is the empty `str`.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import linecache` is told where linecache is.** Every other import's
  sentence lists `Linecache`.
- **New ADR 283.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md` (the injected names and
  the ways to the disk).

## Capabilities

### New Capabilities
- `linecache-type`: the injected `Linecache` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Linecache`, and `import
  linecache` names `Linecache`.

## Impact

- Code: `poop/types/linecache_.py`, `poop/transformers/linecache_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_linecache.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, ADR 283.

## Out of scope

- **`lazycache` and `getline`'s `module_globals`**, which read a module's
  loader: POOP has no modules.
