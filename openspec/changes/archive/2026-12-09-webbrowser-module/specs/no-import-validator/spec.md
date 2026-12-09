## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import sys`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Zlib, Csv, dataclass, field, KW_ONLY, InitVar, Dataclasses, Operator, Base64, Hashlib, Uuid, ZoneInfo, Gzip, Tomllib, Functools, ElementTree, Email, Logging, Sqlite3, Html, Shlex, Graphlib, Pprint, HTTPStatus, HTTPMethod, Colorsys, Calendar, Unicodedata, Difflib, Urllib, Argparse, Struct, Array, Http, Cmath, Copy, Binascii, Mimetypes, Bz2, Lzma, Tempfile, Shutil, Zipfile, Tarfile, Configparser, Contextlib, Io, Filecmp, Quopri, Reprlib, Plistlib, Dbm, Locale, Gettext, Codecs, Pickle, Shelve, Poplib, Smtplib, Imaplib, Ftplib, Socketserver, Xmlrpc, Stat, Getpass, Contextvars, Hmac, Netrc, Zstd, Errno, Keyword, Ipaddress, Sched, Mailbox, Wave, Platform, Traceback, Ssl, Warnings, Timeit, Subprocess, Os, Unittest, Cmd, Stringprep, Pickletools, Linecache, Queue, Atexit, Webbrowser) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from sys import argv`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Zlib, Csv, dataclass, field, KW_ONLY, InitVar, Dataclasses, Operator, Base64, Hashlib, Uuid, ZoneInfo, Gzip, Tomllib, Functools, ElementTree, Email, Logging, Sqlite3, Html, Shlex, Graphlib, Pprint, HTTPStatus, HTTPMethod, Colorsys, Calendar, Unicodedata, Difflib, Urllib, Argparse, Struct, Array, Http, Cmath, Copy, Binascii, Mimetypes, Bz2, Lzma, Tempfile, Shutil, Zipfile, Tarfile, Configparser, Contextlib, Io, Filecmp, Quopri, Reprlib, Plistlib, Dbm, Locale, Gettext, Codecs, Pickle, Shelve, Poplib, Smtplib, Imaplib, Ftplib, Socketserver, Xmlrpc, Stat, Getpass, Contextvars, Hmac, Netrc, Zstd, Errno, Keyword, Ipaddress, Sched, Mailbox, Wave, Platform, Traceback, Ssl, Warnings, Timeit, Subprocess, Os, Unittest, Cmd, Stringprep, Pickletools, Linecache, Queue, Atexit, Webbrowser) are already in scope`

## ADDED Requirements

### Requirement: Importing webbrowser names Webbrowser
The validator SHALL refuse an import of `webbrowser`, or of a name from it, with a
sentence that names `Webbrowser`.

#### Scenario: import webbrowser
- **WHEN** a program contains `import webbrowser`
- **THEN** validation fails with `import is forbidden — webbrowser is already in scope as Webbrowser, as in Webbrowser.open("https://python.org")`
