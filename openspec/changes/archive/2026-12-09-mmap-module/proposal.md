# Proposal

## Why

A program that changes or searches a few bytes of a large file reads and
writes the whole file, and `import mmap` is refused (ADR 9). The project owner
asked for the standard library modules that fit POOP and were still left out,
`mmap` among them, under the rules set for `Math` (ADR 94).

## What Changes

- **`Mmap` is injected into every program**, beside the other injected
  classes, and has no instances. It holds `Mmap.mmap`, the access modes, the
  sizes and `error`.
- **A map is built from a file opened as bytes**, or `-1`, since a POOP
  program never holds a descriptor.
- **A map answers Python's messages**, and `len`, `at`, `at_put` and `slice`
  where Python subscripts it.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import mmap` is told where mmap is.** Every other import's sentence
  lists `Mmap`.
- **New ADR 287.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md` (the injected names and
  the ways to the disk).

## Capabilities

### New Capabilities
- `mmap-type`: the injected `Mmap` class and the maps it builds.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Mmap`, and `import mmap` names
  `Mmap`.

## Impact

- Code: `poop/types/mmap_.py`, `poop/transformers/mmap_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_mmap.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, ADR 287.

## Out of scope

- **The Unix constructor's `flags`, `prot` and `trackfd`**, the `MAP_*`,
  `PROT_*`, `MADV_*` and `MS_*` constants, and Linux's `madvise` and
  `set_name`.
