## ADDED Requirements

### Requirement: deprecated answers a block that marks a block or a method
`Warnings.deprecated(message, /, *, category=DeprecationWarning, stacklevel=1)`
SHALL answer a block that, sent a block or a method, answers a block that warns
at its caller's line with `message` and `category`, then runs the target;
`category=None` SHALL warn nothing. A class SHALL be refused.

#### Scenario: A deprecated method
- **WHEN** a class holds `total = Warnings.deprecated("use New.total")(lambda self: 3)` and line 5 of the program runs `Old().total().print()`
- **THEN** standard error holds `:5: DeprecationWarning: use New.total` and the program prints `3`

#### Scenario: A class
- **WHEN** a program runs `Warnings.deprecated("x")(Object)`
- **THEN** a `TypeError` is raised reading `#deprecated's block expects a block or a method, got the class object`
