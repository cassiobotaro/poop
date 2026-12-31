# 254. Sys mirrors what a program reads of its run

Date: 2026-12-13

## Status

Accepted

Amended by [363. A patch replaces a message of a mirrored module](0363-a-patch-replaces-a-message-of-a-mirrored-module.md)

## Context

A POOP program had no way to read its own command-line arguments, to read all of its standard input, or to write to standard error. `import sys` was refused with the general sentence, and no mirror held `sys.argv`, `sys.stdin` or `sys.stderr`. `"prompt".input()` reads one line, but a filter that reads every line, a tool that takes arguments and a program that reports an error apart from its output all need `sys`. `#print` took `end` and `flush`, and lists `sep`, but not `file`, so `print("oops", file=sys.stderr)` had no POOP form either.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

`Sys` is an injected class mirroring `sys`, built as the other module mirrors are (ADRs 94 to 112), with `import sys` refused in favour of it.

- `argv` and `orig_argv` are `list`s of `str`s, and `stdin`, `stdout` and `stderr` `File`s opened as text. They are read when they are sent, through properties of `Sys`'s metaclass, so a program sees the arguments it was run with and the stream `Contextlib.redirect_stdout` put in place. Two reads of one stream answer one object while `sys` holds the same stream.
- `Sys.stdout = f`, and the same for `stdin` and `stderr`, put a `File` opened as text in place, as Python's assignment does. It is the one assignment a mirror takes; another kind is refused as `Sys.stdout must be a file opened as text, got an int`.
- `exit` raises `SystemExit` as Python's does, and `exception` answers the exception a handler holds, as `Try`'s handler receives it.
- The constants and struct sequences a program reads, `platform`, `version`, `version_info`, `maxsize`, `float_info` and the rest, hold Python's values, and the encoding queries and `get_int_max_str_digits` and `set_int_max_str_digits` are messages.
- Every `#print` takes `file`, a `File` opened as text, as Python's `print` does. Another kind is refused as `#print's file must be a file opened as text, got an int`.

The names that hand a program the interpreter's own machinery are left out, as introspection is everywhere in POOP: `modules`, `path` and the import hooks, `exc_info`, whose traceback holds frames, `getrefcount`, `getsizeof` and the allocator counts, `intern`, the recursion limit, which POOP's own recursion budget answers for, the switch interval, tracing, profiling, `monitoring`, the audit hooks, the display, except, breakpoint and unraisable hooks, the lazy-import and stack-trampoline controls, `remote_exec`, the dynamic-loading flags, `pycache_prefix`, `dont_write_bytecode`, `implementation` and `abi_info`.

`input()` stays refused: `"prompt".input()` is its message form, as `x.print()` is `print`'s.

## Consequences

A Python filter, a command-line tool and a program that reports on standard error carry over to POOP with `Sys`. Tests that used `import sys` as the example of a module POOP does not mirror use `import ast`.
