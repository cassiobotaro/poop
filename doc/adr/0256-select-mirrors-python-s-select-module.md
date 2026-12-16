# 256. Select mirrors Python's select module

Date: 2026-12-13

## Status

Accepted

## Context

With `Socket` (ADR 255), a POOP program opens and serves connections of its own, but one that serves several at once, or waits on a socket with a timeout, needs Python's `select`: `import select` was refused with the general sentence.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

`Select` is an injected class mirroring `select`, and `import select` is refused in favour of it.

- `Select.select(rlist, wlist, xlist, timeout)` answers the program's own objects, as Python's answers the ones it was handed: a `socket`, a `File` or a descriptor goes to the native as the object Python reads a descriptor off. An item that is none of them is refused in POOP's words.
- `Select.poll()` and `Select.epoll()` are POOP classes over Python's, their messages sent through the bridge `Socket` uses; an `epoll` is closed by `With`, as Python's `with` closes it.
- The constants hold Python's values, and `error` is the `OSError` mirror, as in Python.
- `devpoll`, `kqueue` and `kevent` exist only on Solaris, macOS and the BSDs. They are not mirrored yet, because the project's CI runs on Linux and could not hold them to Python's behaviour; a program there reaches the same waits through `select` and `poll`.

## Consequences

A Python program that multiplexes connections carries over to POOP with `Select` and `Socket`. `Socket`'s bridge takes the class its arity sentences are named on, so `Select`'s refusals name `Select`.
