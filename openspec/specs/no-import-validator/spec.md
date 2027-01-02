# no-import-validator Specification

## Purpose

Which statements the `no_import` validator refuses and the sentence it answers
with, including the names POOP injects into every program.

## Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an import of a module POOP does not mirror with one
sentence that names the module and lists every name POOP injects into a
program (ADR 292).

#### Scenario: A plain import
- **WHEN** a program contains `import sys`
- **THEN** validation fails with `import is forbidden — sys is not a module POOP mirrors; the names it injects (Try, With, Async, …, Typing) are already in scope`, the list holding every name a program is handed

#### Scenario: A from-import
- **WHEN** a program contains `from sys import argv`
- **THEN** validation fails with `import is forbidden — sys is not a module POOP mirrors; the names it injects (Try, With, Async, …, Typing) are already in scope`, the list holding every name a program is handed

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

### Requirement: Importing datetime names its types
The validator SHALL refuse an import of `datetime`, or of a name from it, with
a sentence that names the five injected types.

#### Scenario: import datetime
- **WHEN** a program contains `import datetime`
- **THEN** validation fails with `import is forbidden — datetime's types are already in scope as Date, Time, DateTime, TimeDelta and TimeZone, as in Date.today()`

#### Scenario: from datetime import date
- **WHEN** a program contains `from datetime import date`
- **THEN** validation fails with `import is forbidden — datetime's types are already in scope as Date, Time, DateTime, TimeDelta and TimeZone, as in Date.today()`

### Requirement: Importing time names Time
The validator SHALL refuse an import of `time`, or of a name from it, with a
sentence that names `Time`, which carries the module (ADR 141).

#### Scenario: import time
- **WHEN** a program contains `import time`
- **THEN** validation fails with `import is forbidden — time is already in scope as Time, as in Time.sleep(1)`

#### Scenario: from time import sleep
- **WHEN** a program contains `from time import sleep, perf_counter`
- **THEN** validation fails with `import is forbidden — time is already in scope as Time, as in Time.sleep(1)`

### Requirement: Importing secrets names Secrets
The validator SHALL refuse an import of `secrets`, or of a name from it,
with a sentence that names `Secrets`.

#### Scenario: import secrets
- **WHEN** a program contains `import secrets`
- **THEN** validation fails with `import is forbidden — secrets is already in scope as Secrets, as in Secrets.token_hex(16)`

#### Scenario: from secrets import token_hex
- **WHEN** a program contains `from secrets import token_hex`
- **THEN** validation fails with `import is forbidden — secrets is already in scope as Secrets, as in Secrets.token_hex(16)`

### Requirement: Importing pathlib names Path
The validator SHALL refuse an import of `pathlib`, or of a name from it, with
a sentence that names `Path`.

#### Scenario: import pathlib
- **WHEN** a program contains `import pathlib`
- **THEN** validation fails with `import is forbidden — pathlib is already in scope as Path, as in Path("data.txt")`

#### Scenario: from pathlib import Path
- **WHEN** a program contains `from pathlib import Path`
- **THEN** validation fails with `import is forbidden — pathlib is already in scope as Path, as in Path("data.txt")`

### Requirement: Importing collections names the collections names
The validator SHALL refuse an import of `collections`, of a submodule of it,
or of a name from it, with a sentence that names the six injected names.

#### Scenario: import collections
- **WHEN** a program contains `import collections`
- **THEN** validation fails with `import is forbidden — collections is already in scope as Counter, deque, defaultdict, OrderedDict, namedtuple and ChainMap, as in Counter("abracadabra")`

#### Scenario: from collections import Counter
- **WHEN** a program contains `from collections import Counter`
- **THEN** validation fails with `import is forbidden — collections is already in scope as Counter, deque, defaultdict, OrderedDict, namedtuple and ChainMap, as in Counter("abracadabra")`

### Requirement: Importing base64 names Base64
The validator SHALL refuse an import of `base64`, or of a name from it, with a
sentence that names `Base64`.

#### Scenario: import base64
- **WHEN** a program contains `import base64`
- **THEN** validation fails with `import is forbidden — base64 is already in scope as Base64, as in Base64.b64encode(b"hi")`

#### Scenario: from base64 import b64encode
- **WHEN** a program contains `from base64 import b64encode`
- **THEN** validation fails with `import is forbidden — base64 is already in scope as Base64, as in Base64.b64encode(b"hi")`

### Requirement: Importing hashlib names Hashlib
The validator SHALL refuse an import of `hashlib`, or of a name from it, with
a sentence that names `Hashlib`.

#### Scenario: import hashlib
- **WHEN** a program contains `import hashlib`
- **THEN** validation fails with `import is forbidden — hashlib is already in scope as Hashlib, as in Hashlib.sha256(b"poop")`

### Requirement: Importing uuid names Uuid
The validator SHALL refuse an import of `uuid`, or of a name from it, with a
sentence that names `Uuid`.

#### Scenario: import uuid
- **WHEN** a program contains `import uuid`
- **THEN** validation fails with `import is forbidden — uuid is already in scope as Uuid, as in Uuid.uuid4()`

### Requirement: Importing fnmatch names Fnmatch
The validator SHALL refuse an import of `fnmatch`, or of a name from it, with
a sentence that names `Fnmatch`.

