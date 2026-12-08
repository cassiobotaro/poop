# python-attributes Specification

## Purpose
What a program reads as an attribute rather than sends as a message: a data
attribute or property of the Python object a POOP type mirrors
(`doc/adr/0115-a-python-attribute-is-an-attribute.md`).

## Requirements

### Requirement: A Python attribute is an attribute
A data attribute or a property of the Python object a POOP type mirrors SHALL
be read as an attribute, without a call, and SHALL answer a POOP value. A
Python method SHALL stay a message. `object`'s own messages keep their
spelling on every receiver.

#### Scenario: A range's bounds
- **WHEN** a program runs `range(1, 7, 2).start.print()`, `range(1, 7, 2).stop.print()` and `range(1, 7, 2).step.print()`
- **THEN** it prints `1`, `7` and `2`

#### Scenario: A number's parts
- **WHEN** a program runs `(1.5).real.print()`, `(5).denominator.print()`, `True.numerator.print()` and `complex(1, 2).imag.print()`
- **THEN** it prints `1.5`, `1`, `1` and `2.0`

#### Scenario: A slice's absent bound
- **WHEN** a program runs `slice(1, None).stop.print()`
- **THEN** it prints `None`

#### Scenario: A dict view's mapping
- **WHEN** a program runs `{"a": 1}.keys().mapping.at("a").print()`
- **THEN** it prints `1`

#### Scenario: object's own messages keep their spelling
- **WHEN** a program runs `memoryview(b"ab").format("").print()`
- **THEN** it prints what `format()` answers for the view, not CPython's `memoryview.format` attribute

### Requirement: A read-only attribute refuses an assignment
An attribute that is read-only in Python SHALL refuse an assignment with an
`AttributeError`.

#### Scenario: Assigning a range's start
- **WHEN** a program runs `r = range(3)` and `r.start = 1`
- **THEN** an `AttributeError` is raised reading `range computes #start — it cannot be assigned; change the state it is computed from`

### Requirement: Calling an attribute calls its value
Sending an attribute as a message SHALL call the value it answers, which is
refused when the value is not a block.

#### Scenario: The old message spelling
- **WHEN** a program runs `range(3).start()`
- **THEN** a `TypeError` is raised reading `an int cannot be called — it is not a block`
