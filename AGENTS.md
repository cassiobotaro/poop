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
- POOP behaves as Python does, with stronger object-oriented elements, and
  guards only introspection and the interpreter's internals. The list of
  mirrored stdlib modules is closed (ADR 286): it is the module names in
  `DEFAULT_NAMESPACE` (see below), each with its own ADR in `doc/adr/` and its
  section in `doc/stdlib.md`. Do not add a mirror, or a module or builtin
  back, unless the project owner asks for it. Inside the list, a mirror
  answers as Python's module does; any other divergence is a bug.
- Mirrors reach the outside world as Python's modules do, with no sandbox:
  the disk (`Path`, `Os`, `Shutil`, `Tempfile`, the archive and database
  modules, …), the network (`Urllib`, `Socket`, the HTTP, mail, FTP and
  XML-RPC clients, and the `Http.server`, `Socketserver` and `Xmlrpc.server`
  servers), other programs (`Subprocess`, `Os`), threads,
  processes and signals. Every TLS client takes an `Ssl` context and, given
  none, uses its Python module's default. `open` stays banned, and `Async`
  holds no event loop (ADR 128).
- The words after a program's file reach it only through `Argparse`'s
  `parse_args`, and a usage error or `--help` ends the program with
  `argparse`'s status (ADR 143).
- Builtins outside `_ALLOWED_BUILTINS` (`poop/executor.py`) answering
  `NameError` is intended.
- How to add a validator, transformer or type, including why validators
  collect instead of raise and why transformer order matters, is in
  `CONTRIBUTING.md`. Read it before touching `poop/validators/` or
  `poop/transformers/`.

## Names user code can reach

- `DEFAULT_NAMESPACE` (`poop/transformers/_registry.py`) is the one list of
  user-facing names: its keys without a leading underscore, which are the lazy
  imports of `poop/transformers/_injected.py` (ADR 325). Read it there
  rather than from a copy in a doc. Everything else is a mangled `_poop_*`
  binding reached only through transformer rewrites.
- Injected names keep Python's casing. A module or class is PascalCase
  (`Math`, `Sqlite3`, `DateTime`, `ZoneInfo`), and `String` is the `string`
  module, never the `str` type. A name Python spells otherwise keeps its
  spelling: `auto`, `deque`, `defaultdict`, `namedtuple`, `dataclass` and
  `field` in lower case, `Counter`, `OrderedDict` and `ChainMap` as they are,
  `KW_ONLY` in upper case. Wrapper names like `Int` or `List` are never
  reachable.
- The root class is spelled `object` or `Object`; both rewrite to
  `_poop_object` and both answer `object` to `.name()`.

## Docs

- Update `README.md` and `MIGRATION.md` in the same commit as the code, and
  write an ADR in `doc/adr/` for any decision it makes. A mirrored stdlib
  module's program and output go in `doc/stdlib.md`; the README only names it
  in the *Batteries included* table, which links the section (ADR 209). An accepted ADR is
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
