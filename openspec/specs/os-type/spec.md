# os-type Specification

## Purpose

Os, the injected class mirroring Python's os module: the working directory, a directory's entries, mkdir, remove, rename, environ, os.path, the process and file-descriptor calls, and every other public name of os through one bridge.

## Requirements

### Requirement: Os is reachable and has no instances
`Os` SHALL be in scope in every program with no import, SHALL answer `Os` to
`name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Os.name().print()`
- **THEN** it prints `Os`

#### Scenario: Instantiating it
- **WHEN** a program runs `Os()`
- **THEN** a `TypeError` is raised reading `Os has no instances — send its functions to the class, as in Os.getcwd()`

### Requirement: Os holds files and directories
`Os` SHALL answer `getcwd`, `listdir`, `mkdir`, `remove` and `rename` as `os`
does, taking a `str` or a `Path`.

#### Scenario: A directory's entries
- **WHEN** a program runs `Os.mkdir("d")`, writes `d/a.txt` and runs `Os.listdir("d").repr().print()`
- **THEN** it prints `['a.txt']`

#### Scenario: A missing file
- **WHEN** a program runs `Os.remove("nope.txt")`
- **THEN** a `FileNotFoundError` is raised reading `No such file or directory: 'nope.txt'`

### Requirement: Os starts, replaces, signals and waits for processes
`Os` SHALL answer `system`, `popen`, `fork`, `abort`, the `exec*` and `spawn*`
families with `P_WAIT`, `P_NOWAIT` and `P_NOWAITO`, `kill`, `killpg`, `wait`,
`waitpid`, the wait-status helpers, `getpid`, `getppid`, and `open`, `close`,
`read`, `write`, `pipe` and `fdopen`, as `os` does. `_exit` and `_clearenv`
SHALL stay out, as every `_private` name does.

#### Scenario: system
- **WHEN** a program runs `Os.waitstatus_to_exitcode(Os.system("exit 3")).print()`
- **THEN** it prints `3`

#### Scenario: spawn and wait
- **WHEN** a program runs `Os.spawnlp(Os.P_WAIT, "sh", "sh", "-c", "exit 4").print()`
- **THEN** it prints `4`

#### Scenario: A list that is not one
- **WHEN** a program runs `Os.execv("/bin/true", "true")`
- **THEN** a `TypeError` is raised reading `#execv's args must be a list of strs, got a str`

### Requirement: Os holds every other name of os
`Os` SHALL answer every public name of `os.__all__`. A name not written by hand
SHALL call Python's function with each argument as the value it wraps, SHALL
answer Python's result as a POOP value, a struct sequence as a `tuple` whose
fields read by name, SHALL raise an `OSError` as its mirror, and SHALL refuse a
kind Python's function refuses in POOP's words.

#### Scenario: getenv with a default
- **WHEN** a program runs `Os.getenv("POOP_NO_SUCH_VARIABLE", "fallback").print()`
- **THEN** it prints `fallback`

#### Scenario: A stat result's field
- **WHEN** a program writes `hello` to `f.txt` and runs `Os.stat("f.txt").st_size.print()`
- **THEN** it prints `5`

#### Scenario: A struct built from a sequence
- **WHEN** a program runs `Os.sched_param(3).sched_priority.print()`
- **THEN** it prints `3`

#### Scenario: A kind the function refuses
- **WHEN** a program runs `Os.chmod(".", "x")`
- **THEN** a `TypeError` is raised reading `#chmod cannot take a str and a str`

#### Scenario: Too few arguments
- **WHEN** a program runs `Os.chmod(".")`
- **THEN** a `TypeError` is raised reading `Os.chmod() missing required argument 'mode' (pos 2)`

### Requirement: Os.walk and Os.scandir answer iterators
`Os.walk` and `Os.fwalk` SHALL answer an iterator of tuples whose directory
list the program prunes: the walk SHALL go on only into what the program leaves
in it. `Os.scandir` SHALL answer an iterator of `DirEntry`s that `close` and
`With` close.

#### Scenario: Pruning a walk
- **WHEN** a directory holds `keep/inner` and `skip/inner`, and a program walks it, removing `skip` from each step's directory list
- **THEN** the walk visits the top, `keep` and `keep/inner`, and not `skip`

#### Scenario: A directory's entries
- **WHEN** a directory holds `d` and `f.txt`, and a program runs `With(lambda: Os.scandir(top)).do(lambda it: list(it).map(lambda e: e.name).sorted().print())`
- **THEN** it prints `d f.txt`

### Requirement: Os.environb is the environment in bytes
`Os.environb` SHALL be read and written with `Os.environ`'s messages, with
`bytes` keys and values, and `Os.error` SHALL be `OSError`.

#### Scenario: Writing in bytes, reading as text
- **WHEN** a program runs `Os.environb.at_put(b"POOP_B", b"v")` and then `Os.environ.at("POOP_B").print()`
- **THEN** it prints `v`

### Requirement: Os.environ is the process's environment
`Os.environ` SHALL be read and written with `Dict`'s spelling, with `str` keys
and values, and a write SHALL change the process's environment.

#### Scenario: Writing and reading a variable
- **WHEN** a program runs `Os.environ.at_put("POOP_X", "1")` and then `Os.environ.at("POOP_X").print()`
- **THEN** it prints `1`

#### Scenario: A missing variable
- **WHEN** a program runs `Os.environ.at("POOP_NONE")` and `POOP_NONE` is not set
- **THEN** a `KeyError` is raised reading `Os.environ has no key 'POOP_NONE'`

#### Scenario: A value that is not a str
- **WHEN** a program runs `Os.environ.at_put("POOP_X", 1)`
- **THEN** a `TypeError` is raised reading `#at_put's value must be a str, got an int`

### Requirement: Os.path is os.path
`Os.path` SHALL answer every name in `posixpath.__all__` but `commonprefix`,
`ALLOW_MISSING` and `ALL_BUT_LAST`, as `os.path` answers it. A path SHALL be a
`str`, a `bytes` or a `Path`, and a `bytes` path SHALL answer `bytes`. A
function that only asks the system about a file SHALL take its descriptor too.

#### Scenario: Joining
- **WHEN** a program runs `Os.path.join("a", "b.txt").print()`
- **THEN** it prints `a/b.txt`

#### Scenario: Splitting an extension
- **WHEN** a program runs `Os.path.splitext("a/b.tar.gz").repr().print()`
- **THEN** it prints `('a/b.tar', '.gz')`

#### Scenario: A bytes path
- **WHEN** a program runs `Os.path.join(b"a", b"b.txt").print()`
- **THEN** it prints `b'a/b.txt'`

#### Scenario: Two descriptors of one file
- **WHEN** `f` and `g` are `a.txt` opened twice and a program runs `Os.path.sameopenfile(f.fileno(), g.fileno()).print()`
- **THEN** it prints `True`
