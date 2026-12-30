# mmap-type Specification

## Purpose

Mmap, the injected class mirroring Python's mmap module, which maps a file opened as bytes.

## Requirements

### Requirement: Mmap is reachable and has no instances
`Mmap` SHALL be in scope in every program with no import, SHALL answer `Mmap`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Mmap()`
- **THEN** a `TypeError` is raised reading `Mmap has no instances — map a file opened as bytes, as in Mmap.mmap(Path("data.bin").open("r+b"), 0)`

### Requirement: A file opened as bytes is mapped
`Mmap.mmap` SHALL map the file a descriptor stands for, a `File` opened as
bytes, or memory no file backs for `-1`, and a change to the map SHALL reach
the file.

#### Scenario: Patching a byte
- **WHEN** `data.bin` holds `hello world` and a program maps it, runs `m.at_put(0, 72)`, and closes the map and the file
- **THEN** `data.bin` holds `Hello world`

#### Scenario: Finding bytes
- **WHEN** a program maps a file holding `hello world` and runs `m.find(b"world").print()`
- **THEN** it prints `6`

#### Scenario: From a descriptor
- **WHEN** `f` is `data.bin` opened with `"r+b"` and a program runs `Mmap.mmap(f.fileno(), 0).len().print()`
- **THEN** it prints `11`

### Requirement: Refusals are POOP's
What is neither a descriptor nor a file opened as bytes SHALL be refused as a
`TypeError` naming the message.

#### Scenario: A str for a file
- **WHEN** a program runs `Mmap.mmap("data.bin", 4)`
- **THEN** a `TypeError` is raised reading `#mmap's file must be a descriptor, a file opened as bytes, or -1 for memory no file backs, got a str`

#### Scenario: An int for a file
- **WHEN** no file is open on descriptor 99999 and a program runs `Mmap.mmap(99999, 4)`
- **THEN** an `OSError` is raised reading `Bad file descriptor`
