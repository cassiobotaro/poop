# 281. Stringprep is an injected class mirroring the stringprep module

Date: 2026-12-09

## Status

Accepted

## Context

RFC 3454 prepares a string, a user name or a password, before two of them are compared: some characters map to nothing, some to others, some are refused. Python's `stringprep` module holds the RFC's tables as functions of one character, and the profiles built on it, such as SASLprep, are written by the program. `import stringprep` is refused (ADR 9), and nothing in scope holds the tables.

The project owner asked for the standard library modules that fit POOP and were still left out, `stringprep` among them, under the rules set for `Math` (ADR 94). `stringprep` has no `__all__`. Its documented names are eighteen functions: sixteen `in_table_*` that answer whether a character is in a table, and `map_table_b2` and `map_table_b3`, which answer what a character maps to. The module also holds the sets the functions read, `b1_set`, `b3_exceptions`, `c22_specials` and `c6_set` to `c9_set`, and the `unicodedata` database of Unicode 3.2.0 it reads them from.

## Decision

`Stringprep` is injected into every program beside the other injected classes. It has no instances. It is built as `Keyword` is (ADR 270): the module's functions are messages of the class, under their names.

- Each `in_table_*` takes a `str` of one character and answers a `bool`.
- `map_table_b2` and `map_table_b3` take a `str` of one character and answer a `str`, which may be empty or longer than one character, as in Python.

The sets and the database are left out: they are how the module is built, not what its documentation offers, and every question they answer is one of the eighteen functions.

Python refuses a string of two characters in words that name a call, `category(): argument must be a unicode character, not a string of length 2`, or `ord()`, depending on the function, and answers `False` to some of them. POOP refuses it in its own words for every function, as `Unicodedata` does (ADR 122): `Stringprep.in_table_a1("ab")` answers `#in_table_a1 expects a str of one character, got a str of length 2`.

## Consequences

- `import stringprep` is answered with `import is forbidden — stringprep is already in scope as Stringprep, as in Stringprep.in_table_c11(" ")`. The general sentence lists `Stringprep`.
- A program's own class named `Stringprep` is refused as a shadow of an injected name.
- `tests/test_types/test_stringprep.py` holds `Stringprep` to the module's `in_table_*` and `map_table_*` functions: one a later Python adds fails it until `Stringprep` answers it.
