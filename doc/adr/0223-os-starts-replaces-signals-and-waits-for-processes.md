# 223. Os starts, replaces, signals and waits for processes

Date: 2026-12-12

## Status

Accepted

Amends [195. Os is an injected class mirroring files, directories and the environment](0195-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md)

Amended by [248. Os mirrors the rest of Python's os through one bridge](0248-os-mirrors-the-rest-of-python-s-os-through-one-bridge.md)

## Context

`Os` mirrored `getcwd`, `listdir`, `mkdir`, `remove`, `rename`, `environ` and `os.path` (ADR 195). It left out, on purpose, every call that starts, replaces, signals or ends a process, `fork`, the `exec*` and `spawn*` families, `system`, `popen`, `kill`, `abort` and `_exit`, since `Subprocess` was to be the one way to run a program, from a list of words and never through a shell (ADR 194). It left out file descriptors too, which those calls hand around and which a program that holds a descriptor from `mkstemp` needs to write and close.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. `Subprocess` reaches a shell now (ADR 222), and no call of `os` that runs a process reaches the interpreter's internals. `os._exit` does not end the program through the interpreter: it ends the process at once, and its name starts with an underscore, which POOP refuses to send on any object.

## Decision

`Os` answers, as `os` does:

- `getpid()` and `getppid()`, `int`s.
- `system(command)`, the wait status of the line `/bin/sh` ran, and `popen(cmd, mode="r", buffering=-1)`, a `File` over the command's pipe whose `close` answers the wait status, or none for 0. Its class is `PipeFile`: Python names it `_wrap_close`, and no POOP class answers to a private name.
- `fork()`, the child's pid in the parent and 0 in the child, and `abort()`.
- `execv`, `execve`, `execvp`, `execvpe`, `execl`, `execle`, `execlp` and `execlpe`, which replace the process with the program.
- `spawnv`, `spawnve`, `spawnvp`, `spawnvpe`, `spawnl`, `spawnle`, `spawnlp` and `spawnlpe`, with `P_WAIT`, `P_NOWAIT` and `P_NOWAITO`: the exit status with `P_WAIT`, the pid otherwise.
- `kill(pid, signal)` and `killpg(pgid, signal)`, `wait()` and `waitpid(pid, options)`, which answer a `(pid, status)` tuple, with `WNOHANG`, `WUNTRACED` and `WCONTINUED`; and `WIFEXITED`, `WEXITSTATUS`, `WIFSIGNALED`, `WTERMSIG`, `WIFSTOPPED`, `WSTOPSIG`, `WCOREDUMP`, `WIFCONTINUED` and `waitstatus_to_exitcode`.
- `open(path, flags, mode=0o777)`, `close(fd)`, `read(fd, length)`, `write(fd, data)`, `pipe()` and `fdopen(fd, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True)`, which answers a `File` as `Path.open` does; with `O_RDONLY`, `O_WRONLY`, `O_RDWR`, `O_APPEND`, `O_CREAT`, `O_EXCL`, `O_TRUNC`, `O_NONBLOCK`, `O_CLOEXEC`, `O_NOCTTY` and `O_SYNC`.

A program, a path and an argument are `str`s, `bytes` or `Path`s, and an environment a `dict` of `str`s to `str`s. A wrong kind is refused in POOP's words (ADR 38): `Os.execv("/bin/true", "true")` answers `#execv's args must be a list of strs, got a str`. CPython's `execv() arg 2 must not be empty` names the call, so POOP answers `#execv's args must not be empty`, a `ValueError` still. A failure is `OSError`'s mirror, worded as the disk words it (ADR 111).

POOP flushes its own output before `fork`, `system`, `popen`, `abort` and the `exec*` and `spawn*` calls, as `Subprocess` does (ADR 194), so what the program printed before comes once and first.

`_exit` stays out: it is a `_private` name, and the guard on those names is the one ADRs 195 and 222 keep. Left out still, as ADR 195 has them: `posix_spawn`, `wait3`, `wait4` and `waitid`, the rest of the descriptors, users, groups and the terminal, `getenv` and `putenv`, and the disk `Path` and `Shutil` reach.

## Consequences

- A forked child runs the rest of the program, as a Python child that does not call `os._exit` does. A child that must not replaces itself with an `exec*` call.
- `ChildProcessError` and `ProcessLookupError` are not mirrored (ADR 34), so `Os.wait()` with no child and `Os.kill` of a process that is gone raise `OSError`'s mirror.
- `tests/test_types/test_os.py` holds `Os` to the names above. The calls that replace or end the process are tested in a POOP program of their own, so the suite is never replaced, aborted or forked into a second pytest.
- `Os.popen`'s file is left out of the wrong-argument sweep of `tests/test_no_python_wording.py`, since it runs a command as it is built.
