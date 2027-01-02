# Proposal

## Why

A POOP program cannot read one key at a time, turn its echo off or ask for
input without a line: nothing reaches a terminal's attributes. ADR 286 closed
the list of mirrored modules until the project owner asks for one, and the
project owner asked for `termios` and `tty`.

## What Changes

- **`Termios` and `Tty` are injected into every program**, each a class with no
  instances that mirrors its Python module.
- **`import` of each names its mirror.**
- **New ADRs 367 and 368.**
- **Docs**: `README.md`, `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities
- `termios-type`: the injected `Termios` class and what it answers.
- `tty-type`: the injected `Tty` class and what it answers.

### Modified Capabilities
- `no-import-validator`: `import termios` and `import tty` name their mirrors.

## Impact

- Code: `poop/types/termios_.py`, `tty_.py` and `_watched.py`, which `Select`
  shares, `poop/transformers/_injected.py`, `poop/validators/no_import.py`.
- Tests: one file for each module, and a program of each run in both languages
  in `tests/test_python_parity.py`.

## Out of scope

- `curses`: the project owner left it out for now.
- `pty`, which nobody asked for. `Os.openpty` opens a terminal.
