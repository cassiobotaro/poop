# 102. String is an injected class mirroring the string module

Date: 2026-12-07

## Status

Accepted

Amended by [115. A Python attribute is an attribute](0115-a-python-attribute-is-an-attribute.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and ADRs 95 and 96 did the same for `random` and `statistics`; every other module is its own decision. A POOP program that wants the ASCII letters, the punctuation characters or a `$`-substitution template has to write them out, and `import string` is refused (ADR 9).

The project owner asked for `string` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `str` has no `capwords` (its `title` capitalises differently) and no constants, so none of the module lives on the `str` type.

Python names the module `string` and the type `str`. POOP already has a wrapper for `str`, `Str`, which a program never spells: it writes `str` and `"a".class_name()` answers `str`. Injected names keep Python's casing, with classes in PascalCase.

`string` holds two classes besides its constants and `capwords`. `Template` is configured by subclassing: a subclass's body sets `delimiter`, `idpattern`, `braceidpattern`, `flags` or `pattern`, and Python compiles the pattern when the class is created. `Formatter` exists to be subclassed: `vformat` runs the template and calls `parse`, `get_field`, `get_value`, `check_unused_args`, `convert_field` and `format_field`, any of which a subclass overrides. `pattern` is a compiled `re.Pattern` and `flags` an `re.RegexFlag`; ADR 99 mirrors `re` as `Re`, whose compiled patterns are `Pattern`s and whose flags are `int`s.

## Decision

`String` is injected into every program beside `Try`, `With`, `Async`, `AsyncWith`, `Math`, `Random` and `Statistics`. It has no instances. It is named after the module, in the injected names' PascalCase, and is not the type of a string: `str` stays the only spelling of that type.

Every name in Python 3.15's `string.__all__` is reachable on it under that name:

- The nine constants, `ascii_letters`, `ascii_lowercase`, `ascii_uppercase`, `digits`, `hexdigits`, `octdigits`, `punctuation`, `printable` and `whitespace`, are attributes holding Python's `str`, as `Math.pi` is an attribute.
- `capwords` is a message of the class with Python's parameters: `String.capwords("hello world", sep=None)`.
- `String.Template` is a POOP class. `substitute`, `safe_substitute`, `is_valid` and `get_identifiers` are messages; the instance's field `template` is a message, `t.template()`, as every POOP value's fields are. Its five class attributes are attributes, and a subclass's body changes them as in Python: `class Percent(String.Template): delimiter = "%"`. `pattern` answers a compiled `Re.Pattern` and `flags` the `int` behind it, as `Re`'s flags are; a subclass's body writes `pattern` as a `str` or a `Pattern`, as Python's takes either.
- `String.Formatter` is a POOP class whose seven methods are messages. `vformat` runs CPython's engine with every hook sent back to the receiver as a message, so a program's subclass that overrides `get_value` or `format_field` answers where Python's would.

A format field reaching an attribute or an item (`{0.real}`, `{0[1]}`) is refused by `Formatter.get_field` with the sentence `str.format` answers, since the template is data no validator reads. A placeholder no value names answers `str.format`'s sentence, `the template asks for 'what', which no argument named: who`, where CPython raises the bare name. Other refusals follow ADR 38: a wrong kind in POOP's words, a wrong value in `string`'s own sentence when it names nothing POOP forbids.

## Consequences

- POOP mirrors four stdlib modules. ADR 9's ban on `import` stands for the rest, and each other module is its own decision.
- `import string` is answered with `import is forbidden — string is already in scope as String, as in String.capwords("hello world")`. The general sentence lists `String` among the injected names.
- A program's own class named `String` is refused as a shadow of an injected name.
- A reader who knows Smalltalk's `String` class may expect the type of a string behind `String`; `String()` answers that it has no instances and names the message to send.
- A name a later Python adds to `string.__all__` fails `tests/test_types/test_string_module.py` until `String` answers it.
- `Template.pattern` depends on `Re`: `String.Template.pattern.pattern()` is the source text.
- `string.templatelib`, the submodule behind t-strings, is not mirrored: POOP refuses f-strings, and t-strings with them.
