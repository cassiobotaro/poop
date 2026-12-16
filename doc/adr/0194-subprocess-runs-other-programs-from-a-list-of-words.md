# 194. Subprocess runs other programs from a list of words

Date: 2026-12-08

## Status

Accepted

Amended by [222. Subprocess runs a command line, a shell and Popen](0222-subprocess-runs-a-command-line-a-shell-and-popen.md)

## Context

A POOP program cannot run another program: `import subprocess` is refused (ADR 9), and ADR 128 kept `asyncio`'s subprocesses out of `Async`, since they reach other programs.

The project owner was asked whether POOP should run other programs, and in which form: not at all; through the whole of `subprocess`; or through `run` and `check_output` alone, with the program named by a list of words and no shell. The owner chose the last. The question is the one ADRs 111 and 139 settled for the disk and the network, where the owner chose no sandbox; the same holds here.

`subprocess.__all__` holds fourteen names. `run` answers a `CompletedProcess` and is what Python's documentation recommends; `check_output` answers the output and raises on a failure. `call` and `check_call` are older spellings of `run`. `Popen` hands the program a running process and its pipes, which it then reads and writes, and `PIPE`, `STDOUT` and `DEVNULL` only make sense as arguments to it or to `run`'s `stdout` and `stderr`. `getoutput` and `getstatusoutput` take a command line and always hand it to the shell. `SubprocessError`, `CalledProcessError` and `TimeoutExpired` are the exceptions.

`shell=True` hands a line to `/bin/sh`, so a word that came from outside the program becomes code: the injection a reader of the program cannot see.

## Decision

`Subprocess` is injected into every program beside the other injected classes. It has no instances. It is built as `Platform` is (ADR 186).

- `Subprocess.run(args, *, input, capture_output, timeout, check, cwd, env, text)` answers a `CompletedProcess`. `Subprocess.check_output(args, *, input, timeout, cwd, env, text)` answers what the program wrote to its standard output, and raises `CalledProcessError` when it exits with any status but 0.
- `args` is a `list` or a `tuple` of `str`s or `Path`s, the program first. A `str` is refused: Python reads one as the name of a program with no arguments, and a reader who writes `"ls -l"` means a command line. The refusal points to `Shlex.split`.
- `shell` is accepted only as `False`; `True` is refused in POOP's words. No other way into a shell is mirrored.
- `input` is `bytes`, or a `str` when `text` is true; the output is `bytes`, or `str`s when `text` is true, as in Python. `cwd` is a `str` or a `Path`; `env` is a `dict` of `str`s to `str`s that replaces the environment, as in Python.
- `CompletedProcess` answers `args`, `returncode`, `stdout` and `stderr` as attributes (ADR 114) and `check_returncode`, and may be built by a program, as in Python.
- `SubprocessError`, `CalledProcessError` and `TimeoutExpired` are attributes of `Subprocess`, mirrored as ADR 34 mirrors the builtins, the last two under the first. Their fields, `returncode`, `cmd`, `output`, `stdout`, `stderr` and `timeout`, are attributes, and their sentences are CPython's. A program that cannot be found or run is `OSError`'s mirror, `FileNotFoundError: No such file or directory: 'nope'`, as the disk raises it (ADR 111).
- A child that is not captured writes to the program's own standard output and error. POOP flushes its own output first, so what the program printed before comes before what the child prints.

Left out: `Popen`, `PIPE`, `STDOUT` and `DEVNULL`, so a program never holds a running process or its pipes; `call` and `check_call`, which `run` replaces; `getoutput` and `getstatusoutput`, which read a line through the shell; and `run`'s `stdin`, `stdout`, `stderr`, `executable`, `preexec_fn`, `close_fds`, `pass_fds`, `user`, `group`, `umask`, `start_new_session` and the other parameters `Popen` takes.

## Consequences

- POOP can run other programs. A POOP program runs any program the user running it can, with that user's rights and no guard, as a Python program does. Nothing confines it: it is the widest reach POOP has given, beyond the disk (ADR 111) and the network (ADR 139), since the program it runs may do either and more.
- No line reaches a shell, so a word a program read from its input, a file or the network is always one argument, never a command.
- `import subprocess` is answered with `import is forbidden — subprocess is already in scope as Subprocess, as in Subprocess.run(["ls", "-l"])`. The general sentence lists `Subprocess` among the injected names.
- A program's own class named `Subprocess` is refused as a shadow of an injected name.
- `asyncio`'s subprocesses stay out of `Async` (ADR 128).
- `tests/test_types/test_subprocess.py` holds `Subprocess` to `subprocess.__all__`, minus the names listed as left out, and runs every child with the interpreter running the suite, so it needs no other program on the machine.
