# AGENTS.md

POOP is a Python 3.15 interpreter infected by Smalltalk: every operation is a
message sent to an object. [`CONTRIBUTING.md`](CONTRIBUTING.md) is the full
contributor guide and applies to agents as it does to humans. This file holds
only what agents tend to miss.

## Commands

```bash
uv sync --dev && prek install              # setup (uv, not pip; hooks via prek)
uv run pytest                              # tests; 95% coverage floor
uv run pytest -n auto                      # the same, on every core (CI runs this)
uv run pytest tests/test_x.py::test_name   # one test
uv run ruff check --fix && uv run ruff format
uv run ty check poop/ tests/               # examples/ is excluded on purpose
uv run poop examples/basics/hello_world.py # run a program; `poop` alone is the REPL
```

A failed hook means the commit did not happen: fix and create a new commit,
never `--amend`.

One concern per commit (one validator, one type, one fix), split in dependency
order. Subjects follow `type(scope): ...`, e.g. `feat(types): ...`,
`chore(openspec): ...`.

## Before you change anything

- Confirm scope with the user before work that spans more than ~3 files or
  changes the public API: propose an OpenSpec change first. They may want a
  subset (e.g. `dir` as a method but `help` as a function).
- New features must be transparent to the end user: lambda transformers,
  `__call__` or syntactic sugar, never an internal name like `Block()`.
- POOP is the language, not the library. No stdlib mirrors but `Math`,
  `Random`, `Statistics`, `Json`, `Re`, `Decimal`, `Textwrap`, `String`, `Fraction`, `Heapq`, `Itertools`, `Bisect`, `Csv`, `Path`, `Glob`, `Fnmatch`, the six enum names, `datetime`'s five types (`Time` also holds `time`), `Secrets`, the six collections names, the five dataclasses names, `Zlib`, `Base64`, `Hashlib`, `Uuid`, `ZoneInfo`, `Gzip`, `Tomllib`, `Operator`, `Functools`, `ElementTree`, `Email`, `Logging`, `Sqlite3`, `Html`, `Shlex`, `Graphlib`, `Pprint`, `http`'s two enums, `Colorsys`, `Calendar`, `Unicodedata`, `Difflib`, `Urllib`, `Argparse`, `Struct`, `Array`, `Http`, `Cmath`, `Copy`, `Binascii`, `Mimetypes`, `Bz2`, `Lzma`, `Tempfile`, `Shutil`, `Zipfile`, `Tarfile`, `Configparser`, `Contextlib`, `Io`, `Filecmp`, `Quopri`, `Reprlib`, `Plistlib`, `Dbm`, `Locale`, `Gettext`, `Codecs`, `Pickle`, `Shelve`, `Poplib`, `Smtplib`, `Imaplib`, `Ftplib`, `Socketserver`, `Xmlrpc`, `Stat`, `Getpass`, `Contextvars`, `Hmac`, `Netrc`, `Zstd`, `Errno`, `Keyword`, `Ipaddress`, `Sched`, `Mailbox`, `Wave`, `Platform`, `Traceback`, `Ssl`, `Warnings`, `Timeit`, `Subprocess`, `Os`, `Unittest`, `Cmd`, `Stringprep`, `Pickletools`, `Linecache`, `Queue`, `Atexit`, `Webbrowser`, `Mmap`, `Threading`, `Signal`, `Multiprocessing`, `Sys`, `Socket`, `Select`, `Concurrent`, `Weakref`, `Abc` and `Typing` (ADRs 94, 95, 96, 100, 99, 97, 104, 102, 98, 106, 105, 107, 103, 101, 111, 112, 114, 131, 132, 125, 116, 130, 110, 109, 108, 147, 126, 127, 128, 129, 190, 191, 181, 160, 150, 151, 152, 153, 170, 120, 121, 122, 123, 171, 182, 145, 146, 172, 173, 200, 180, 211, 210, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 251, 252, 253, 254, 255, 256, 267, 272, 271, 260, 265, 262, 268, 270, 261, 263, 266, 264, 269, 273, 276, 274, 275, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286, 287, 310, 311, 312, 337, 338, 339, 340, 341, 352, 357). The disk is reached through `Path`, `Glob`, `ElementTree`'s `parse` and `write`, `Logging.FileHandler`, `Sqlite3`'s database files, `Mimetypes`'s `init` and `read_mime_types`, `Bz2.open`, `Lzma.open`, `Tempfile`, `Shutil`, `Zipfile`, `Tarfile`, `Configparser`'s `read` and `write`, `Filecmp`, `Dbm`, `Gettext`'s catalogs, `Shelve`, `Netrc.netrc`, `Zstd.open`, `Mailbox`, `Wave.open`, `Os`, `Linecache.getline` and `Mmap.mmap` alone, with no sandbox (ADRs 111, 132, 181, 160, 213, 214, 215, 216, 217, 218, 219, 220, 231, 235, 237, 240, 265, 262, 266, 264, 278, 283 and 287), and `open` stays banned; the network is reached through `Urllib.request`, `Http.client`, `Poplib`, `Smtplib`, `Imaplib`, `Ftplib` and `Xmlrpc.client`, and served through `Http.server`, `Socketserver` and `Xmlrpc.server`, with no sandbox either (ADRs 172, 173, 200, 251, 252, 253, 254, 255 and 256), and every TLS client takes an `Ssl` context, configured as Python's is, and given none uses its Python module's own default (ADRs 276, 303 and 304); other programs are run through `Subprocess`, from a list of words, a command line or a shell, and through `Os`'s `system`, `fork`, `exec*` and `spawn*`, as Python's are, with no sandbox (ADRs 277, 278, 305 and 306), and a URL reaches the user's browser through `Webbrowser` alone, with no sandbox (ADR 286); blocks run on threads through `Threading` (ADR 310), a block runs when a signal arrives through `Signal` (ADR 311), and in a forked child process through `Multiprocessing` (ADR 312); async methods run through `Async`, which holds `asyncio`'s tasks,
  primitives and queues, `TaskGroup` and `to_thread` (ADR 353), its streams and servers (ADR 354), and its subprocesses (ADR 355), but no event loop (ADR 140). The words after a program's file reach it only through `Argparse`'s `parse_args`, and a usage error or `--help` ends the program with `argparse`'s status (ADR 182). Builtins outside `_ALLOWED_BUILTINS` (`poop/executor.py`) answering
  `NameError` is intended. Do not add any of these back without discussion.
