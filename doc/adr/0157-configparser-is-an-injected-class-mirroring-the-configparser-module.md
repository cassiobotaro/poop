# 157. Configparser is an injected class mirroring the configparser module

Date: 2026-12-08

## Status

Accepted

Amended by [303. What a subclass overrides is what its module uses](0303-what-a-subclass-overrides-is-what-its-module-uses.md)

Amended by [318. An exception Python builds from its parts is built from them](0318-an-exception-python-builds-from-its-parts-is-built-from-them.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

Amended by [341. What Python walks is walked in POOP too](0341-what-python-walks-is-walked-in-poop-too.md)

## Context

A POOP program that reads its settings from an `.ini` file, or writes one, has no spelling for it, and `import configparser` is refused (ADR 9). `Tomllib` (ADR 115) reads TOML and writes nothing.

The project owner asked for `configparser` under the rules set for `Math` (ADR 94). `configparser.__all__` holds the parsers `ConfigParser` and `RawConfigParser`, `SectionProxy`, the three interpolations, `ConverterMapping`, the constants `DEFAULTSECT`, `MAX_INTERPOLATION_DEPTH` and `UNNAMED_SECTION`, and thirteen exceptions under `Error`, which is itself outside `__all__`.

Python reads a parser and a section as mappings: `config["db"]["port"]`. POOP has no subscript; a `Dict` is read with `at` and written with `at_put`.

## Decision

`Configparser` is injected into every program beside the other injected classes. It has no instances. It is built as `Zipfile` is (ADR 155): the module's classes are POOP types reached as attributes of the class, built by calling them, and answering Python's methods.

- `ConfigParser` and `RawConfigParser` take `configparser`'s parameters but `dict_type` and `converters`. `interpolation` is `None` or one of `Configparser`'s three interpolations, built by calling them.
- A parser answers `read`, `read_file`, `read_string`, `read_dict`, `sections`, `options`, `defaults`, `has_section`, `has_option`, `get`, `getint`, `getfloat`, `getboolean`, `items`, `add_section`, `set`, `remove_option`, `remove_section` and `write`. `read` takes a name, a `Path` or a `list` of them; `read_file` and `write` take a `File` opened as text.
- A parser and a section are mappings with `Dict`'s spelling: `at`, `at_put`, `includes`, `keys` and `len`, and a section also `values` and `items`. `config.at("db")` answers a `SectionProxy`, whose `name` and `parser` are attributes and which answers `get` and the three typed getters.
- A getter's `fallback` is answered as the program passed it, `None` included; with no `fallback`, a missing option is a `NoOptionError`, as in Python.
- `optionxform` and `BOOLEAN_STATES` are assigned as Python assigns them (ADR 114): `optionxform` to a block over an option's name, which must answer a `str`, and `BOOLEAN_STATES` to a `Dict` of `str`s to `bool`s.
- `UNNAMED_SECTION` is a marker that prints `<UNNAMED_SECTION>`, taken wherever a section's name is, and answered by `sections` for the options before the first header.
- The exceptions are mirrored as `configparser` derives them, `Error` under `Exception`. They are built from a sentence, as every other exception is, where Python builds most of them from the section, the option or the line.
- Files are read and written with no sandbox, as `Path` reaches them (ADR 111).

Left out:

- `converters` and `ConverterMapping`. A converter adds a `get` message per name to a parser and its sections at run time, which a POOP class's fixed messages cannot hold.
- `dict_type`, and the hooks a Python subclass of `Interpolation` overrides: both take Python classes.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks. `configparser`'s own sentences (`No section: 'db'`, `Not a boolean: abc`) pass through as their mirrors. A value `getint` or `getfloat` cannot read answers `#getint cannot read 'abc' as an int`, since Python's sentence names the conversion as a call.

## Consequences

- `import configparser` is answered with `import is forbidden — configparser is already in scope as Configparser, as in Configparser.ConfigParser()`. The general sentence lists `Configparser` among the injected names.
- A program's own class named `Configparser` is refused as a shadow of an injected name.
- `ConfigParser` refuses a value that is not a `str` in POOP's words, where `RawConfigParser` stores it, as in Python.
- `tests/test_types/test_configparser.py` holds `Configparser` to `configparser.__all__` less `ConverterMapping`, plus `Error`: a name a later Python adds fails it until `Configparser` answers it.
