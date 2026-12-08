## MODIFIED Requirements

### Requirement: A compiled pattern answers Python's Pattern methods
`Re.compile` SHALL answer a `Pattern`, which SHALL answer the methods of Python's
`re.Pattern` as messages and its attributes as attributes, and SHALL compare equal to
a pattern compiled from the same source and flags.

#### Scenario: Searching with a pattern
- **WHEN** a program runs `Re.compile("o+").search("foo").span().print()`
- **THEN** it prints `1 3`

#### Scenario: Its attributes
- **WHEN** a program runs `p = Re.compile("(?P<y>\\d{4})-(\\d\\d)")` and prints `p.pattern`, `p.groups` and `p.groupindex.at("y")`
- **THEN** it prints `(?P<y>\d{4})-(\d\d)`, `2` and `1`

#### Scenario: Equality
- **WHEN** a program runs `(Re.compile("a") == Re.compile("a")).print()`
- **THEN** it prints `True`

#### Scenario: A program cannot build one
- **WHEN** a program runs `Re.Pattern()`
- **THEN** a `TypeError` is raised reading `Pattern has no constructor — Re.compile answers one`

### Requirement: A match answers Python's Match methods
A match SHALL answer the methods of Python's `re.Match` as messages and its
attributes as attributes, with `at(g)` for `m[g]`.

#### Scenario: Groups by number and name
- **WHEN** a program runs `m = Re.match("(?P<k>\\w+)=(\\w+)", "a=1")` and prints `m.group(1)`, `m.group("k")`, `m.at(2)`, `m.groups()` and `m.groupdict()`
- **THEN** it prints `a`, `a`, `1`, `a 1` and `{'k': 'a'}`

#### Scenario: An absent group
- **WHEN** a program runs `Re.match("(a)|(b)", "b").groups("-").print()`
- **THEN** it prints `- b`

#### Scenario: The searched string is the one handed in
- **WHEN** a program runs `s = "xay"` and `Re.search("a", s).string.is_identical(s).print()`
- **THEN** it prints `True`

#### Scenario: A program cannot build one
- **WHEN** a program runs `Re.Match()`
- **THEN** a `TypeError` is raised reading `Match has no constructor — Re.search answers one`
