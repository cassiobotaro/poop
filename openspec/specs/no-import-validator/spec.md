# no-import-validator Specification

## Purpose

Which statements the `no_import` validator refuses and the sentence it answers
with, including the names POOP injects into every program.

## Requirements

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

### Requirement: Importing math names Math
The validator SHALL refuse an import of `math`, or of a name from it, with a
sentence that names `Math`.

#### Scenario: import math
- **WHEN** a program contains `import math`
- **THEN** validation fails with `import is forbidden — math is already in scope as Math, as in Math.sqrt(2)`

#### Scenario: from math import sqrt
- **WHEN** a program contains `from math import sqrt`
- **THEN** validation fails with `import is forbidden — math is already in scope as Math, as in Math.sqrt(2)`

### Requirement: Importing random names Random
The validator SHALL refuse an import of `random`, or of a name from it, with a
sentence that names `Random`.

#### Scenario: import random
- **WHEN** a program contains `import random`
- **THEN** validation fails with `import is forbidden — random is already in scope as Random, as in Random.randint(1, 6)`

#### Scenario: from random import choice
- **WHEN** a program contains `from random import choice`
- **THEN** validation fails with `import is forbidden — random is already in scope as Random, as in Random.randint(1, 6)`

### Requirement: Importing statistics names Statistics
The validator SHALL refuse an import of `statistics`, or of a name from it,
with a sentence that names `Statistics`.

#### Scenario: import statistics
- **WHEN** a program contains `import statistics`
- **THEN** validation fails with `import is forbidden — statistics is already in scope as Statistics, as in Statistics.mean([1, 2, 3])`

#### Scenario: from statistics import mean
- **WHEN** a program contains `from statistics import mean`
- **THEN** validation fails with `import is forbidden — statistics is already in scope as Statistics, as in Statistics.mean([1, 2, 3])`

### Requirement: Importing json names Json
The validator SHALL refuse an import of `json`, or of a name from it, with a
sentence that names `Json`.

#### Scenario: import json
- **WHEN** a program contains `import json`
- **THEN** validation fails with `import is forbidden — json is already in scope as Json, as in Json.dumps([1, 2])`

#### Scenario: from json import loads
- **WHEN** a program contains `from json import loads`
- **THEN** validation fails with `import is forbidden — json is already in scope as Json, as in Json.dumps([1, 2])`

### Requirement: Importing re names Re
The validator SHALL refuse an import of `re`, or of a name from it, with a
sentence that names `Re`.

#### Scenario: import re
- **WHEN** a program contains `import re`
- **THEN** validation fails with `import is forbidden — re is already in scope as Re, as in Re.search("a+", "baa")`

#### Scenario: from re import sub
- **WHEN** a program contains `from re import sub`
- **THEN** validation fails with `import is forbidden — re is already in scope as Re, as in Re.search("a+", "baa")`

### Requirement: Importing decimal names Decimal
The validator SHALL refuse an import of `decimal`, or of a name from it, with a
sentence that names `Decimal`.

#### Scenario: import decimal
- **WHEN** a program contains `import decimal`
- **THEN** validation fails with `import is forbidden — decimal is already in scope as Decimal, as in Decimal("1.10")`

#### Scenario: from decimal import Decimal
- **WHEN** a program contains `from decimal import Decimal, getcontext`
- **THEN** validation fails with `import is forbidden — decimal is already in scope as Decimal, as in Decimal("1.10")`

### Requirement: Importing textwrap names Textwrap
The validator SHALL refuse an import of `textwrap`, or of a name from it,
with a sentence that names `Textwrap`.

#### Scenario: import textwrap
- **WHEN** a program contains `import textwrap`
- **THEN** validation fails with `import is forbidden — textwrap is already in scope as Textwrap, as in Textwrap.fill("some text", width=40)`

#### Scenario: from textwrap import fill
- **WHEN** a program contains `from textwrap import fill`
- **THEN** validation fails with `import is forbidden — textwrap is already in scope as Textwrap, as in Textwrap.fill("some text", width=40)`

### Requirement: Importing string names String
The validator SHALL refuse an import of `string`, or of a name from it, with a
sentence that names `String`.

#### Scenario: import string
- **WHEN** a program contains `import string`
- **THEN** validation fails with `import is forbidden — string is already in scope as String, as in String.capwords("hello world")`

#### Scenario: from string import Template
- **WHEN** a program contains `from string import Template`
- **THEN** validation fails with `import is forbidden — string is already in scope as String, as in String.capwords("hello world")`

### Requirement: Importing fractions names Fraction
The validator SHALL refuse an import of `fractions`, or of a name from it,
with a sentence that names `Fraction`.

#### Scenario: from fractions import Fraction
- **WHEN** a program contains `from fractions import Fraction`
- **THEN** validation fails with `import is forbidden — fractions is already in scope as Fraction, as in Fraction(3, 4)`

