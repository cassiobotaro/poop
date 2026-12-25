# Proposal

## Why

`poop -c None` took 0.48 s against Python's 0.02 s, because every program
loaded every mirrored module. The project owner asked for a shorter startup.

## What Changes

- A program loads the mirrored modules it names, before its first line, and no
  other (ADR 325).
- A caught exception of a module the program does not name still answers its
  mirror to `kind()`.
- `CancelledError` is mirrored without loading `asyncio` for every program.
- `Io.BlockingIOError` is the `BlockingIOError` a program writes bare, as in
  Python, where it was a second mirror of the same class.
- `Atexit`'s handlers take their place among the process's exit hooks when the
  first is registered, as in Python.
- The REPL, the error report and the highlighter load when the CLI uses them.

## Capabilities

### New Capabilities
- `module-loading`: when the module behind an injected name is loaded.

## Impact

- Code: `poop/transformers/_registry.py`, the new `_injected.py` in place of
  the one-line `NAMESPACE` modules, `poop/executor.py`, `poop/cli.py`,
  `poop/types/exceptions.py`, `cancelled.py`, `_program_threads.py`.
- Tests: `tests/test_startup.py`.
- Docs: ADR 325, `CONTRIBUTING.md`, `AGENTS.md`. `README.md` and
  `MIGRATION.md` do not change: no name, message or sentence does.

## Out of scope

- `typer`, `pydantic` and `rich`, about half of the startup left: replacing
  the CLI's library is a decision of its own.
- `datetime`, `decimal` and `fractions`, which the bridge between POOP and
  Python values converts.
