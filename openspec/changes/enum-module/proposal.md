# Proposal

## Why

A POOP program cannot name a fixed set of values: `import enum` is refused
(ADR 9), and a class of constants (`RED = 1`) has no lookup by value, no
iteration and no `auto()`. The project owner asked for Python's `enum` module.

`Math`, `Random` and `Statistics` (ADRs 94 to 96) inject a module as one class
whose functions are messages. An enum is not declared by calling a function
but by subclassing, so the project owner chose to inject the six names a
Python program imports from `enum` instead: `Enum`, `IntEnum`, `StrEnum`,
`Flag`, `IntFlag` and `auto`.

## What Changes

- **`Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag` and `auto` are injected
  into every program.** `class Color(Enum): RED = auto()` declares an enum, as
  in Python. No validator changes: a class body may already assign names.
- **Each is a real `enum` class**, built by a metaclass that is both
  `PoopMeta` and `enum.EnumType`, so value lookup, aliases, `auto()` and the
  `Flag` algebra are CPython's. A member is an `Object` and answers POOP's
  messages; an `IntEnum` or `IntFlag` member is an `int`, a `StrEnum` member a
  `str`.
- **A member answers `name()` and `value()`**, messages as every POOP
  accessor is (ADR 94), and prints as `Color.RED`.
- **The class answers `len`, `list`, `iter`, `do`, `at`, `contains` and
  `members`**, the messages that replace `len(Color)`, `list(Color)`,
  `for c in Color`, `Color["RED"]`, `x in Color` and `Color.__members__`.
- **`Color(1)` finds a member by value**; a value no member holds raises the
  `ValueError` mirror with CPython's sentence. `Enum("Color", "RED GREEN")`
  builds an enum, as Python's functional API does.
- **A `Flag` member answers `contains`, `len`, `list`, `do` and
  `bit_invert`**, the messages for `in`, `len`, iteration and `~`, which POOP
  bans.
- **`PoopMeta` rewrites only the class-body entries it wraps**, so it can
  build a class from `enum`'s namespace, which refuses a second assignment to
  a member name.
- **`import enum` is told where enum is**. Every other import's sentence lists
  the six names.
- **New ADR 105.**
- **Docs**: `README.md` (an *Enum* section), `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `enum-type`: the six injected names and what an enum and its members answer.

### Modified Capabilities
- `no-import-validator`: the sentence lists the enum names, and `import enum`
  names them.

## Impact

- Code: `poop/types/enum_.py`, `poop/types/meta.py`,
  `poop/transformers/enum_.py`, `poop/transformers/_registry.py`,
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_enum.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0105-*.md`.

## Out of scope

- **The decorators `unique`, `verify`, `member`, `nonmember` and
  `global_enum`.** `no_decorator` accepts only `property`, `classmethod` and
  `staticmethod` (ADR 18).
- **`ReprEnum`, `EnumCheck`, `FlagBoundary` and the `boundary` keyword.** A
  class keyword is refused (ADR 19); `IntFlag` keeps out-of-range bits, as
  Python's does.
- **`_missing_`, `_generate_next_value_` and the other sunder hooks.** A
  single-underscore name is unreachable (ADR 15).