#### Scenario: import fnmatch
- **WHEN** a program contains `import fnmatch`
- **THEN** validation fails with `import is forbidden — fnmatch is already in scope as Fnmatch, as in Fnmatch.fnmatch("poop.py", "*.py")`

#### Scenario: from fnmatch import filter
- **WHEN** a program contains `from fnmatch import filter`
- **THEN** validation fails with `import is forbidden — fnmatch is already in scope as Fnmatch, as in Fnmatch.fnmatch("poop.py", "*.py")`

### Requirement: Importing glob names Glob
The validator SHALL refuse an import of `glob`, or of a name from it, with a
sentence that names `Glob`.

#### Scenario: import glob
- **WHEN** a program contains `import glob`
- **THEN** validation fails with `import is forbidden — glob is already in scope as Glob, as in Glob.glob("*.txt")`

#### Scenario: from glob import glob
- **WHEN** a program contains `from glob import glob`
- **THEN** validation fails with `import is forbidden — glob is already in scope as Glob, as in Glob.glob("*.txt")`

### Requirement: Importing csv names Csv
The validator SHALL refuse an import of `csv`, or of a name from it, with a
sentence that names `Csv`.

#### Scenario: import csv
- **WHEN** a program contains `import csv`
- **THEN** validation fails with `import is forbidden — csv is already in scope as Csv, as in Csv.reader(["a,b", "1,2"])`

#### Scenario: from csv import reader
- **WHEN** a program contains `from csv import reader`
- **THEN** validation fails with `import is forbidden — csv is already in scope as Csv, as in Csv.reader(["a,b", "1,2"])`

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

### Requirement: Importing dataclasses names its injected names
The validator SHALL refuse an import of `dataclasses`, or of a name from it,
with a sentence that names the five injected names.

#### Scenario: import dataclasses
- **WHEN** a program contains `import dataclasses`
- **THEN** validation fails with `import is forbidden — dataclasses is already in scope as dataclass, field, KW_ONLY, InitVar and Dataclasses, as in @dataclass over class Point(Object)`

#### Scenario: from dataclasses import dataclass
- **WHEN** a program contains `from dataclasses import dataclass, field`
- **THEN** validation fails with `import is forbidden — dataclasses is already in scope as dataclass, field, KW_ONLY, InitVar and Dataclasses, as in @dataclass over class Point(Object)`

### Requirement: Importing asyncio names Async
The validator SHALL refuse an import of `asyncio`, or of a name from it,
with a sentence that names `Async`.

#### Scenario: import asyncio
- **WHEN** a program contains `import asyncio`
- **THEN** validation fails with `import is forbidden — asyncio is already in scope as Async, as in Async.run(obj.main())`

#### Scenario: from asyncio import Queue
- **WHEN** a program contains `from asyncio import Queue`
- **THEN** validation fails with `import is forbidden — asyncio is already in scope as Async, as in Async.run(obj.main())`

### Requirement: Importing zoneinfo names ZoneInfo
The validator SHALL refuse an import of `zoneinfo`, or of a name from it, with
a sentence that names `ZoneInfo`.

#### Scenario: import zoneinfo
- **WHEN** a program contains `import zoneinfo`
- **THEN** validation fails with `import is forbidden — zoneinfo is already in scope as ZoneInfo, as in ZoneInfo("America/Sao_Paulo")`

#### Scenario: from zoneinfo import ZoneInfo
- **WHEN** a program contains `from zoneinfo import ZoneInfo`
- **THEN** validation fails with `import is forbidden — zoneinfo is already in scope as ZoneInfo, as in ZoneInfo("America/Sao_Paulo")`

### Requirement: Importing operator names Operator
The validator SHALL refuse an import of `operator`, or of a name from it, with
a sentence that names `Operator`.

#### Scenario: import operator
- **WHEN** a program contains `import operator`
- **THEN** validation fails with `import is forbidden — operator is already in scope as Operator, as in Operator.add(1, 2)`

#### Scenario: from operator import itemgetter
- **WHEN** a program contains `from operator import itemgetter`
- **THEN** validation fails with `import is forbidden — operator is already in scope as Operator, as in Operator.add(1, 2)`

### Requirement: Importing functools names Functools
The validator SHALL refuse an import of `functools`, or of a name from it, with
a sentence that names `Functools`.

#### Scenario: import functools
- **WHEN** a program contains `import functools`
- **THEN** validation fails with `import is forbidden — functools is already in scope as Functools, as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])`

#### Scenario: from functools import reduce
- **WHEN** a program contains `from functools import reduce`
- **THEN** validation fails with `import is forbidden — functools is already in scope as Functools, as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])`

### Requirement: Importing from xml names ElementTree
The validator SHALL refuse an import of `xml`, of any of its submodules, or
of a name from one, with a sentence that names `ElementTree`.

#### Scenario: import xml.etree.ElementTree as ET
- **WHEN** a program contains `import xml.etree.ElementTree as ET`
- **THEN** validation fails with `import is forbidden — xml.etree.ElementTree is already in scope as ElementTree, as in ElementTree.fromstring("<a/>")`

