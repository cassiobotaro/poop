## ADDED Requirements

### Requirement: recursive_repr answers a block a class sends its repr method to
`Reprlib.recursive_repr(fillvalue="...")` SHALL answer a block that, sent a
method, answers a block that answers `fillvalue` when the method is called
again on the same object while it runs.

#### Scenario: An object that comes round again
- **WHEN** a class holds `shown = Reprlib.recursive_repr("<loop>")(lambda self: "Loop({})".format(self.shown()))` and a program runs `Loop().shown().print()`
- **THEN** it prints `Loop(<loop>)`

#### Scenario: A fill value of another kind
- **WHEN** a program runs `Reprlib.recursive_repr(5)`
- **THEN** a `TypeError` is raised reading `#recursive_repr's fillvalue must be a str, got an int`
