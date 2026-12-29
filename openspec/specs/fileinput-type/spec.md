# fileinput-type Specification

## Purpose

Fileinput, the injected class mirroring Python's fileinput module, which walks the lines of several files and rewrites them in place.

## Requirements

### Requirement: Fileinput is reachable and has no instances
`Fileinput` SHALL be in scope in every program with no import and SHALL refuse to be
instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Fileinput()`
- **THEN** a `TypeError` is raised reading `Fileinput has no instances — send its functions to the class, as in Fileinput.input("notes.txt")`

### Requirement: The lines of every file are walked in turn
`Fileinput.input` and `Fileinput.FileInput` SHALL answer the lines Python's
answer, from the files given, from those named after the program, or from
standard input, and SHALL answer the name of the current file as it was given
and the line's number.

#### Scenario: Two files
- **WHEN** `a` holds the lines `one` and `two`, `b` holds `three`, and a program walks `Fileinput.input(["a", "b"])`
- **THEN** at the last line `Fileinput.filename()` answers `b`, `Fileinput.lineno()` answers `3` and `Fileinput.filelineno()` answers `1`

#### Scenario: No input is active
- **WHEN** a program runs `Fileinput.lineno()` with no `Fileinput.input` begun
- **THEN** a `RuntimeError` is raised reading `no input is active — start one with Fileinput.input`

### Requirement: A file is rewritten in place
With `inplace`, what a program prints as it walks SHALL be written to the file
being read, and `backup` SHALL name the suffix the old file is kept under.

#### Scenario: Upper case
- **WHEN** a program walks `Fileinput.input("a", inplace=True)` and runs `line.upper().print(end="")` for each line
- **THEN** `a` holds `ONE` and `TWO`

### Requirement: A block opens the files
`openhook` SHALL be sent the name and the mode of each file, and its answer, a
`File` or an object of the program's that answers `readline`, SHALL be read.

#### Scenario: A compressed file
- **WHEN** a program walks `Fileinput.input("c.gz", openhook=Fileinput.hook_compressed)`
- **THEN** it reads the text `c.gz` holds

#### Scenario: What is no file
- **WHEN** `openhook` answers `3`
- **THEN** a `TypeError` is raised reading `#input's openhook must answer a file, got an int`
