## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap) are already in scope`

## ADDED Requirements

### Requirement: Importing collections names the collections names
The validator SHALL refuse an import of `collections`, of a submodule of it,
or of a name from it, with a sentence that names the six injected names.

#### Scenario: import collections
- **WHEN** a program contains `import collections`
- **THEN** validation fails with `import is forbidden — collections is already in scope as Counter, deque, defaultdict, OrderedDict, namedtuple and ChainMap, as in Counter("abracadabra")`

#### Scenario: from collections import Counter
- **WHEN** a program contains `from collections import Counter`
- **THEN** validation fails with `import is forbidden — collections is already in scope as Counter, deque, defaultdict, OrderedDict, namedtuple and ChainMap, as in Counter("abracadabra")`
