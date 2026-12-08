# template-type Specification

## Purpose

`String.Template`, Python's `string.Template` as a POOP class: its messages,
its class attributes, and how a subclass changes them.

## Requirements

### Requirement: A Template substitutes as Python's does
`String.Template` SHALL answer `substitute`, `safe_substitute`, `is_valid` and
`get_identifiers` as Python's `Template` answers them, taking an optional
mapping and keywords, the keywords winning, and SHALL answer its `template`
as an attribute.

#### Scenario: Keywords
- **WHEN** a program runs `String.Template("$who likes ${what}").substitute(who="tim", what="tea").print()`
- **THEN** it prints `tim likes tea`

#### Scenario: A mapping and a keyword
- **WHEN** a program runs `String.Template("$a $b").substitute({"a": 1, "b": 2}, a=3).print()`
- **THEN** it prints `3 2`

#### Scenario: A safe substitution
- **WHEN** a program runs `String.Template("$who $what").safe_substitute(who="x").print()`
- **THEN** it prints `x $what`

#### Scenario: The identifiers
- **WHEN** a program runs `String.Template("$a ${b}").get_identifiers().repr().print()`
- **THEN** it prints `['a', 'b']`

#### Scenario: The template is an attribute
- **WHEN** a program runs `String.Template("$a").template.print()`
- **THEN** it prints `$a`

### Requirement: A missing placeholder names what was given
`substitute` SHALL answer a placeholder no value names with a `KeyError` in
the sentence `str.format` answers.

#### Scenario: A missing name
- **WHEN** a program runs `String.Template("$who $what").substitute(who="tim")`
- **THEN** a `KeyError` is raised reading `the template asks for 'what', which no argument named: who`

### Requirement: A subclass changes the class attributes
`String.Template` SHALL hold `delimiter`, `idpattern`, `braceidpattern`,
`flags` and `pattern` as class attributes, and a subclass's body SHALL change
them as in Python. `pattern` SHALL answer a compiled `Re.Pattern` and
`flags` an `int`, and a subclass's body MAY write `pattern` as a `str` or a
`Pattern`.

#### Scenario: A new delimiter
- **WHEN** a program defines `class Percent(String.Template):` with `delimiter = "%"` and runs `Percent("%x costs $5").substitute(x=1).print()`
- **THEN** it prints `1 costs $5`

#### Scenario: The default delimiter
- **WHEN** a program runs `String.Template.delimiter.print()`
- **THEN** it prints `$`

#### Scenario: A wrong kind in the body
- **WHEN** a program defines `class Bad(String.Template):` with `delimiter = 1`
- **THEN** a `TypeError` is raised reading `Bad.delimiter expects a str, got an int`

#### Scenario: A bad pattern
- **WHEN** a program defines `class Bad(String.Template):` with `pattern = "("`
- **THEN** a `ValueError` is raised starting `Bad.pattern is not a valid pattern:`
