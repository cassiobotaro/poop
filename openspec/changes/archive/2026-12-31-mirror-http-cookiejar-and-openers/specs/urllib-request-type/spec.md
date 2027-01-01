## ADDED Requirements

### Requirement: Urllib.request builds openers of handlers
`Urllib.request` SHALL answer every name of `urllib.request.__all__`. An opener
SHALL ask its handlers in Python's order, and a handler of the program's SHALL
be asked by the name of its messages, for any scheme.

#### Scenario: A scheme of the program's
- **WHEN** a subclass of `Urllib.request.BaseHandler` writes `foo_open(self, req)` and a program opens `foo:x` with an opener built of it
- **THEN** the opener answers what `foo_open` answers

#### Scenario: An installed opener
- **WHEN** a program runs `Urllib.request.install_opener(opener)`
- **THEN** `Urllib.request.urlopen` asks `opener`, until `install_opener(None)` is sent

#### Scenario: What is no handler
- **WHEN** a program runs `Urllib.request.build_opener(3)`
- **THEN** a `TypeError` is raised that reads `#build_opener expects a handler, got an int`
