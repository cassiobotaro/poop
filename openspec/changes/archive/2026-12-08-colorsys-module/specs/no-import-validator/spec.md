## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Colorsys) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Colorsys) are already in scope`

## ADDED Requirements

### Requirement: Importing colorsys names Colorsys
The validator SHALL refuse an import of `colorsys`, or of a name from it, with
a sentence that names `Colorsys`.

#### Scenario: import colorsys
- **WHEN** a program contains `import colorsys`
- **THEN** validation fails with `import is forbidden — colorsys is already in scope as Colorsys, as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)`

#### Scenario: from colorsys import rgb_to_hsv
- **WHEN** a program contains `from colorsys import rgb_to_hsv`
- **THEN** validation fails with `import is forbidden — colorsys is already in scope as Colorsys, as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)`
