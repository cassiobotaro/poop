## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Colorsys, Calendar, Unicodedata, Difflib) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Colorsys, Calendar, Unicodedata, Difflib) are already in scope`

## ADDED Requirements

### Requirement: Importing difflib names Difflib
The validator SHALL refuse an import of `difflib`, or of a name from it, with
a sentence that names `Difflib`.

#### Scenario: import difflib
- **WHEN** a program contains `import difflib`
- **THEN** validation fails with `import is forbidden — difflib is already in scope as Difflib, as in Difflib.get_close_matches("appel", ["apple", "ape"])`

#### Scenario: from difflib import ndiff
- **WHEN** a program contains `from difflib import ndiff`
- **THEN** validation fails with `import is forbidden — difflib is already in scope as Difflib, as in Difflib.get_close_matches("appel", ["apple", "ape"])`
