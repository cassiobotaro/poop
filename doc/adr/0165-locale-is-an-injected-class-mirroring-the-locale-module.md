# 165. Locale is an injected class mirroring the locale module

Date: 2026-12-08

## Status

Accepted

Amended by [340. An argument takes every kind Python takes](0340-an-argument-takes-every-kind-python-takes.md)

## Context

A POOP program that formats numbers or money as its reader writes them, or sorts words in their language's order, has no spelling for it, and `import locale` is refused (ADR 9). `Calendar` (ADR 117) reads the C locale's names, the only locale a program could reach until now.

The project owner asked for `locale` under the rules set for `Math` (ADR 94). `locale.__all__` holds `setlocale` and the functions that read the locale it sets, the categories `LC_*`, `CHAR_MAX` and the exception `Error`. `setlocale` changes the locale of the whole process.

## Decision

`Locale` is injected into every program beside the other injected classes. It has no instances.

- Every function is a message of the class, under `locale`'s name and with its parameters, and answers POOP's values: `setlocale` a `str`, `getlocale` and `getdefaultlocale` a `(language, encoding)` tuple, `localeconv` a `Dict`, `strcoll` an `int`, `atof` a `float`.
- `setlocale` takes a `str`, a `(language, encoding)` tuple or `None`, and changes the process's locale, as Python's does. The locales a program can choose are those installed on the machine.
- `format_string` takes a number, a `str`, a `tuple` or a `Dict` as `val`, as Python's `%` does; `str` and `currency` take an `int`, a `float` or a `Decimal`.
- `getdefaultlocale` answers without the `DeprecationWarning` Python prints for it, which names Python's own call site.
- The categories and `CHAR_MAX` are `int`s, and `Error` is mirrored under `Exception`.

Nothing of `locale.__all__` is left out.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Locale.atof(5)` answers `#atof's string must be a str, got an int`. `locale`'s own sentences pass through: `unsupported locale setting`.

## Consequences

- `import locale` is answered with `import is forbidden — locale is already in scope as Locale, as in Locale.setlocale(Locale.LC_ALL, "")`. The general sentence lists `Locale` among the injected names.
- A program's own class named `Locale` is refused as a shadow of an injected name.
- A program that calls `setlocale` changes how `Calendar`'s names and every other locale-aware answer read for the rest of its run, as a Python program does.
- `tests/test_types/test_locale.py` holds `Locale` to `locale.__all__`: a name a later Python adds fails it until `Locale` answers it.
