## MODIFIED Requirements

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
