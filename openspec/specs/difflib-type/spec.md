# difflib-type Specification

## Purpose

`Difflib`, the injected class that mirrors Python's `difflib` module: its
functions as class-side messages, its classes as attributes, and what the
objects they make answer.

## Requirements

### Requirement: Difflib is reachable and has no instances
`Difflib` SHALL be in scope in every program with no import, SHALL answer
`Difflib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Difflib.name().print()`
- **THEN** it prints `Difflib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Difflib()`
- **THEN** a `TypeError` is raised reading `Difflib has no instances — send its functions to the class, as in Difflib.get_close_matches("appel", ["apple", "ape"])`

#### Scenario: Shadowing it
- **WHEN** a program contains `Difflib = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every difflib function is a message of Difflib
`Difflib` SHALL answer every function in Python 3.15's `difflib.__all__` as a
message under the same name and parameters, a junk filter being a block and a
generator being a one-shot iterator named after the message.

#### Scenario: Close matches
- **WHEN** a program runs `Difflib.get_close_matches("appel", ["ape", "apple", "peach"]).print()`
- **THEN** it prints `apple ape`

#### Scenario: A unified diff
- **WHEN** a program runs `list(Difflib.unified_diff(["a"], ["b"], lineterm="")).at(2).print()`
- **THEN** it prints `@@ -1 +1 @@`

#### Scenario: An iterator named after the message
- **WHEN** a program runs `Difflib.ndiff(["a"], ["b"]).print()`
- **THEN** it prints `<ndiff>`

### Requirement: SequenceMatcher compares sequences
`Difflib.SequenceMatcher` SHALL make a matcher that answers Python's methods,
with Python's data attributes as read-only attributes, and its matches SHALL
be named `tuple`s whose fields are attributes.

#### Scenario: A ratio
- **WHEN** a program runs `Difflib.SequenceMatcher(None, "abcd", "bcde").ratio().print()`
- **THEN** it prints `0.75`

#### Scenario: The longest match
- **WHEN** a program runs `Difflib.SequenceMatcher(None, "abcd", "bcde").find_longest_match().repr().print()`
- **THEN** it prints `Match(a=1, b=0, size=3)`

#### Scenario: A match's fields
- **WHEN** a program runs `m = Difflib.Match(1, 2, 3)` and `(m.a, m.b, m.size).print()`
- **THEN** it prints `1 2 3`

#### Scenario: A matcher's sequence
- **WHEN** a program runs `Difflib.SequenceMatcher(None, "abcd", "bcde").b.print()`
- **THEN** it prints `bcde`

### Requirement: Differ and HtmlDiff lay out a delta
`Difflib.Differ` SHALL answer `compare` with `linejunk` and `charjunk` as
attributes a program reads and assigns, and `Difflib.HtmlDiff` SHALL answer
`make_file` and `make_table` as Python's do.

#### Scenario: Comparing lines
- **WHEN** a program runs `list(Difflib.Differ().compare(["a\n"], ["b\n"])).print()`
- **THEN** it prints what Python's `Differ().compare` yields, one line after another

### Requirement: A wrong argument is refused
A wrong kind SHALL be refused as a `TypeError` in POOP's words; a wrong value
SHALL raise `difflib`'s own `ValueError`.

#### Scenario: Lines that are a str
- **WHEN** a program runs `Difflib.ndiff("a", ["b"])`
- **THEN** a `TypeError` is raised reading `#ndiff expects a as a list of strs, got a str`

#### Scenario: A non-positive n
- **WHEN** a program runs `Difflib.get_close_matches("a", ["a"], 0)`
- **THEN** a `ValueError` is raised reading `n must be > 0: 0`