- How to add a validator, transformer or type, including why validators
  collect instead of raise and why transformer order matters, is in
  `CONTRIBUTING.md`. Read it before touching `poop/validators/` or
  `poop/transformers/`.

## Names user code can reach

- `DEFAULT_NAMESPACE` (`poop/transformers/_registry.py`) exposes exactly one hundred and thirty-eight
  user-facing names, `Try`, `With`, `Async`, `AsyncWith`, `Math`, `Random`, `Statistics`, `Json`, `Re`, `Decimal`, `Textwrap`, `String`, `Fraction`, `Heapq`, `Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag`, `auto`, `Itertools`, `Bisect`, `Csv`, `Glob`, `Fnmatch`, `Date`, `Time`, `DateTime`, `TimeDelta`, `TimeZone`, `Secrets`, `Path`, `Counter`, `deque`, `defaultdict`, `OrderedDict`, `namedtuple`, `ChainMap`, `Zlib`, `dataclass`, `field`, `KW_ONLY`, `InitVar`, `Dataclasses`, `Operator`, `Base64`, `Hashlib`, `Uuid`, `ZoneInfo`, `Gzip`, `Tomllib`, `Functools`, `ElementTree`, `Email`, `Logging`, `Sqlite3`, `Html`, `Shlex`, `Graphlib`, `Pprint`, `HTTPStatus`, `HTTPMethod`, `Colorsys`, `Calendar`, `Unicodedata`, `Difflib`, `Urllib`, `Argparse`, `Struct`, `Array`, `Http`, `Cmath`, `Copy`, `Binascii`, `Mimetypes`, `Bz2`, `Lzma`, `Tempfile`, `Shutil`, `Zipfile`, `Tarfile`, `Configparser`, `Contextlib`, `Io`, `Filecmp`, `Quopri`, `Reprlib`, `Plistlib`, `Dbm`, `Locale`, `Gettext`, `Codecs`, `Pickle`, `Shelve`, `Poplib`, `Smtplib`, `Imaplib`, `Ftplib`, `Socketserver`, `Xmlrpc`, `Stat`, `Getpass`, `Contextvars`, `Hmac`, `Netrc`, `Zstd`, `Errno`, `Keyword`, `Ipaddress`, `Sched`, `Mailbox`, `Wave`, `Platform`, `Traceback`, `Ssl`, `Warnings`, `Timeit`, `Subprocess`, `Os`, `Unittest`, `Cmd`, `Stringprep`, `Pickletools`, `Linecache`, `Queue`, `Atexit`, `Webbrowser`, `Mmap`, `Threading`, `Signal`, `Multiprocessing`, `Sys`, `Socket`, `Select`, `Concurrent`, `Weakref`, `Abc` and `Typing`. Everything else is
  a mangled `_poop_*` binding reached only through transformer rewrites.
