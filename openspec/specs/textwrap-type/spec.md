# textwrap-type Specification

## Purpose

`Textwrap`, the injected class that mirrors Python's `textwrap` module:
its functions as class-side messages, `TextWrapper` as an attribute, what
each answers and what each refuses.

## Requirements

### Requirement: Textwrap is reachable and has no instances
`Textwrap` SHALL be in scope in every program with no import, SHALL answer
`Textwrap` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Textwrap.name().print()`
- **THEN** it prints `Textwrap`

#### Scenario: Instantiating it
- **WHEN** a program runs `Textwrap()`
- **THEN** a `TypeError` is raised reading `Textwrap has no instances — send its functions to the class, as in Textwrap.fill("some text", width=40)`

#### Scenario: Shadowing it
- **WHEN** a program contains `Textwrap = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every textwrap name is reachable on Textwrap
`Textwrap` SHALL answer every name in Python 3.15's `textwrap.__all__`: each
function as a message under the same name and parameters, answering the value
`textwrap` answers as a POOP value, and `TextWrapper` as an attribute. `wrap`,
`fill` and `shorten` SHALL take `TextWrapper`'s settings as keywords.

#### Scenario: Wrapping into lines
- **WHEN** a program runs `Textwrap.wrap("aaa bbb ccc", 7).repr().print()`
- **THEN** it prints `['aaa bbb', 'ccc']`

#### Scenario: Filling with a setting
- **WHEN** a program runs `Textwrap.fill("aaa bbb ccc", width=7, initial_indent="> ").repr().print()`
- **THEN** it prints `'> aaa\nbbb ccc'`

#### Scenario: Shortening
- **WHEN** a program runs `Textwrap.shorten("Hello  world!", width=12).print()`
- **THEN** it prints `Hello world!`

#### Scenario: Dedenting
- **WHEN** a program runs `Textwrap.dedent("  a\n    b").repr().print()`
- **THEN** it prints `'a\n  b'`

#### Scenario: Indenting with a predicate block
- **WHEN** a program runs `Textwrap.indent("a\nb\n", "> ", lambda line: line.startswith("b")).repr().print()`
- **THEN** it prints `'a\n> b\n'`

### Requirement: A wrong argument is refused
A wrong kind of argument SHALL be refused as a `TypeError` in POOP's words,
and a wrong value SHALL raise `ValueError` with `textwrap`'s own sentence.

#### Scenario: Text that is not a str
- **WHEN** a program runs `Textwrap.wrap(5)`
- **THEN** a `TypeError` is raised reading `#wrap expects a str, got an int`

#### Scenario: A setting that does not exist
- **WHEN** a program runs `Textwrap.fill("a", tab_size=4)`
- **THEN** a `TypeError` is raised reading `#fill has no setting named tab_size`

#### Scenario: max_lines on shorten
- **WHEN** a program runs `Textwrap.shorten("a", 9, max_lines=2)`
- **THEN** a `TypeError` is raised reading `#shorten takes no max_lines — it answers one line`

#### Scenario: A width that is not positive
- **WHEN** a program runs `Textwrap.wrap("a", 0)`
- **THEN** a `ValueError` is raised reading `invalid width 0 (must be > 0)`
