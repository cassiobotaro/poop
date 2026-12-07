# Spec Delta

## ADDED Requirements

### Requirement: A block answers block as its class name
A block literal and a method read off an object without a call SHALL answer
`block` to `class_name()`, and a message neither understands SHALL be refused
naming `block`.

#### Scenario: A block literal
- **WHEN** a program runs `(lambda: 1).class_name().print()`
- **THEN** the output is `block`

#### Scenario: A method read without a call
- **WHEN** a program runs `"abc".get_attr("upper").class_name().print()`
- **THEN** the output is `block`

#### Scenario: A message a block does not understand
- **WHEN** a program runs `(lambda: 1).foo()`
- **THEN** an `AttributeError` is raised reading `block does not understand #foo — try :methods to list its messages`