#### Scenario: from xml.etree import ElementTree
- **WHEN** a program contains `from xml.etree import ElementTree`
- **THEN** validation fails with `import is forbidden — xml.etree.ElementTree is already in scope as ElementTree, as in ElementTree.fromstring("<a/>")`

### Requirement: Importing from email names Email
The validator SHALL refuse an import of `email`, of any of its submodules,
or of a name from one, with a sentence that names `Email`.

#### Scenario: import email
- **WHEN** a program contains `import email`
- **THEN** validation fails with `import is forbidden — email is already in scope as Email, as in Email.message_from_string(text)`

#### Scenario: from email.message import EmailMessage
- **WHEN** a program contains `from email.message import EmailMessage`
- **THEN** validation fails with `import is forbidden — email is already in scope as Email, as in Email.message_from_string(text)`

### Requirement: Importing logging names Logging
The validator SHALL refuse an import of `logging`, of a name from it, or of a
submodule of it, with a sentence that names `Logging`.

#### Scenario: import logging
- **WHEN** a program contains `import logging`
- **THEN** validation fails with `import is forbidden — logging is already in scope as Logging, as in Logging.getLogger("app")`

#### Scenario: import logging.handlers
- **WHEN** a program contains `import logging.handlers`
- **THEN** validation fails with `import is forbidden — logging is already in scope as Logging, as in Logging.getLogger("app")`

### Requirement: Importing sqlite3 names Sqlite3
The validator SHALL refuse an import of `sqlite3`, or of a name from it, with
a sentence that names `Sqlite3`.

#### Scenario: import sqlite3
- **WHEN** a program contains `import sqlite3`
- **THEN** validation fails with `import is forbidden — sqlite3 is already in scope as Sqlite3, as in Sqlite3.connect(":memory:")`

#### Scenario: from sqlite3 import connect
- **WHEN** a program contains `from sqlite3 import connect`
- **THEN** validation fails with `import is forbidden — sqlite3 is already in scope as Sqlite3, as in Sqlite3.connect(":memory:")`

### Requirement: Importing html names Html
The validator SHALL refuse an import of `html`, of a submodule of it or of a
name from it, with a sentence that names `Html`, and the sentence for any
other import SHALL list `Html` among the injected names.

#### Scenario: import html
- **WHEN** a program contains `import html`
- **THEN** validation fails with `import is forbidden — html is already in scope as Html, as in Html.escape("<b>")`

#### Scenario: import html.parser
- **WHEN** a program contains `import html.parser`
- **THEN** validation fails with `import is forbidden — html is already in scope as Html, as in Html.escape("<b>")`

#### Scenario: Another import
- **WHEN** a program contains `import os`
- **THEN** the sentence it fails with lists `Html` among the injected names

### Requirement: Importing shlex names Shlex
The validator SHALL refuse an import of `shlex` or of a name from it with a
sentence that names `Shlex`, and the sentence for any other import SHALL list
`Shlex` among the injected names.

#### Scenario: import shlex
- **WHEN** a program contains `import shlex`
- **THEN** validation fails with `import is forbidden — shlex is already in scope as Shlex, as in Shlex.split("cp 'my file' dest")`

#### Scenario: from shlex import split
- **WHEN** a program contains `from shlex import split`
- **THEN** validation fails with `import is forbidden — shlex is already in scope as Shlex, as in Shlex.split("cp 'my file' dest")`

#### Scenario: Another import
- **WHEN** a program contains `import os`
- **THEN** the sentence it fails with lists `Shlex` among the injected names

### Requirement: Importing graphlib names Graphlib
The validator SHALL refuse an import of `graphlib` or of a name from it with
a sentence that names `Graphlib`, and the sentence for any other import SHALL
list `Graphlib` among the injected names.

#### Scenario: import graphlib
- **WHEN** a program contains `import graphlib`
- **THEN** validation fails with `import is forbidden — graphlib is already in scope as Graphlib, as in Graphlib.TopologicalSorter({"b": ["a"]})`

#### Scenario: from graphlib import TopologicalSorter
- **WHEN** a program contains `from graphlib import TopologicalSorter`
- **THEN** validation fails with `import is forbidden — graphlib is already in scope as Graphlib, as in Graphlib.TopologicalSorter({"b": ["a"]})`

#### Scenario: Another import
- **WHEN** a program contains `import os`
- **THEN** the sentence it fails with lists `Graphlib` among the injected names

### Requirement: Importing pprint names Pprint
The validator SHALL refuse an import of `pprint` or of a name from it with a
sentence that names `Pprint`, and the sentence for any other import SHALL
list `Pprint` among the injected names.

#### Scenario: import pprint
- **WHEN** a program contains `import pprint`
- **THEN** validation fails with `import is forbidden — pprint is already in scope as Pprint, as in Pprint.pprint(data, width=40)`

#### Scenario: from pprint import pformat
- **WHEN** a program contains `from pprint import pformat`
- **THEN** validation fails with `import is forbidden — pprint is already in scope as Pprint, as in Pprint.pprint(data, width=40)`

#### Scenario: Another import
- **WHEN** a program contains `import os`
- **THEN** the sentence it fails with lists `Pprint` among the injected names

