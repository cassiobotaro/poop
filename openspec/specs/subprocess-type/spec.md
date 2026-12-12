# subprocess-type Specification

## Purpose

Subprocess, the injected class mirroring Python's subprocess module.

## Requirements

### Requirement: Subprocess is reachable and has no instances
`Subprocess` SHALL be in scope in every program with no import, SHALL answer
`Subprocess` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Subprocess.name().print()`
- **THEN** it prints `Subprocess`

#### Scenario: Instantiating it
- **WHEN** a program runs `Subprocess()`
- **THEN** a `TypeError` is raised reading `Subprocess has no instances — send its functions to the class, as in Subprocess.run(["ls", "-l"])`

### Requirement: run and check_output run a program from a list of words
`run` SHALL answer a `CompletedProcess`, and `check_output` SHALL answer the
program's standard output, raising `CalledProcessError` on a status other
than 0.

#### Scenario: Capturing the output as text
- **WHEN** a program runs `Subprocess.run(["echo", "hi"], capture_output=True, text=True).stdout.print()`
- **THEN** it prints `hi` and an empty line

#### Scenario: A failure with check
- **WHEN** a program runs `Subprocess.run(["false"], check=True)`
- **THEN** a `CalledProcessError` is raised reading CPython's own sentence, `returned non-zero exit status 1.` at its end

#### Scenario: check_output
- **WHEN** a program runs `Subprocess.check_output(["echo", "hi"]).print()`
- **THEN** it prints `b'hi\n'`

### Requirement: A command is a list of words or a line, as in Python
`args` SHALL be a str, a path, or a list or tuple of them. Without `shell` a
lone str SHALL name a program; with `shell=True` it SHALL be read by
`/bin/sh`.

#### Scenario: A command line without a shell
- **WHEN** a program runs `Subprocess.run("ls -l")`
- **THEN** a `FileNotFoundError` is raised reading `No such file or directory: 'ls -l'`

#### Scenario: shell=True
- **WHEN** a program runs `Subprocess.run("exit 3", shell=True).returncode.print()`
- **THEN** it prints `3`

#### Scenario: getoutput
- **WHEN** a program runs `Subprocess.getoutput("echo a; echo b").repr().print()`
- **THEN** it prints `'a\nb'`

### Requirement: Popen holds a running program
`Subprocess.Popen` SHALL start a program and answer a POOP object whose pipes
are `File`s, with `poll`, `wait`, `communicate`, `send_signal`, `terminate`
and `kill`; `PIPE`, `STDOUT` and `DEVNULL` SHALL be `-1`, `-2` and `-3`.

#### Scenario: Communicating
- **WHEN** a program runs `Subprocess.Popen(["cat"], stdin=Subprocess.PIPE, stdout=Subprocess.PIPE).communicate(b"hi").repr().print()`
- **THEN** it prints `(b'hi', None)`
