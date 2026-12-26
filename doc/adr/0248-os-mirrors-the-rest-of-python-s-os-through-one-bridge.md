# 248. Os mirrors the rest of Python's os through one bridge

Date: 2026-12-13

## Status

Accepted

Amends [195. Os is an injected class mirroring files, directories and the environment](0195-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md)

Amends [223. Os starts, replaces, signals and waits for processes](0223-os-starts-replaces-signals-and-waits-for-processes.md)

Amended by [337. What Python counts as a dict, a path or a base counts as one](0337-what-python-counts-as-a-dict-a-path-or-a-base-counts-as-one.md)

## Context

ADRs 195 and 223 mirrored about seventy of the names in Python's `os.__all__`, each written by hand with its own refusals. The other three hundred were missing: `getenv`, `putenv`, `makedirs`, `rmdir`, `stat`, `walk`, `scandir`, `chmod`, `symlink`, `uname`, `urandom`, the uid and gid calls, the `sched_*` calls, `os.environb`, the `SEEK_*`, `F_*` and `ST_*` constants and the result classes `stat_result`, `uname_result` and `terminal_size`. A program Python runs could not run in POOP without rewriting.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

- Every public name of Python's `os.__all__` is a name of `Os`. The names ADRs 195 and 223 wrote stay as written. The rest go through one bridge in `poop/types/_os_bridge.py`.
- The bridge hands a POOP argument to Python's function as the value it wraps: a `str`, `bytes`, `int`, `bool`, none, `list`, `tuple` or `dict` as Python's, a `Path` as its native path, a result `Os` answered as Python's own, and a block as a function Python can call, which receives POOP values.
- The answer comes back as POOP's value. A struct sequence (`stat_result`, `statvfs_result`, `terminal_size`, `times_result`, `uname_result`, `waitid_result`, `sched_param`) is a `tuple` whose fields read by name, as in `Os.stat("a.txt").st_size`, and is built from a sequence, as Python's is: `Os.sched_param(0)`.
- `Os.scandir` answers an iterator of `DirEntry`s that `close` or `With` closes. A `DirEntry` answers `name`, `path`, `inode`, `is_dir`, `is_file`, `is_symlink`, `is_junction` and `stat`.
- `Os.walk` and `Os.fwalk` answer an iterator of tuples. The directory list in each tuple is the program's to prune, as in Python: the walk goes on only into what the program leaves in it.
- `Os.environb` is the environment with `bytes` keys and values, read and written with `Os.environ`'s messages. `Os.error` is `OSError`.
- An `OSError` is raised as its mirror, as `Path`'s are. A kind Python's function refuses is refused in POOP's words, naming the message and what it was sent: `Os.chmod(".", "x")` answers `#chmod cannot take a str and a str`. A wrong number of arguments keeps CPython's sentence with the callee named as POOP's: `Os.chmod() missing required argument 'mode' (pos 2)`.
- `os._exit` and `os._clearenv` stay out. A leading underscore is private in POOP ([ADR 15](0015-single-underscore-internals-are-unreachable.md)).

## Consequences

- A program reaches the whole of `os`: `Os.setuid`, `Os.chroot`, `Os.kill` and the rest act on the process as Python's do, with no sandbox, as ADR 111 already holds for the disk.
- The names written by hand keep their own refusals, which name the argument: `Os.mkdir(5)` answers `#mkdir expects a str or a path, got an int`. A bridged name's refusal names the message and the kinds sent instead, since the bridge cannot tell which argument Python refused.
- `Os` is not in the wrong-argument sweep, since the sweep would change the process's user, umask and priority. `tests/test_types/test_os.py` pins the bridge's refusals instead.