### Requirement: Importing http names HTTPStatus and HTTPMethod
The validator SHALL refuse an import of `http`, of one of its submodules, or
of a name from either, with a sentence that names `Http`, `HTTPStatus` and
`HTTPMethod`.

#### Scenario: from http import HTTPStatus
- **WHEN** a program contains `from http import HTTPStatus`
- **THEN** validation fails with `import is forbidden — http is already in scope as Http, HTTPStatus and HTTPMethod, as in Http.client.HTTPConnection("example.com")`

#### Scenario: import http.client
- **WHEN** a program contains `import http.client`
- **THEN** validation fails with `import is forbidden — http is already in scope as Http, HTTPStatus and HTTPMethod, as in Http.client.HTTPConnection("example.com")`

### Requirement: Importing urllib names Urllib
The validator SHALL refuse an import of `urllib`, of one of its modules, or
of a name from either, with a sentence that names `Urllib`.

#### Scenario: import urllib.parse
- **WHEN** a program contains `import urllib.parse`
- **THEN** validation fails with `import is forbidden — urllib is already in scope as Urllib, as in Urllib.parse.quote("a b")`

#### Scenario: from urllib.parse import quote
- **WHEN** a program contains `from urllib.parse import quote`
- **THEN** validation fails with `import is forbidden — urllib is already in scope as Urllib, as in Urllib.parse.quote("a b")`

### Requirement: Importing argparse names Argparse
The validator SHALL refuse an import of `argparse`, or of a name from it, with
a sentence that names `Argparse`.

#### Scenario: import argparse
- **WHEN** a program contains `import argparse`
- **THEN** validation fails with `import is forbidden — argparse is already in scope as Argparse, as in Argparse.ArgumentParser(prog="app")`

### Requirement: Importing struct names Struct
The validator SHALL refuse an import of `struct`, or of a name from it,
with a sentence that names `Struct`.

#### Scenario: import struct
- **WHEN** a program contains `import struct`
- **THEN** validation fails with `import is forbidden — struct is already in scope as Struct, as in Struct.pack(">I", 1)`

#### Scenario: from struct import pack
- **WHEN** a program contains `from struct import pack`
- **THEN** validation fails with `import is forbidden — struct is already in scope as Struct, as in Struct.pack(">I", 1)`

### Requirement: Importing array names Array
The validator SHALL refuse an import of `array`, or of a name from it,
with a sentence that names `Array`.

#### Scenario: import array
- **WHEN** a program contains `import array`
- **THEN** validation fails with `import is forbidden — array is already in scope as Array, as in Array("i", [1, 2])`

#### Scenario: from array import array
- **WHEN** a program contains `from array import array`
- **THEN** validation fails with `import is forbidden — array is already in scope as Array, as in Array("i", [1, 2])`

### Requirement: Importing cmath names Cmath
The validator SHALL refuse an import of `cmath`, or of a name from it, with
a sentence that names `Cmath`.

#### Scenario: import cmath
- **WHEN** a program contains `import cmath`
- **THEN** validation fails with `import is forbidden — cmath is already in scope as Cmath, as in Cmath.sqrt(-1)`

### Requirement: Importing copy names Copy
The validator SHALL refuse an import of `copy`, or of a name from it, with
a sentence that names `Copy`.

#### Scenario: import copy
- **WHEN** a program contains `import copy`
- **THEN** validation fails with `import is forbidden — copy is already in scope as Copy, as in Copy.deepcopy(xs)`

### Requirement: Importing binascii names Binascii
The validator SHALL refuse an import of `binascii`, or of a name from it, with
a sentence that names `Binascii`.

#### Scenario: import binascii
- **WHEN** a program contains `import binascii`
- **THEN** validation fails with `import is forbidden — binascii is already in scope as Binascii, as in Binascii.hexlify(b"hi")`

### Requirement: Importing mimetypes names Mimetypes
The validator SHALL refuse an import of `mimetypes`, or of a name from it, with
a sentence that names `Mimetypes`.

#### Scenario: import mimetypes
- **WHEN** a program contains `import mimetypes`
- **THEN** validation fails with `import is forbidden — mimetypes is already in scope as Mimetypes, as in Mimetypes.guess_type("page.html")`

### Requirement: Importing bz2 names Bz2
The validator SHALL refuse an import of `bz2`, or of a name from it, with
a sentence that names `Bz2`.

#### Scenario: import bz2
- **WHEN** a program contains `import bz2`
- **THEN** validation fails with `import is forbidden — bz2 is already in scope as Bz2, as in Bz2.compress(b"data")`

### Requirement: Importing lzma names Lzma
The validator SHALL refuse an import of `lzma`, or of a name from it, with
a sentence that names `Lzma`.

#### Scenario: import lzma
- **WHEN** a program contains `import lzma`
- **THEN** validation fails with `import is forbidden — lzma is already in scope as Lzma, as in Lzma.compress(b"data")`

### Requirement: Importing tempfile names Tempfile
The validator SHALL refuse an import of `tempfile`, or of a name from it, with
a sentence that names `Tempfile`.

#### Scenario: import tempfile
- **WHEN** a program contains `import tempfile`
- **THEN** validation fails with `import is forbidden — tempfile is already in scope as Tempfile, as in Tempfile.TemporaryFile()`

