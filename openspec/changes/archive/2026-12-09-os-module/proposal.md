# Proposal

## Why

A POOP program cannot read the working directory or the environment, and
`import os` is refused (ADR 9). The project owner chose to mirror a restricted
`os`: `getcwd`, `listdir`, `mkdir`, `remove`, `rename`, `environ` and
`os.path`, with no `fork`, `exec` or `system`, since `Subprocess` already runs
other programs.

## What Changes

- **`Os` is injected into every program**, beside the other injected classes,
  and has no instances.
- **`getcwd`, `listdir`, `mkdir`, `remove` and `rename`** are reached through
  `Os`, under `os`'s names.
- **`Os.environ`** is the process's environment, read and written with
  `Dict`'s spelling.
- **`Os.path`** is `os.path`, less five names.
- **`import os` is told where os is**. Every other import's sentence lists
  `Os`, and the tests and the `:explain import` example that used `import os`
  for the general sentence use `import sys`.
- **New ADR 278**.
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `os-type`: the injected `Os` class, `Os.environ` and `Os.path`.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Os`, its scenarios import `sys`,
  and `import os` names `Os`.

## Impact

- Code: `poop/types/os_.py`, `poop/transformers/os_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`,
  `poop/explain.py`.
- Tests: `tests/test_types/test_os.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0278-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md`.

## Out of scope

- **`fork`, `exec*`, `spawn*`, `system`, `popen`, `kill`, `_exit`**: `Os`
  starts, replaces, signals or ends no process.
- **`makedirs`, `rmdir`, `scandir`, `walk`, `stat`**, which `Path` and
  `Shutil` already reach.
- **`getenv`, `putenv`**, which `environ` replaces.
- **File descriptors, users, groups and the terminal.**
