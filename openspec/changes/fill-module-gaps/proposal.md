# Proposal

## Why

ADR 286 closes the list of mirrored modules and makes any place where a mirror
refuses what Python's module takes a bug. A review on 2026-12-25 found four:
`Bisect` searches a `list` or a `tuple` only, `Logging` has no `LoggerAdapter`,
`Argparse` takes no `Action` of the program's own, and `TestCase` has no
`subTest`. The project owner asked for the four.

## What Changes

- **`Bisect` searches any sequence**: a `range`, a `str`, a `deque`, or a
  program's class with `__getitem__`. `insort` changes any that answers
  `insert` (ADR 321).
- **`Logging.LoggerAdapter`** is a class a program builds and subclasses, with
  `process` as the message to override (ADR 322).
- **`Argparse.Action`** is a class a program subclasses and passes as
  `action=`. An action's settings are assignable (ADR 323).
- **`TestCase.subTest`** answers a manager `With` enters, and a failure in its
  body is reported alone (ADR 324).
- **Docs**: `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bisect-type`: what is searched, and the sentences that refuse the rest.
- `logging-type`: `LoggerAdapter` is answered.
- `argparse-type`: `Action` is answered, built and subclassed.
- `unittest-type`: `subTest`.

## Impact

- Code: `bisect_.py`, `logging_.py`, `argparse_.py` and `unittest_.py` in
  `poop/types/`.
- Tests: the four modules' files in `tests/test_types/`, and
  `tests/test_python_parity.py`.
- Docs: `MIGRATION.md`, `doc/stdlib.md`, ADRs 321 to 324.
- A program that caught the sentence `expects a list or a tuple` from `Bisect`
  reads another one.

## Out of scope

- **`ArgumentParser.register`**, and a subclass of `BooleanOptionalAction`:
  passing the class as `action=` covers what a program does with the first.
- **`Logging.BufferingFormatter`**, which only `logging.handlers`, not
  mirrored, puts to use.
- **`addCleanup`, `assertLogs`, `assertWarns` and the runner's classes** of
  `unittest`: gaps of the same kind, not asked for here.