### Requirement: Importing shutil names Shutil
The validator SHALL refuse an import of `shutil`, or of a name from it, with
a sentence that names `Shutil`.

#### Scenario: import shutil
- **WHEN** a program contains `import shutil`
- **THEN** validation fails with `import is forbidden — shutil is already in scope as Shutil, as in Shutil.copy("a.txt", "b.txt")`

### Requirement: Importing zipfile names Zipfile
The validator SHALL refuse an import of `zipfile`, or of a name from it, with
a sentence that names `Zipfile`.

#### Scenario: import zipfile
- **WHEN** a program contains `import zipfile`
- **THEN** validation fails with `import is forbidden — zipfile is already in scope as Zipfile, as in Zipfile.ZipFile("a.zip")`

### Requirement: Importing tarfile names Tarfile
The validator SHALL refuse an import of `tarfile`, or of a name from it, with
a sentence that names `Tarfile`.

#### Scenario: import tarfile
- **WHEN** a program contains `import tarfile`
- **THEN** validation fails with `import is forbidden — tarfile is already in scope as Tarfile, as in Tarfile.open("a.tar.gz")`

### Requirement: Importing configparser names Configparser
The validator SHALL refuse an import of `configparser`, or of a name from it, with
a sentence that names `Configparser`.

#### Scenario: import configparser
- **WHEN** a program contains `import configparser`
- **THEN** validation fails with `import is forbidden — configparser is already in scope as Configparser, as in Configparser.ConfigParser()`

### Requirement: Importing contextlib names Contextlib
The validator SHALL refuse an import of `contextlib`, or of a name from it, with
a sentence that names `Contextlib`.

#### Scenario: import contextlib
- **WHEN** a program contains `import contextlib`
- **THEN** validation fails with `import is forbidden — contextlib is already in scope as Contextlib, as in Contextlib.suppress(KeyError)`

### Requirement: Importing io names Io
The validator SHALL refuse an import of `io`, or of a name from it, with
a sentence that names `Io`.

#### Scenario: import io
- **WHEN** a program contains `import io`
- **THEN** validation fails with `import is forbidden — io is already in scope as Io, as in Io.StringIO()`

### Requirement: Importing filecmp names Filecmp
The validator SHALL refuse an import of `filecmp`, or of a name from it, with
a sentence that names `Filecmp`.

#### Scenario: import filecmp
- **WHEN** a program contains `import filecmp`
- **THEN** validation fails with `import is forbidden — filecmp is already in scope as Filecmp, as in Filecmp.cmp("a.txt", "b.txt")`

### Requirement: Importing quopri names Quopri
The validator SHALL refuse an import of `quopri`, or of a name from it, with
a sentence that names `Quopri`.

#### Scenario: import quopri
- **WHEN** a program contains `import quopri`
- **THEN** validation fails with `import is forbidden — quopri is already in scope as Quopri, as in Quopri.encodestring(b"a=b")`

### Requirement: Importing reprlib names Reprlib
The validator SHALL refuse an import of `reprlib`, or of a name from it, with
a sentence that names `Reprlib`.

#### Scenario: import reprlib
- **WHEN** a program contains `import reprlib`
- **THEN** validation fails with `import is forbidden — reprlib is already in scope as Reprlib, as in Reprlib.repr(xs)`

### Requirement: Importing plistlib names Plistlib
The validator SHALL refuse an import of `plistlib`, or of a name from it, with
a sentence that names `Plistlib`.

#### Scenario: import plistlib
- **WHEN** a program contains `import plistlib`
- **THEN** validation fails with `import is forbidden — plistlib is already in scope as Plistlib, as in Plistlib.loads(data)`

### Requirement: Importing dbm names Dbm
The validator SHALL refuse an import of `dbm`, or of a name from it, with
a sentence that names `Dbm`.

#### Scenario: import dbm
- **WHEN** a program contains `import dbm`
- **THEN** validation fails with `import is forbidden — dbm is already in scope as Dbm, as in Dbm.open("cache", "c")`

### Requirement: Importing locale names Locale
The validator SHALL refuse an import of `locale`, or of a name from it, with
a sentence that names `Locale`.

#### Scenario: import locale
- **WHEN** a program contains `import locale`
- **THEN** validation fails with `import is forbidden — locale is already in scope as Locale, as in Locale.setlocale(Locale.LC_ALL, "")`

### Requirement: Importing gettext names Gettext
The validator SHALL refuse an import of `gettext`, or of a name from it, with
a sentence that names `Gettext`.

#### Scenario: import gettext
- **WHEN** a program contains `import gettext`
- **THEN** validation fails with `import is forbidden — gettext is already in scope as Gettext, as in Gettext.translation("app", "locale")`

### Requirement: Importing codecs names Codecs
The validator SHALL refuse an import of `codecs`, or of a name from it, with
a sentence that names `Codecs`.

#### Scenario: import codecs
- **WHEN** a program contains `import codecs`
- **THEN** validation fails with `import is forbidden — codecs is already in scope as Codecs, as in Codecs.encode("olá", "utf-8")`

### Requirement: Importing pickle names Pickle
The validator SHALL refuse an import of `pickle`, or of a name from it, with
a sentence that names `Pickle`.

