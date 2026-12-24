# 262. Printf-style formatting and format fields run as in Python

Date: 2026-12-13

## Status

Accepted

Amends [22. `Str.format` is the only template surface](0022-str-format-is-the-only-template-surface.md)

Amended by [301. A missing key asks __missing__, and a template asks its mapping](0301-a-missing-key-asks-missing-and-a-template-asks-its-mapping.md)

Amended by [307. A program's copy and template hooks are handed POOP values](0307-a-program-s-copy-and-template-hooks-are-handed-poop-values.md)

## Context

ADR 22 removed printf `%` from `str`, so `"%s" % (a,)` answered `str does not understand #% with a tuple`, and refused every format field that reached an attribute or an item, `{0.name}` and `{0[0]}` alike, because `{0.__class__}` printed `<class 'int'>`.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. `%` is neither. Of the fields, only a name that starts with `_` reaches what POOP guards: a dunder is introspection, and a private name is an object's internals, which `no_private_attribute` closes outside `self`.

## Decision

- `str`, `bytes` and `bytearray` answer `template % values` as Python's do: a `tuple` fills the fields in order and a mapping fills `%(name)s`. CPython's refusals pass as their mirrors with `format string` called a template, as ADR 22 words the brace errors, and a missing name is reworded as `the template asks for 'k', which the mapping does not hold`.
- A format field reads `{0.name}` and `{0[key]}` as in Python, in `str.format`, `format_map`, `String.Formatter` and `logging`'s `{` style. A field that reaches an attribute whose name starts with `_` is refused: `{0.__class__} is forbidden — __class__ starts with _, and a format field reaches no name a program cannot send`. An item key is data, so `{0[_id]}` reads the entry `"_id"`.
- `String.Formatter.get_field` resolves a dotted field as Python's does, the first name through `get_value`, so a subclass that overrides `get_value` sees it.

## Consequences

- ADR 22's reason for one template surface, that `%` duplicated `format` with directives a program has no other reason to learn, gives way to the rule: a Python program's `%` runs unchanged.
- An item in a field is read on the value `to_python` hands the template, as before; the answer is formatted into the string, so no native reaches the program.
- f-strings stay refused until they are rewritten into message sends.
