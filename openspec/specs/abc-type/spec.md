# abc-type Specification

## Purpose

`Abc`, the injected class that mirrors Python's `abc` module: abstract bases and the methods they leave to subclasses (ADR 352).

## Requirements

### Requirement: An abstract class cannot be created
A class that extends `Abc.ABC` SHALL refuse to be created while a method
marked with `Abc.abstractmethod`, by it or by a class it extends, has no
implementation, and SHALL be created once every such method has one.

#### Scenario: Creating the abstract base
- **WHEN** a program defines `class Shape(Abc.ABC)` with `area` marked `@Abc.abstractmethod` and runs `Shape()`
- **THEN** a `TypeError` is raised reading `Shape is abstract and cannot be created — it has no implementation for #area`

#### Scenario: Creating a subclass that implements it
- **WHEN** `class Square(Shape)` defines `area` and the program runs `Square(3)`
- **THEN** the instance is created

#### Scenario: A method added after the class is built
- **WHEN** a program assigns the missing method to an abstract subclass and runs `Abc.update_abstractmethods` on it
- **THEN** the subclass can be created

### Requirement: Abc has no instances and keeps its refusals in POOP's words
`Abc` SHALL refuse to be instantiated, `import abc` SHALL be refused in favour
of it, and a wrong argument SHALL be refused as a `TypeError` naming the message.

#### Scenario: Marking something that is not a method
- **WHEN** a program runs `Abc.abstractmethod(5)`
- **THEN** a `TypeError` is raised reading `#abstractmethod marks a method, got an int`

#### Scenario: Importing abc
- **WHEN** a program contains `import abc`
- **THEN** validation fails with `import is forbidden — abc is already in scope as Abc, as in class Shape(Abc.ABC)`