#### Scenario: import pickle
- **WHEN** a program contains `import pickle`
- **THEN** validation fails with `import is forbidden — pickle is already in scope as Pickle, as in Pickle.dumps(xs)`

### Requirement: Importing shelve names Shelve
The validator SHALL refuse an import of `shelve`, or of a name from it, with
a sentence that names `Shelve`.

#### Scenario: import shelve
- **WHEN** a program contains `import shelve`
- **THEN** validation fails with `import is forbidden — shelve is already in scope as Shelve, as in Shelve.open("cache")`

### Requirement: Importing poplib names Poplib
The validator SHALL refuse an import of `poplib`, or of a name from it, with
a sentence that names `Poplib`.

#### Scenario: import poplib
- **WHEN** a program contains `import poplib`
- **THEN** validation fails with `import is forbidden — poplib is already in scope as Poplib, as in Poplib.POP3("mail.example.com")`

### Requirement: Importing smtplib names Smtplib
The validator SHALL refuse an import of `smtplib`, or of a name from it, with
a sentence that names `Smtplib`.

#### Scenario: import smtplib
- **WHEN** a program contains `import smtplib`
- **THEN** validation fails with `import is forbidden — smtplib is already in scope as Smtplib, as in Smtplib.SMTP("mail.example.com")`

### Requirement: Importing imaplib names Imaplib
The validator SHALL refuse an import of `imaplib`, or of a name from it, with
a sentence that names `Imaplib`.

#### Scenario: import imaplib
- **WHEN** a program contains `import imaplib`
- **THEN** validation fails with `import is forbidden — imaplib is already in scope as Imaplib, as in Imaplib.IMAP4("mail.example.com")`

### Requirement: Importing ftplib names Ftplib
The validator SHALL refuse an import of `ftplib`, or of a name from it, with
a sentence that names `Ftplib`.

#### Scenario: import ftplib
- **WHEN** a program contains `import ftplib`
- **THEN** validation fails with `import is forbidden — ftplib is already in scope as Ftplib, as in Ftplib.FTP("ftp.example.com")`

### Requirement: Importing socketserver names Socketserver
The validator SHALL refuse an import of `socketserver`, or of a name from it, with
a sentence that names `Socketserver`.

#### Scenario: import socketserver
- **WHEN** a program contains `import socketserver`
- **THEN** validation fails with `import is forbidden — socketserver is already in scope as Socketserver, as in class Echo(Socketserver.StreamRequestHandler)`

### Requirement: Importing xmlrpc names Xmlrpc
The validator SHALL refuse an import of `xmlrpc`, or of a name from it, with
a sentence that names `Xmlrpc`.

#### Scenario: import xmlrpc
- **WHEN** a program contains `import xmlrpc`
- **THEN** validation fails with `import is forbidden — xmlrpc is already in scope as Xmlrpc, as in Xmlrpc.client.ServerProxy("http://localhost:8000")`

### Requirement: Importing stat names Stat
The validator SHALL refuse an import of `stat`, or of a name from it, with
a sentence that names `Stat`.

#### Scenario: import stat
- **WHEN** a program contains `import stat`
- **THEN** validation fails with `import is forbidden — stat is already in scope as Stat, as in Stat.filemode(Path("a.txt").stat().st_mode)`

### Requirement: Importing getpass names Getpass
The validator SHALL refuse an import of `getpass`, or of a name from it, with
a sentence that names `Getpass`.

#### Scenario: import getpass
- **WHEN** a program contains `import getpass`
- **THEN** validation fails with `import is forbidden — getpass is already in scope as Getpass, as in Getpass.getuser()`

### Requirement: Importing contextvars names Contextvars
The validator SHALL refuse an import of `contextvars`, or of a name from it,
with a sentence that names `Contextvars`.

#### Scenario: import contextvars
- **WHEN** a program contains `import contextvars`
- **THEN** validation fails with `import is forbidden — contextvars is already in scope as Contextvars, as in Contextvars.ContextVar("user")`

### Requirement: Importing hmac names Hmac
The validator SHALL refuse an import of `hmac`, or of a name from it, with
a sentence that names `Hmac`.

#### Scenario: import hmac
- **WHEN** a program contains `import hmac`
- **THEN** validation fails with `import is forbidden — hmac is already in scope as Hmac, as in Hmac.new(b"key", b"msg", "sha256")`

### Requirement: Importing netrc names Netrc
The validator SHALL refuse an import of `netrc`, or of a name from it, with
a sentence that names `Netrc`.

#### Scenario: import netrc
- **WHEN** a program contains `import netrc`
- **THEN** validation fails with `import is forbidden — netrc is already in scope as Netrc, as in Netrc.netrc().authenticators("example.com")`

### Requirement: Importing compression.zstd names Zstd
The validator SHALL refuse an import of `compression.zstd`, or of a name from
it, with a sentence that names `Zstd`. The rest of the `compression` package
SHALL keep the general sentence.

#### Scenario: import compression.zstd
- **WHEN** a program contains `import compression.zstd`
- **THEN** validation fails with `import is forbidden — compression.zstd is already in scope as Zstd, as in Zstd.compress(b"data")`

