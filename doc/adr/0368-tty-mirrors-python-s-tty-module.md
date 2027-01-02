# 368. Tty mirrors Python's tty module

Date: 2027-01-02

## Status

Accepted

## Context

A program that reads one key at a time changes several of a terminal's attributes together, and `Termios` (ADR 367) changes them one bit at a time, by position. Python's `tty` does it in one call. The project owner asked for it with `termios`, as ADR 286 requires of a new mirror.

## Decision

`Tty` is an injected class mirroring `tty`, and `import tty` is refused in favour of it.

- `setcbreak` and `setraw` are Python's, and answer the attributes the terminal had before, to hand back to `Termios.tcsetattr`.
- `cfmakecbreak` and `cfmakeraw` change the program's own `list` in place, through the view ADR 338 lends Python, and leave the `list` of control characters it held as it was, as Python's do.
- `Tty` answers every name of `Termios` too. Python's `tty` starts with `from termios import *`, and programs write `tty.tcgetattr` and `tty.ECHO`. `Tty.error` is `Termios.error`.

## Consequences

Python has `tty` on Unix alone, and a program that names `Tty` on Windows fails as it starts, as with `Termios`.

`curses` is not mirrored. The project owner left it out of this request.
