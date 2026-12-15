# formatter-type Specification

## Purpose

`String.Formatter`, Python's `string.Formatter` as a POOP class: its messages,
and how a subclass overrides the hooks `vformat` calls.

## Requirements

### Requirement: A Formatter formats as str.format does
`String.Formatter` SHALL answer `format`, `vformat`, `parse`, `get_field`,
`get_value`, `check_unused_args`, `format_field` and `convert_field` as
Python's `Formatter` answers them, as POOP values.

#### Scenario: format
- **WHEN** a program runs `String.Formatter().format("{0:>4}|{x!r}", 7, x="a").print()`
- **THEN** it prints `   7|'a'`

#### Scenario: vformat
- **WHEN** a program runs `String.Formatter().vformat("{0} {n}", ["a"], {"n": 2}).print()`
- **THEN** it prints `a 2`

#### Scenario: parse
- **WHEN** a program runs `String.Formatter().parse("a{0:>3}").repr().print()`
- **THEN** it prints `[('a', '0', '>3', None)]`

### Requirement: A subclass's override is called
`vformat` SHALL send each hook to the receiver, so a subclass's override
SHALL answer where Python's would.

#### Scenario: get_value overridden
- **WHEN** a program defines `class Lenient(String.Formatter):` whose `get_value(self, key, args, kwargs)` answers `kwargs.get(key, "?")`, and runs `Lenient().format("{a} {b}", a=1).print()`
- **THEN** it prints `1 ?`

### Requirement: A field reads attributes and items, except a name that starts with _
`get_field` SHALL read `{0.name}` and `{0[key]}` as Python's does, and SHALL
refuse a field that reaches an attribute whose name starts with `_` with the
sentence `str.format` answers (ADR 262).

#### Scenario: An attribute and an item
- **WHEN** a program runs `String.Formatter().format("{0.real}/{1[1]}", 5, [1, 2]).print()`
- **THEN** it prints `5/2`

#### Scenario: A dunder
- **WHEN** a program runs `String.Formatter().format("{0.__class__}", 1)`
- **THEN** a `ValueError` is raised reading `{0.__class__} is forbidden — __class__ starts with _, and a format field reaches no name a program cannot send`

### Requirement: The formatter's refusals are str.format's
A missing value, a spec the value does not take and an unknown conversion
SHALL be refused in POOP's words.

#### Scenario: A missing positional value
- **WHEN** a program runs `String.Formatter().format("{1}", 1)`
- **THEN** an `IndexError` is raised reading `the template asks for more than the 1 value it was given`

#### Scenario: A spec the value does not take
- **WHEN** a program runs `String.Formatter().format("{:d}", 1.5)`
- **THEN** a `ValueError` is raised reading `a float cannot be formatted with 'd'`

#### Scenario: An unknown conversion
- **WHEN** a program runs `String.Formatter().convert_field(1, "zz")`
- **THEN** a `ValueError` is raised reading `#convert_field expects the conversion 's', 'r' or 'a', got 'zz'`