#### Scenario: from compression import zstd
- **WHEN** a program contains `from compression import zstd`
- **THEN** validation fails with `import is forbidden — compression.zstd is already in scope as Zstd, as in Zstd.compress(b"data")`

#### Scenario: Another module of compression
- **WHEN** a program contains `import compression.gzip`
- **THEN** validation fails with the general sentence that lists every injected name

### Requirement: Importing errno names Errno
The validator SHALL refuse an import of `errno`, or of a name from it, with
a sentence that names `Errno`.

#### Scenario: import errno
- **WHEN** a program contains `import errno`
- **THEN** validation fails with `import is forbidden — errno is already in scope as Errno, as in Errno.ENOENT`

### Requirement: Importing keyword names Keyword
The validator SHALL refuse an import of `keyword`, or of a name from it, with
a sentence that names `Keyword`.

#### Scenario: import keyword
- **WHEN** a program contains `import keyword`
- **THEN** validation fails with `import is forbidden — keyword is already in scope as Keyword, as in Keyword.iskeyword("class")`

### Requirement: Importing ipaddress names Ipaddress
The validator SHALL refuse an import of `ipaddress`, or of a name from it,
with a sentence that names `Ipaddress`.

#### Scenario: import ipaddress
- **WHEN** a program contains `import ipaddress`
- **THEN** validation fails with `import is forbidden — ipaddress is already in scope as Ipaddress, as in Ipaddress.ip_address("192.0.2.1")`

### Requirement: Importing sched names Sched
The validator SHALL refuse an import of `sched`, or of a name from it, with
a sentence that names `Sched`.

#### Scenario: import sched
- **WHEN** a program contains `import sched`
- **THEN** validation fails with `import is forbidden — sched is already in scope as Sched, as in Sched.scheduler()`

### Requirement: Importing mailbox names Mailbox
The validator SHALL refuse an import of `mailbox`, or of a name from it, with
a sentence that names `Mailbox`.

#### Scenario: import mailbox
- **WHEN** a program contains `import mailbox`
- **THEN** validation fails with `import is forbidden — mailbox is already in scope as Mailbox, as in Mailbox.mbox("inbox")`

### Requirement: Importing wave names Wave
The validator SHALL refuse an import of `wave`, or of a name from it, with
a sentence that names `Wave`.

#### Scenario: import wave
- **WHEN** a program contains `import wave`
- **THEN** validation fails with `import is forbidden — wave is already in scope as Wave, as in Wave.open("tone.wav")`

### Requirement: Importing platform names Platform
The validator SHALL refuse an import of `platform`, or of a name from it, with
a sentence that names `Platform`.

#### Scenario: import platform
- **WHEN** a program contains `import platform`
- **THEN** validation fails with `import is forbidden — platform is already in scope as Platform, as in Platform.system()`

### Requirement: Importing traceback names Traceback
The validator SHALL refuse an import of `traceback`, or of a name from it, with
a sentence that names `Traceback`.

#### Scenario: import traceback
- **WHEN** a program contains `import traceback`
- **THEN** validation fails with `import is forbidden — traceback is already in scope as Traceback, as in Traceback.format_exc()`

### Requirement: Importing ssl names Ssl
The validator SHALL refuse an import of `ssl`, or of a name from it, with
a sentence that names `Ssl`.

#### Scenario: import ssl
- **WHEN** a program contains `import ssl`
- **THEN** validation fails with `import is forbidden — ssl is already in scope as Ssl, as in Ssl.create_default_context()`

### Requirement: Importing warnings names Warnings
The validator SHALL refuse an import of `warnings`, or of a name from it, with
a sentence that names `Warnings`.

#### Scenario: import warnings
- **WHEN** a program contains `import warnings`
- **THEN** validation fails with `import is forbidden — warnings is already in scope as Warnings, as in Warnings.warn("careful")`

### Requirement: Importing timeit names Timeit
The validator SHALL refuse an import of `timeit`, or of a name from it, with
a sentence that names `Timeit`.

#### Scenario: import timeit
- **WHEN** a program contains `import timeit`
- **THEN** validation fails with `import is forbidden — timeit is already in scope as Timeit, as in Timeit.timeit(lambda: 2 ** 10, number=1000)`

### Requirement: Importing subprocess names Subprocess
The validator SHALL refuse an import of `subprocess`, or of a name from it,
with a sentence that names `Subprocess`.

#### Scenario: import subprocess
- **WHEN** a program contains `import subprocess`
- **THEN** validation fails with `import is forbidden — subprocess is already in scope as Subprocess, as in Subprocess.run(["ls", "-l"])`

### Requirement: Importing os names Os
The validator SHALL refuse an import of `os` or `os.path`, or of a name from
either, with a sentence that names `Os`.

