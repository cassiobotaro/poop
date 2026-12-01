# Spec Delta

## ADDED Requirements

### Requirement: A call on a value that is no block is refused in POOP's words
Calling a value that is neither a block, a class nor an object whose class
defines its own call SHALL be refused with a sentence that names the value's
class and says it is no block.

#### Scenario: A number
- **WHEN** a program runs `(1)()`
- **THEN** a `TypeError` is raised reading `an int cannot be called — it is not a block`

#### Scenario: The answer of print
- **WHEN** a program runs `"a".print()()`
- **THEN** the output is `a`, and a `TypeError` is raised reading `a NoneType cannot be called — it is not a block`

#### Scenario: An object of a class that defines no call
- **WHEN** a program defines `class A: pass` and runs `A()()`
- **THEN** a `TypeError` is raised reading `an A cannot be called — it is not a block`

#### Scenario: An object of a class that defines its own call still answers
- **WHEN** a class `A` defines `def __call__(self, x): return x` and a program runs `A()(3).print()`
- **THEN** the output is `3`
