# Proposal

## Why

A POOP program cannot run another program: `import subprocess` is refused
(ADR 9), and ADR 140 kept `asyncio`'s subprocesses out of `Async`. The project
owner chose to let POOP run other programs through `run` and `check_output`
alone, from a list of words and never through a shell.

## What Changes

- **`Subprocess` is injected into every program**, beside the other injected
  classes, and has no instances.
- **`run` and `check_output`** are reached through `Subprocess`, under
  `subprocess`'s names, with the parameters ADR 277 keeps.
- **`CompletedProcess`, `SubprocessError`, `CalledProcessError` and
  `TimeoutExpired`** are attributes of `Subprocess`.
- **A command line is refused**: `args` is a list of words, a `str` is refused
  and points to `Shlex.split`, and `shell=True` is refused.
- **`import subprocess` is told where subprocess is**. Every other import's
  sentence lists `Subprocess`.
- **New ADR 277**, which records that POOP now runs other programs, with no
  sandbox.
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `subprocess-type`: the injected `Subprocess` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Subprocess`, and
  `import subprocess` names `Subprocess`.

## Impact

- Code: `poop/types/subprocess_.py`, `poop/transformers/subprocess_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_subprocess.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0277-subprocess-runs-other-programs-from-a-list-of-words.md`.

## Out of scope

- **`Popen`, `PIPE`, `STDOUT`, `DEVNULL`**: a program never holds a running
  process or its pipes.
- **`call` and `check_call`**, which `run` replaces.
- **`getoutput` and `getstatusoutput`**, which always use the shell.
- **`run`'s `stdin`, `stdout`, `stderr`** and the other parameters of `Popen`.
