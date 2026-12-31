# html-type Specification

## Purpose

`Html`, the injected class that mirrors Python's `html` module: its two
functions as class-side messages, what each answers and what each refuses.

## Requirements

### Requirement: Html is reachable and has no instances
`Html` SHALL be in scope in every program with no import, SHALL answer `Html`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Html.name().print()`
- **THEN** it prints `Html`

#### Scenario: Instantiating it
- **WHEN** a program runs `Html()`
- **THEN** a `TypeError` is raised reading `Html has no instances — send its functions to the class, as in Html.escape("<b>")`

#### Scenario: Shadowing it
- **WHEN** a program contains `Html = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every html function is a message of Html
`Html` SHALL answer every function in Python 3.15's `html.__all__`, under the
same name and parameters, answering the `str` `html` answers.

#### Scenario: Escaping markup
- **WHEN** a program runs `Html.escape("<b>Tom & 'Jerry'</b>").print()`
- **THEN** it prints `&lt;b&gt;Tom &amp; &#x27;Jerry&#x27;&lt;/b&gt;`

#### Scenario: Escaping without quotes
- **WHEN** a program runs `Html.escape("it's", quote=False).print()`
- **THEN** it prints `it's`

#### Scenario: Unescaping references
- **WHEN** a program runs `Html.unescape("&lt;p&gt;caf&eacute;").print()`
- **THEN** it prints `<p>café`

### Requirement: A wrong kind is refused in POOP's words
`Html` SHALL refuse an argument of the wrong kind with a `TypeError` that
names the message and the argument.

#### Scenario: A text that is not a str
- **WHEN** a program runs `Html.escape(5)`
- **THEN** a `TypeError` is raised reading `#escape expects a str, got an int`

#### Scenario: A quote that is not a bool
- **WHEN** a program runs `Html.escape("<", quote="yes")`
- **THEN** a `TypeError` is raised reading `#escape's quote must be a bool, got a str`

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
