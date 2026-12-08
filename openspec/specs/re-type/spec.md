# re-type Specification

## Purpose

`Re`, the injected class that mirrors Python's `re` module: its flags as
attributes, its functions as class-side messages, the `Pattern` and `Match`
types it answers, and `PatternError`.

## Requirements

### Requirement: Re is reachable and has no instances
`Re` SHALL be in scope in every program with no import, SHALL answer `Re` to
`name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Re.name().print()`
- **THEN** it prints `Re`

#### Scenario: Instantiating it
- **WHEN** a program runs `Re()`
- **THEN** a `TypeError` is raised reading `Re has no instances — send its functions to the class, as in Re.search("a+", "baa")`

#### Scenario: Shadowing it
- **WHEN** a program contains `Re = 1`
- **THEN** validation fails as it does for `Try = 1`

### Requirement: The flags are int attributes
`Re` SHALL answer every flag of Python 3.15's `re` module, under its long and
short names, as an attribute holding an `int` with the flag's value.

#### Scenario: A flag is an int
- **WHEN** a program runs `Re.IGNORECASE.print()`
- **THEN** it prints `2`

#### Scenario: Flags combine
- **WHEN** a program runs `(Re.I | Re.M).print()`
- **THEN** it prints `10`

#### Scenario: A flag is applied
- **WHEN** a program runs `Re.match("A", "abc", Re.I).group().print()`
- **THEN** it prints `a`

### Requirement: Every re function is a message of Re
`Re` SHALL answer every documented function of Python 3.15's `re` module under
the same name and parameters, with `split`'s `maxsplit` and `sub`'s and
`subn`'s `count` and `flags` keyword-only, and SHALL answer the value `re`
answers, as a POOP value.

#### Scenario: A search finds a match
- **WHEN** a program runs `Re.search("a+", "baa").group().print()`
- **THEN** it prints `aa`

#### Scenario: No match is none
- **WHEN** a program runs `Re.match("a", "b").is_none().print()`
- **THEN** it prints `True`

#### Scenario: findall answers a list
- **WHEN** a program runs `Re.findall("\\d+", "a1b22c333").print()`
- **THEN** it prints `1 22 333`

#### Scenario: split
- **WHEN** a program runs `Re.split(",\\s*", "a, b,c", maxsplit=1).print()`
- **THEN** it prints `a b,c`

#### Scenario: sub with a template
- **WHEN** a program runs `Re.sub("(\\w+)@(\\w+)", "\\2 at \\1", "me@home").print()`
- **THEN** it prints `home at me`

#### Scenario: sub with a block
- **WHEN** a program runs `Re.sub("\\d", lambda m: str(int(m.group()) * 2), "a1b2").print()`
- **THEN** it prints `a2b4`

#### Scenario: subn counts
- **WHEN** a program runs `Re.subn("a", "x", "banana").print()`
- **THEN** it prints `bxnxnx 3`

#### Scenario: escape
- **WHEN** a program runs `Re.escape("1+1").print()`
- **THEN** it prints `1\+1`

#### Scenario: finditer is lazy and yields matches
- **WHEN** a program runs `list(Re.finditer("\\d", "a1b2").map(lambda m: m.start())).print()`
- **THEN** it prints `1 3`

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

### Requirement: Refusals
`Re`, `Pattern` and `Match` SHALL refuse a wrong kind of argument in POOP's
words, SHALL raise an invalid pattern as `Re.PatternError` with `re`'s
sentence, and SHALL raise any other value refusal as its mirror with `re`'s
sentence.

#### Scenario: A wrong kind
- **WHEN** a program runs `Re.search("a", 5)`
- **THEN** a `TypeError` is raised reading `#search's string must be a str or a bytes-like object, got an int`

#### Scenario: An invalid pattern
- **WHEN** a program runs `Re.compile("(")`
- **THEN** a `PatternError` is raised reading `missing ), unterminated subpattern at position 0`

#### Scenario: Catching it
- **WHEN** a program runs `Try(lambda: Re.compile("(")).except_(Re.error, lambda e: e.kind().name()).run().print()`
- **THEN** it prints `PatternError`

#### Scenario: No such group
- **WHEN** a program runs `Re.match("a", "a").group(3)`
- **THEN** an `IndexError` is raised reading `no such group`

#### Scenario: A block that answers no str
- **WHEN** a program runs `Re.sub("a", lambda m: 1, "a")`
- **THEN** a `TypeError` is raised reading `#sub's block must answer a str, got an int`

### Requirement: No regular-expression message on str
`Str` and `Bytes` SHALL answer no message that Python's `str` and `bytes` do
not have.

#### Scenario: A str does not match
- **WHEN** a program runs `"abc".match("a")`
- **THEN** it is refused as a message `str` does not understand
