# pickletools-type Specification

## Purpose

Pickletools, the injected class mirroring Python's pickletools module, which reads a pickle without loading it.

## Requirements

### Requirement: Pickletools is reachable and has no instances
`Pickletools` SHALL be in scope in every program with no import, SHALL answer
`Pickletools` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Pickletools.name().print()`
- **THEN** it prints `Pickletools`

#### Scenario: Instantiating it
- **WHEN** a program runs `Pickletools()`
- **THEN** a `TypeError` is raised reading `Pickletools has no instances — send its functions to the class, as in Pickletools.dis(Pickle.dumps(xs))`

### Requirement: A pickle is read without being loaded
`dis` SHALL print what Python's prints, `genops` SHALL answer a `list` of
`(name, arg, pos)` tuples, and `optimize` SHALL answer Python's `bytes`.

#### Scenario: One opcode
- **WHEN** a program runs `Pickletools.genops(Pickle.dumps([1, "a"], 2)).at(5).print()`
- **THEN** it prints `BINUNICODE a 8`

#### Scenario: A broken pickle
- **WHEN** a program runs `Pickletools.dis(b"")`
- **THEN** a `ValueError` is raised reading `pickle exhausted before seeing STOP`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: A str for a pickle
- **WHEN** a program runs `Pickletools.genops("x")`
- **THEN** a `TypeError` is raised reading `#genops expects bytes, got a str`