### Requirement: Importing enum names the enum names
The validator SHALL refuse an import of `enum`, or of a name from it, with a
sentence that names the six injected enum names.

#### Scenario: import enum
- **WHEN** a program contains `import enum`
- **THEN** validation fails with `import is forbidden — enum is already in scope as Enum, IntEnum, StrEnum, Flag, IntFlag and auto, as in class Color(Enum)`

#### Scenario: from enum import Enum
- **WHEN** a program contains `from enum import Enum`
- **THEN** validation fails with `import is forbidden — enum is already in scope as Enum, IntEnum, StrEnum, Flag, IntFlag and auto, as in class Color(Enum)`

### Requirement: Importing heapq names Heapq
The validator SHALL refuse an import of `heapq`, or of a name from it, with a
sentence that names `Heapq`.

#### Scenario: import heapq
- **WHEN** a program contains `import heapq`
- **THEN** validation fails with `import is forbidden — heapq is already in scope as Heapq, as in Heapq.nsmallest(2, [3, 1, 2])`

#### Scenario: from heapq import heappush
- **WHEN** a program contains `from heapq import heappush`
- **THEN** validation fails with `import is forbidden — heapq is already in scope as Heapq, as in Heapq.nsmallest(2, [3, 1, 2])`

### Requirement: Importing itertools names Itertools
The validator SHALL refuse an import of `itertools`, or of a name from it,
with a sentence that names `Itertools`.

#### Scenario: import itertools
- **WHEN** a program contains `import itertools`
- **THEN** validation fails with `import is forbidden — itertools is already in scope as Itertools, as in Itertools.count(1)`

#### Scenario: from itertools import chain
- **WHEN** a program contains `from itertools import chain`
- **THEN** validation fails with `import is forbidden — itertools is already in scope as Itertools, as in Itertools.count(1)`

### Requirement: Importing bisect names Bisect
The validator SHALL refuse an import of `bisect`, or of a name from it, with a
sentence that names `Bisect`.

#### Scenario: import bisect
- **WHEN** a program contains `import bisect`
- **THEN** validation fails with `import is forbidden — bisect is already in scope as Bisect, as in Bisect.bisect([1, 3, 5], 4)`

#### Scenario: from bisect import insort
- **WHEN** a program contains `from bisect import insort`
- **THEN** validation fails with `import is forbidden — bisect is already in scope as Bisect, as in Bisect.bisect([1, 3, 5], 4)`

### Requirement: Importing colorsys names Colorsys
The validator SHALL refuse an import of `colorsys`, or of a name from it, with
a sentence that names `Colorsys`.

#### Scenario: import colorsys
- **WHEN** a program contains `import colorsys`
- **THEN** validation fails with `import is forbidden — colorsys is already in scope as Colorsys, as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)`

#### Scenario: from colorsys import rgb_to_hsv
- **WHEN** a program contains `from colorsys import rgb_to_hsv`
- **THEN** validation fails with `import is forbidden — colorsys is already in scope as Colorsys, as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)`

### Requirement: Importing calendar names Calendar
The validator SHALL refuse an import of `calendar`, or of a name from it, with
a sentence that names `Calendar`.

#### Scenario: import calendar
- **WHEN** a program contains `import calendar`
- **THEN** validation fails with `import is forbidden — calendar is already in scope as Calendar, as in Calendar.isleap(2028)`

#### Scenario: from calendar import isleap
- **WHEN** a program contains `from calendar import isleap`
- **THEN** validation fails with `import is forbidden — calendar is already in scope as Calendar, as in Calendar.isleap(2028)`

### Requirement: Importing unicodedata names Unicodedata
The validator SHALL refuse an import of `unicodedata`, or of a name from it,
with a sentence that names `Unicodedata`.

#### Scenario: import unicodedata
- **WHEN** a program contains `import unicodedata`
- **THEN** validation fails with `import is forbidden — unicodedata is already in scope as Unicodedata, as in Unicodedata.name("é")`

#### Scenario: from unicodedata import name
- **WHEN** a program contains `from unicodedata import name`
- **THEN** validation fails with `import is forbidden — unicodedata is already in scope as Unicodedata, as in Unicodedata.name("é")`

### Requirement: Importing difflib names Difflib
The validator SHALL refuse an import of `difflib`, or of a name from it, with
a sentence that names `Difflib`.

#### Scenario: import difflib
- **WHEN** a program contains `import difflib`
- **THEN** validation fails with `import is forbidden — difflib is already in scope as Difflib, as in Difflib.get_close_matches("appel", ["apple", "ape"])`

#### Scenario: from difflib import ndiff
- **WHEN** a program contains `from difflib import ndiff`
- **THEN** validation fails with `import is forbidden — difflib is already in scope as Difflib, as in Difflib.get_close_matches("appel", ["apple", "ape"])`
