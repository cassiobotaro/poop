# 367. Termios mirrors Python's termios module

Date: 2027-01-02

## Status

Accepted

## Context

A program that reads one key at a time, draws over its own screen or hides what is typed changes how its terminal behaves. `Getpass` hides one line, and nothing else in POOP reaches the terminal's attributes, though `Os` opens a terminal with `openpty` and a `File` answers its descriptor (ADR 355). Python's `termios` reads and sets them. ADR 286 closed the list of mirrored modules, and a new one enters only when the project owner asks for it. The project owner asked for `termios` and `tty`, and left `curses` out for now.

## Decision

`Termios` is an injected class mirroring `termios`, and `import termios` is refused in favour of it.

- Every public name of `termios` is answered, read off the module, since each platform has the constants its terminals know.
- The functions are Python's, sent through the bridge `Socket` uses. A terminal is a descriptor or any object that answers `fileno`, a program's own among them.
- `tcgetattr` answers Python's `list`, its control characters a `list` inside it. It is not a record with names: a program changes it by position and hands it to `tcsetattr`, as in Python, and `Tty` (ADR 368) holds the names of the positions.
- `Termios.error` is the mirror of `termios.error`. It is an `Exception` and no `OSError`, as in Python, and its `args` are the number and the sentence.
- A `list` of the wrong shape is refused in a sentence that says which shape is asked for.

## Consequences

Python has `termios` on Unix alone. On Windows a program that names `Termios` fails as it starts, as one that imports `termios` does (ADR 325), and no other program is touched.

A program that changes its terminal and ends without putting it back leaves it changed, as a Python program does.
