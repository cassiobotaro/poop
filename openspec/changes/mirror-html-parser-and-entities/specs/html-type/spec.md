## ADDED Requirements

### Requirement: Html.parser reads a page through a program's class
`Html.parser.HTMLParser` SHALL send itself a `handle_*` message for each tag,
text, comment, declaration and reference it finds, as Python's does, and what a
program's subclass overrides SHALL be what runs. `Html.parser` SHALL refuse to
be instantiated.

#### Scenario: The tags of a page
- **WHEN** a subclass whose `handle_starttag(self, tag, attrs)` prints `(tag, attrs)` is fed `<a href="/x" hidden>`
- **THEN** it prints `a [('href', '/x'), ('hidden', None)]`

#### Scenario: A page in pieces
- **WHEN** that subclass is fed `<a hr` and then `ef="/x">`
- **THEN** it prints `a [('href', '/x')]` once

#### Scenario: What is no text
- **WHEN** a program runs `Html.parser.HTMLParser().feed(5)`
- **THEN** a `TypeError` is raised reading `#feed expects a str, got an int`

### Requirement: Html.entities holds the tables of named characters
`Html.entities` SHALL answer `html5`, `name2codepoint`, `codepoint2name` and
`entitydefs` as dicts, and SHALL refuse to be instantiated.

#### Scenario: A named character
- **WHEN** a program runs `Html.entities.html5.at("eacute;").print()`
- **THEN** it prints `é`