#### Scenario: import os
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — os is already in scope as Os, as in Os.getcwd()`

#### Scenario: from os.path import join
- **WHEN** a program contains `from os.path import join`
- **THEN** validation fails with `import is forbidden — os is already in scope as Os, as in Os.getcwd()`

### Requirement: Importing cmd names Cmd
The validator SHALL refuse an import of `cmd`, or of a name from it, with a
sentence that names `Cmd`.

#### Scenario: import cmd
- **WHEN** a program contains `import cmd`
- **THEN** validation fails with `import is forbidden — cmd is already in scope as Cmd, as in class Shell(Cmd.Cmd)`

### Requirement: Importing stringprep names Stringprep
The validator SHALL refuse an import of `stringprep`, or of a name from it, with a
sentence that names `Stringprep`.

#### Scenario: import stringprep
- **WHEN** a program contains `import stringprep`
- **THEN** validation fails with `import is forbidden — stringprep is already in scope as Stringprep, as in Stringprep.in_table_c11(" ")`

### Requirement: Importing pickletools names Pickletools
The validator SHALL refuse an import of `pickletools`, or of a name from it, with a
sentence that names `Pickletools`.

#### Scenario: import pickletools
- **WHEN** a program contains `import pickletools`
- **THEN** validation fails with `import is forbidden — pickletools is already in scope as Pickletools, as in Pickletools.dis(Pickle.dumps(xs))`

### Requirement: Importing linecache names Linecache
The validator SHALL refuse an import of `linecache`, or of a name from it, with a
sentence that names `Linecache`.

#### Scenario: import linecache
- **WHEN** a program contains `import linecache`
- **THEN** validation fails with `import is forbidden — linecache is already in scope as Linecache, as in Linecache.getline("notes.txt", 1)`

### Requirement: Importing queue names Queue
The validator SHALL refuse an import of `queue`, or of a name from it, with a
sentence that names `Queue`.

#### Scenario: import queue
- **WHEN** a program contains `import queue`
- **THEN** validation fails with `import is forbidden — queue is already in scope as Queue, as in Queue.Queue()`

### Requirement: Importing atexit names Atexit
The validator SHALL refuse an import of `atexit`, or of a name from it, with a
sentence that names `Atexit`.

#### Scenario: import atexit
- **WHEN** a program contains `import atexit`
- **THEN** validation fails with `import is forbidden — atexit is already in scope as Atexit, as in Atexit.register(lambda: "bye".print())`

### Requirement: Importing webbrowser names Webbrowser
The validator SHALL refuse an import of `webbrowser`, or of a name from it, with a
sentence that names `Webbrowser`.

#### Scenario: import webbrowser
- **WHEN** a program contains `import webbrowser`
- **THEN** validation fails with `import is forbidden — webbrowser is already in scope as Webbrowser, as in Webbrowser.open("https://python.org")`

### Requirement: Importing mmap names Mmap
The validator SHALL refuse an import of `mmap`, or of a name from it, with a
sentence that names `Mmap`.

#### Scenario: import mmap
- **WHEN** a program contains `import mmap`
- **THEN** validation fails with `import is forbidden — mmap is already in scope as Mmap, as in Mmap.mmap(Path("data.bin").open("r+b"), 0)`

### Requirement: Importing fileinput names Fileinput
The validator SHALL refuse an import of `fileinput`, or of a name from it, with a
sentence that names `Fileinput`.

#### Scenario: import fileinput
- **WHEN** a program contains `import fileinput`
- **THEN** validation fails with `import is forbidden — fileinput is already in scope as Fileinput, as in Fileinput.input("notes.txt")`

### Requirement: Importing selectors names Selectors
The validator SHALL refuse an import of `selectors`, or of a name from it, with a
sentence that names `Selectors`.

#### Scenario: import selectors
- **WHEN** a program contains `import selectors`
- **THEN** validation fails with `import is forbidden — selectors is already in scope as Selectors, as in Selectors.DefaultSelector()`

### Requirement: Importing pwd names Pwd
The validator SHALL refuse an import of `pwd`, or of a name from it, with a
sentence that names `Pwd`.

#### Scenario: import pwd
- **WHEN** a program contains `import pwd`
- **THEN** validation fails with `import is forbidden — pwd is already in scope as Pwd, as in Pwd.getpwnam("root")`

### Requirement: Importing grp names Grp
The validator SHALL refuse an import of `grp`, or of a name from it, with a
sentence that names `Grp`.

#### Scenario: import grp
- **WHEN** a program contains `import grp`
- **THEN** validation fails with `import is forbidden — grp is already in scope as Grp, as in Grp.getgrnam("root")`

### Requirement: Importing termios names Termios
The validator SHALL refuse an import of `termios`, or of a name from it, with a
sentence that names `Termios`.

#### Scenario: import termios
- **WHEN** a program contains `import termios`
- **THEN** validation fails with `import is forbidden — termios is already in scope as Termios, as in Termios.tcgetattr(Sys.stdin)`

### Requirement: Importing tty names Tty
The validator SHALL refuse an import of `tty`, or of a name from it, with a
sentence that names `Tty`.

#### Scenario: import tty
- **WHEN** a program contains `import tty`
- **THEN** validation fails with `import is forbidden — tty is already in scope as Tty, as in Tty.setcbreak(Sys.stdin)`

### Requirement: Importing types names SimpleNamespace
The validator SHALL refuse an import of `types`, or of a name from it, with a
sentence that names `SimpleNamespace`.

#### Scenario: import types
- **WHEN** a program contains `import types`
- **THEN** validation fails with `import is forbidden — types.SimpleNamespace is already in scope as SimpleNamespace, as in SimpleNamespace(x=1)`
