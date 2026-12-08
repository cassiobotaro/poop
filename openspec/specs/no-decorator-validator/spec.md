# no-decorator-validator Specification

## Purpose

Which decorators a POOP program may write: the three method decorators of ADR 18, and `@dataclass` on a class (ADR 130).

## Requirements

### Requirement: A class takes @dataclass alone
The validator SHALL accept `dataclass` on a class, as a bare name or as a call
of it, and SHALL refuse every other decorator on a class.

#### Scenario: Bare
- **WHEN** a program contains `@dataclass` over `class Point(Object)`
- **THEN** validation passes

#### Scenario: Called with options
- **WHEN** a program contains `@dataclass(frozen=True, order=True)` over a class
- **THEN** validation passes

#### Scenario: Another decorator on a class
- **WHEN** a program contains `@twice` over a class
- **THEN** validation fails with `decorator @twice is forbidden on a class — only @dataclass and @dataclass(...) are allowed`

#### Scenario: dataclass on a method
- **WHEN** a program contains `@dataclass` over a method
- **THEN** validation fails with `decorator @dataclass is forbidden — send the message instead; only @staticmethod, @classmethod, @property are allowed`
