# 305. Subprocess runs a command line, a shell and Popen

Date: 2026-12-12

## Status

Accepted

Amends [277. Subprocess runs other programs from a list of words](0277-subprocess-runs-other-programs-from-a-list-of-words.md)

## Context

`Subprocess` ran a program from a list of words alone (ADR 277). A `str` was refused and pointed to `Shlex.split`, `shell=True` was refused, and eight of the fourteen names of `subprocess.__all__` were left out: `Popen`, `PIPE`, `STDOUT` and `DEVNULL`, so a program held no running process or pipe; `call` and `check_call`, as older spellings of `run`; and `getoutput` and `getstatusoutput`, which hand a line to the shell. `run` and `check_output` took seven of `Popen`'s parameters and refused the rest.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. A shell a reader cannot see is a risk Python's documentation names, and Python leaves the choice to the program. None of these refusals guards introspection.

## Decision

`Subprocess` answers every name of `subprocess.__all__`.

- `args` is a `str`, a `bytes`, a `Path`, or a `list` or `tuple` of them, as in Python. Without `shell`, a lone `str` is the name of a program with no arguments, so `Subprocess.run("ls -l")` raises `FileNotFoundError: No such file or directory: 'ls -l'`. With `shell=True` a `str` is a line `/bin/sh` reads, and a list's first word is the line and the rest its `$0`, `$1` and onward. An empty list is `IndexError`, as in Python.
- `run(*popenargs, input=None, capture_output=False, timeout=None, check=False, **kwargs)`, `call(*popenargs, timeout=None, **kwargs)`, `check_call(*popenargs, timeout=None, **kwargs)` and `check_output(*popenargs, input=None, timeout=None, **kwargs)` hand the rest of their arguments to `Popen`, as Python's do. `call` answers the exit status, `check_call` `0` or `CalledProcessError`.
- `getoutput(cmd, *, encoding=None, errors=None)` answers what the line printed, as a `str` with its last newline cut, and `getstatusoutput` a `(status, output)` tuple.
- `Subprocess.Popen(args, bufsize=-1, executable=None, stdin=None, stdout=None, stderr=None, preexec_fn=None, close_fds=True, shell=False, cwd=None, env=None, universal_newlines=None, startupinfo=None, creationflags=0, restore_signals=True, start_new_session=False, pass_fds=(), *, user=None, group=None, extra_groups=None, encoding=None, errors=None, text=None, umask=-1, pipesize=-1, process_group=None)` starts the program and answers a POOP object over the native process. It answers `args`, `pid`, `returncode` (none until the program ends), `stdin`, `stdout` and `stderr` (a `File` for each pipe, of `bytes` or of `str`s in text mode, or none), `text_mode`, `universal_newlines`, `encoding` and `errors`; and `poll`, `wait(timeout=None)`, `communicate(input=None, timeout=None)`, which answers an `(out, err)` tuple, `send_signal(sig)`, `terminate` and `kill`. It is a context manager for `With`, which closes the pipes and waits, as Python's `with` does. The native process is never handed out.
- `Subprocess.PIPE`, `STDOUT` and `DEVNULL` are Python's `-1`, `-2` and `-3`. A stream argument is one of them, a file descriptor, a `File`, or none.
- `preexec_fn` is a block the child runs before the program. A failure in it is `SubprocessError: Exception occurred in preexec_fn.`, as in Python.
- A wrong kind is refused in POOP's words (ADR 38), as in `#Popen's stdout must be none, an int or a file, got a str`. A wrong value keeps `subprocess`'s exception and sentence: `startupinfo` on POSIX is `ValueError: startupinfo is only supported on Windows platforms`. A keyword `Popen` does not take is `Subprocess.run() got an unexpected keyword argument 'foo'`.

What ADR 277 decided otherwise stands: the class has no instances, `CompletedProcess` and the three exceptions are mirrored as before, a program that cannot be found is `OSError`'s mirror, and POOP flushes its own output before a child starts.

## Consequences

- A word a program read from its input, a file or the network reaches a shell when the program passes `shell=True`, as in Python. `Shlex.quote` quotes one.
- A program can hold a running process, write to it and read from it while it runs, and signal it.
- `tests/test_types/test_subprocess.py` holds `Subprocess` to the whole of `subprocess.__all__`.
- `Popen` is left out of the wrong-argument sweep of `tests/test_no_python_wording.py`, since building one starts a program; `test_subprocess.py` pins its refusals.
