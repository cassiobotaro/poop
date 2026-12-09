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
`Mmap.mmap` SHALL map a `File` opened as bytes, or memory no file backs for
`-1`, and a change to the map SHALL reach the file.

#### Scenario: Patching a byte
- **WHEN** `data.bin` holds `hello world` and a program maps it, runs `m.at_put(0, 72)`, and closes the map and the file
- **THEN** `data.bin` holds `Hello world`

#### Scenario: Finding bytes
- **WHEN** a program maps a file holding `hello world` and runs `m.find(b"world").print()`
- **THEN** it prints `6`

### Requirement: Refusals are POOP's
A file that is not one opened as bytes nor `-1` SHALL be refused as a
`TypeError` naming the message.

#### Scenario: An int for a file
- **WHEN** a program runs `Mmap.mmap(5, 4)`
- **THEN** a `TypeError` is raised reading `#mmap's file must be a file opened as bytes, or -1 for memory no file backs, got an int`
