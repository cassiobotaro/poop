# Spec Delta

## ADDED Requirements

### Requirement: A property read off the class is refused as an instance message
A `@property` read off its class SHALL be refused with the sentence an
instance method read off the class is refused with, on the class and on its
subclasses, and SHALL NOT be listed among the messages the class understands.
The reflective read SHALL answer a block that takes the receiver.

#### Scenario: The written read is refused
- **WHEN** a class `A` defines `@property` over `def p(self): return 1` and a program runs `A.p`
- **THEN** an `AttributeError` is raised reading `A does not understand #p — #p asks an instance; send it to one`

#### Scenario: A subclass is refused under its own name
- **WHEN** `class B(A): pass` is defined over the same class and a program runs `B.p`
- **THEN** an `AttributeError` is raised reading `B does not understand #p — #p asks an instance; send it to one`

#### Scenario: An instance still answers it
- **WHEN** a program runs `A().p.print()` on the same class
- **THEN** the output is `1`

#### Scenario: The reflective read answers a block over the receiver
- **WHEN** a program runs `A.get_attr("p")(A()).print()` on the same class
- **THEN** the output is `1`

#### Scenario: The class does not list it and the instance does
- **WHEN** a program runs `A.dir().includes("p").print()` and then `A().dir().includes("p").print()` on the same class
- **THEN** the output is `False`, then `True`

#### Scenario: The class can still rebind the name
- **WHEN** a program runs `A.p = 5` and then `A.p.print()` on the same class
- **THEN** the output is `5`
