# Proposal

## Why

ADR 39 made Python's accessors messages (`(1.5).real()`, `range(3).start()`),
and ADR 94 made a module's constants attributes (`Math.pi`). The module mirrors
that followed applied both rules, so a field Python reads as an attribute was
spelled as a message: `Statistics.NormalDist(100, 15).mean()`, `fit.slope()`,
`m.pos()`, `p.flags()`, `t.template()`, `Fraction(3, 4).numerator()`,
`Color.RED.name()`, `w.width()`. The collections mirror chose attributes for a
named tuple's fields, which left the language with two rules for one thing.

The project owner set one rule: what is an attribute in Python is an attribute
in POOP, and asked for every type to follow it.

## What Changes

- **BREAKING:** a data attribute or property of the Python object a POOP type
  mirrors is an attribute: `real`, `imag`, `numerator`, `denominator` on
  `int`, `bool`, `float`, `complex`, `Fraction` and `Decimal`; `start`,
  `stop`, `step` on `range` and `slice`; `memoryview.readonly`; the dict
  views' `mapping`; `NormalDist`'s five properties; `LinearRegression`'s
  `slope` and `intercept`; `Pattern`'s `pattern`, `flags`, `groups`,
  `groupindex`; `Match`'s `pos`, `endpos`, `lastindex`, `lastgroup`, `re`,
  `string`; `Template.template`; an enum member's `name` and `value`; and
  `TextWrapper`'s settings. Calling one, `range(3).start()`, is refused with
  `an int cannot be called — it is not a block`.
- Each attribute is read-only where Python's is, with the existing
  `computes #name — it cannot be assigned` refusal. `TextWrapper`'s settings
  become assignable, as in Python, guarded as the constructor guards them.
- `tests/test_python_attributes.py` compares every mirrored type with a
  native instance of what it mirrors, replacing
  `test_no_public_member_is_a_property`.
- **New ADR 115**, amending ADRs 39, 94, 96, 98, 99, 102, 103 and 104
  (107 to 114 are taken by concurrent module changes).
- **Docs**: `README.md` and `MIGRATION.md` spell the attributes without
  parentheses.

## Capabilities

### New Capabilities

- `python-attributes`: the rule, the core types it covers and the refusal of
  a call.

### Modified Capabilities

- `memoryview-type`, `normal-dist-type`, `template-type`,
  `text-wrapper-type`, `re-type`, `enum-type`, `statistics-type`,
  `fraction-type`, `message-arity`.

## Out of scope

- `object`'s own messages keep their spelling on every receiver: `format` is
  the `format()` builtin even on a `memoryview`, whose Python `format` is an
  attribute, and a class's `name()` stays a class-side message.
- An exception's `args`, `errno` and the other `BaseException` attributes stay
  refused; `Error.message()` is the reading POOP offers, and that is not a
  Python attribute turned into a message.
- `Decimal.Context` already follows the rule (ADR 97).
- Module mirrors still in review (`pathlib`, `datetime`, `collections`,
  `csv`, `uuid`, `hashlib`) adopt the rule in their own changes.
