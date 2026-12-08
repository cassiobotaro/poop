## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Zlib, Csv, dataclass, field, KW_ONLY, InitVar, Dataclasses, ElementTree) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Zlib, Csv, dataclass, field, KW_ONLY, InitVar, Dataclasses, ElementTree) are already in scope`

## ADDED Requirements

### Requirement: Importing from xml names ElementTree
The validator SHALL refuse an import of `xml`, of any of its submodules, or
of a name from one, with a sentence that names `ElementTree`.

#### Scenario: import xml.etree.ElementTree as ET
- **WHEN** a program contains `import xml.etree.ElementTree as ET`
- **THEN** validation fails with `import is forbidden — xml.etree.ElementTree is already in scope as ElementTree, as in ElementTree.fromstring("<a/>")`

#### Scenario: from xml.etree import ElementTree
- **WHEN** a program contains `from xml.etree import ElementTree`
- **THEN** validation fails with `import is forbidden — xml.etree.ElementTree is already in scope as ElementTree, as in ElementTree.fromstring("<a/>")`
