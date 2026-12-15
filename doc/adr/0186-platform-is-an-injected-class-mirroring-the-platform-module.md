# 186. Platform is an injected class mirroring the platform module

Date: 2026-12-08

## Status

Accepted

Amended by [226. Platform reads a binary's architecture and libc](0226-platform-reads-a-binary-s-architecture-and-libc.md)

Amended by [252. A flag takes an int, as Python's do](0252-a-flag-takes-an-int-as-python-s-do.md)

## Context

A POOP program that reports what it runs on, the system, the machine or the Python version, has no way to ask, and `import platform` is refused (ADR 9).

The project owner asked for `platform` under the rules set for `Math` (ADR 94). `platform` has no `__all__`. Its public functions are queries: about the system and the machine (`system`, `node`, `release`, `version`, `machine`, `processor`, `uname`, `platform`), about the running Python (`python_version`, `python_version_tuple`, `python_implementation`, `python_compiler`, `python_build`, `python_branch`, `python_revision`), about the Linux distribution (`freedesktop_os_release`), and about one other system each (`win32_ver`, `win32_edition`, `win32_is_iot`, `mac_ver`, `ios_ver`, `android_ver`). `architecture` runs the `file` program on a path and `libc_ver` reads a binary, the interpreter's by default. `system_alias` is the helper `platform(aliased=True)` uses.

## Decision

`Platform` is injected into every program beside the other injected classes. It has no instances. It is built as `Colorsys` is (ADR 116).

- `system`, `node`, `release`, `version`, `machine`, `processor`, the five `python_*` queries that answer text and `platform(aliased, terse)` answer a `str`.
- `python_version_tuple` and `python_build` answer a `tuple` of `str`s.
- `uname` answers a named tuple of six fields, `system`, `node`, `release`, `version`, `machine` and `processor`. Python's `uname_result` shows five in its repr but unpacks into six, the processor last; the POOP one shows all six.
- `freedesktop_os_release` answers a `dict`, a copy of the one `platform` caches, so a program that changes it leaves the next answer whole. The file it reads is fixed, never a path the program names. A missing file is `platform`'s own `OSError`, raised as its mirror.
- `invalidate_caches` answers `None`.

Left out: `architecture` and `libc_ver`, which read a binary from the disk or run a program on it; the six queries of one other system, which answer empty values everywhere else; `system_alias`, `platform`'s own helper; and the classes `uname_result`, `AndroidVer` and `IOSVersionInfo`, which are the kinds of answers and not messages.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Platform.platform(1)` answers `#platform's aliased must be a bool, got an int`.

## Consequences

- `import platform` is answered with `import is forbidden — platform is already in scope as Platform, as in Platform.system()`. The general sentence lists `Platform` among the injected names.
- A program's own class named `Platform` is refused as a shadow of an injected name.
- `processor` and `platform` may run `uname -p` and read the interpreter's binary, as Python's do; neither takes a path or a command from the program.
- `tests/test_types/test_platform.py` holds `Platform` to `platform`'s public names, minus the ones listed as left out: a name a later Python adds fails it until `Platform` answers it or this list names it.
