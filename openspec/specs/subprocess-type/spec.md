# subprocess-type Specification

## Purpose

Subprocess, the injected class mirroring run and check_output of Python's subprocess module.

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

### Requirement: No shell is reached
`args` SHALL be a list or tuple of words, and `shell` SHALL be refused unless
false.

#### Scenario: A command line
- **WHEN** a program runs `Subprocess.run("ls -l")`
- **THEN** a `TypeError` is raised reading `#run's args must be a list of strs, got a str — split a command line with Shlex.split`

#### Scenario: shell=True
- **WHEN** a program runs `Subprocess.run(["ls"], shell=True)`
- **THEN** a `ValueError` is raised reading `#run's shell must be False — POOP runs a program from a list of words, never a line a shell reads`