- Injected names keep Python's casing: `Try`, `With`, `Async`, `AsyncWith`,
  `Math`, `Random`, `Statistics`, `Json`, `Re`, `Decimal`, `Textwrap`, `String`, `Fraction`, `Heapq`, `Itertools`, `Bisect`, `Tomllib`, `Gzip`, `Csv`, `Zlib`, `Glob`, `Fnmatch`, `Secrets`, `Path`, `Dataclasses`, `Operator`, `Base64`, `Hashlib`, `Uuid`, `Functools`, `ElementTree`, `Email`, `Logging`, `Sqlite3`, `Html`, `Shlex`, `Graphlib`, `Pprint`, `HTTPStatus`, `HTTPMethod`, `Colorsys`, `Calendar`, `Unicodedata`, `Difflib`, `Urllib`, `Argparse`, `Struct`, `Array`, `Http`, `Cmath`, `Copy`, `Binascii`, `Mimetypes`, `Bz2`, `Lzma`, `Tempfile`, `Shutil`, `Zipfile`, `Tarfile`, `Configparser`, `Contextlib`, `Io`, `Filecmp`, `Quopri`, `Reprlib`, `Plistlib`, `Dbm`, `Locale`, `Gettext`, `Codecs`, `Pickle`, `Shelve`, `Poplib`, `Smtplib`, `Imaplib`, `Ftplib`, `Socketserver`, `Xmlrpc`, `Stat`, `Getpass`, `Contextvars`, `Hmac`, `Netrc`, `Zstd`, `Errno`, `Keyword`, `Ipaddress`, `Sched`, `Mailbox`, `Wave`, `Platform`, `Traceback`, `Ssl`, `Warnings`, `Timeit`, `Subprocess`, `Os`, `Unittest`, `Cmd`, `Stringprep`, `Pickletools`, `Linecache`, `Queue`, `Atexit`, `Webbrowser`, `Mmap`, `Threading`, `Signal`, `Multiprocessing`, `Sys`, `Socket`, `Select`, `Concurrent`, `Weakref`, `Abc`, `Typing`, the five enum bases, the five `datetime` types and `ZoneInfo` are classes, so PascalCase;
  `String` is the `string` module, never the `str` type, and `auto`, `deque`, `defaultdict`, `namedtuple`, `dataclass` and `field` keep Python's lower case, as `Counter`, `OrderedDict` and `ChainMap` keep its PascalCase and `KW_ONLY` its upper case. Wrapper names like `Int` or `List` are never reachable.
- The root class is spelled `object` or `Object`; both rewrite to
  `_poop_object` and both answer `object` to `.name()`.

## Docs

- Update `README.md` and `MIGRATION.md` in the same commit as the code, and
  write an ADR in `doc/adr/` for any decision it makes. A mirrored stdlib
  module's program and output go in `doc/stdlib.md`; the README only names it
  in the *Batteries included* table, which links the section (ADR 292). An accepted ADR is
  never edited. A changed decision is a new ADR that supersedes it.
- Run every snippet you add to a doc. `tests/test_doc_counts.py` reads the
  validator count out of `README.md` and the example count and list out of
  `examples/README.md`; keep those sentences in shape.
- Every file in `examples/` carries its Smalltalk equivalent in the docstring.
- Dates and copyright notices use the actual current year, not the one you
  assume.
- Work starts as an OpenSpec change (`/openspec-propose`) and ends archived
  (`/openspec-archive-change`); artifacts in English. Those are skills in
  `.agents/skills/`; where skills are not available, use the `openspec` CLI.
  Process in `CONTRIBUTING.md`, *Closing a change*.
