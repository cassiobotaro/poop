# 237. Gettext is an injected class mirroring part of the gettext module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program that speaks its reader's language has no way to read a translation catalog, and `import gettext` is refused (ADR 9).

The project owner asked for `gettext` under the rules set for `Math` (ADR 94). `gettext.__all__` holds `translation` and its alias `Catalog`, which find and read a `.mo` catalog; `find`; the classes `NullTranslations` and `GNUTranslations`; `textdomain` and `bindtextdomain`, which set the global domain; the eight functions that translate over it; and `install`, which binds `_` into Python's builtins.

## Decision

`Gettext` is injected into every program beside the other injected classes. It has no instances.

- `translation(domain, localedir, languages, fallback)` and `Catalog` answer a `GNUTranslations` read from the catalog found, or a `NullTranslations` when `fallback` finds none. `localedir` is a `str` or a `Path`, and `languages` a collection of `str`s.
- `NullTranslations(fp)` and `GNUTranslations(fp)` are POOP types reached through the class, built from a `File` opened as bytes, a `GNUTranslations` extending a `NullTranslations` as in Python. They answer `gettext`, `ngettext`, `pgettext`, `npgettext`, `add_fallback`, `info` and `charset`.
- `find` answers a `str`, `None`, or a `list` of `str`s with `all`.
- `textdomain`, `bindtextdomain` and the eight functions over the global domain are messages of the class, with `gettext`'s parameters.
- Catalogs are read from disk with no sandbox, as `Path` reads them (ADR 111), and a failure is worded as `Path`'s are: `No translation file found for domain: 'app'`, `Bad magic number: 'bad.mo'`.

Left out:

- `install`, and a catalog's `install`, which bind `_` into Python's builtins. A POOP program reaches none of them; it binds `_ = t.gettext` itself.
- `translation`'s `class_`, which takes a Python class.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Gettext.gettext(5)` answers `#gettext's message must be a str, got an int`.

## Consequences

- `import gettext` is answered with `import is forbidden — gettext is already in scope as Gettext, as in Gettext.translation("app", "locale")`. The general sentence lists `Gettext` among the injected names.
- A program's own class named `Gettext` is refused as a shadow of an injected name.
- `textdomain` and `bindtextdomain` set state for the whole process, as Python's do.
- `tests/test_types/test_gettext.py` holds `Gettext` to `gettext.__all__` less `install`: a name a later Python adds fails it until `Gettext` answers it.
